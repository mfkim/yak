from __future__ import annotations

import datetime
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import httpx
from sqlalchemy import text

from yak.bronze import BronzeWriter
from yak.db import UpsertStats, get_engine, upsert_records
from yak.etl.nedrug.client import CircuitOpenError, NedrugClient
from yak.etl.nedrug.parser import (
    compute_enrichment_content_hash,
    parse_item_detail_html,
)
from yak.ops import WapViolationError, etl_run

SOURCE_NAME = "nedrug_item_enrichment"


@dataclass(frozen=True)
class NedrugCandidate:
    item_seq: str
    priority: int
    source_cache_ts: str | None


@dataclass
class NedrugSyncSummary:
    candidates: int = 0
    cache_hits: int = 0
    not_found: int = 0
    parse_warnings: int = 0
    errors: int = 0
    enrichment_stats: UpsertStats = field(default_factory=UpsertStats)
    production_stats: UpsertStats = field(default_factory=UpsertStats)
    change_history_stats: UpsertStats = field(default_factory=UpsertStats)


def select_nedrug_candidates(
    *,
    limit: int = 100,
    item_seqs: Sequence[str] | None = None,
    retry_errors: bool = False,
    refresh_days: int = 90,
) -> list[NedrugCandidate]:
    """수집 대상 우선순위 큐 조회 (명시적 item_seqs 지정 시 해당 목록만 대상)."""
    engine = get_engine()

    if item_seqs:
        cleaned = list(dict.fromkeys(s.strip() for s in item_seqs if s.strip()))
        if not cleaned:
            return []
        with engine.connect() as conn:
            rows = (
                conn.execute(
                    text(
                        "SELECT item_seq, source_cache_ts "
                        "FROM src.nedrug_item_enrichment "
                        "WHERE item_seq = ANY(:item_seqs) AND NOT is_deleted"
                    ),
                    {"item_seqs": cleaned},
                )
                .mappings()
                .all()
            )
        ts_map = {str(r["item_seq"]): r["source_cache_ts"] for r in rows}
        return [
            NedrugCandidate(
                item_seq=seq,
                priority=0,
                source_cache_ts=ts_map.get(seq),
            )
            for seq in cleaned
        ]

    sql = text(
        """
        WITH candidates AS (
            SELECT
                d.item_seq,
                d.change_date AS mfds_change_date,
                e.last_checked_at,
                e.source_cache_ts,
                CASE
                    WHEN e.item_seq IS NULL AND d.is_active_permit THEN 1
                    WHEN d.change_date IS NOT NULL
                         AND (
                             e.last_checked_at IS NULL
                             OR d.change_date > (e.last_checked_at AT TIME ZONE 'Asia/Seoul')::date
                         )
                         THEN 2
                    WHEN :retry_errors
                         AND d.is_active_permit
                         AND e.status IN ('ERROR', 'PARSE_WARN')
                         THEN 3
                    WHEN d.is_active_permit
                         AND e.last_checked_at < NOW() - make_interval(days => :refresh_days)
                         THEN 4
                    ELSE NULL
                END AS priority
            FROM gold.mv_drug_master d
            LEFT JOIN src.nedrug_item_enrichment e
              ON e.item_seq = d.item_seq AND NOT e.is_deleted
        )
        SELECT item_seq, priority, source_cache_ts
        FROM candidates
        WHERE priority IS NOT NULL
        ORDER BY priority ASC, mfds_change_date DESC NULLS LAST, last_checked_at ASC NULLS FIRST
        LIMIT :batch_limit
        """
    )

    with engine.connect() as conn:
        rows = (
            conn.execute(
                sql,
                {
                    "retry_errors": retry_errors,
                    "refresh_days": max(1, refresh_days),
                    "batch_limit": max(1, limit),
                },
            )
            .mappings()
            .all()
        )

    return [
        NedrugCandidate(
            item_seq=str(r["item_seq"]),
            priority=int(r["priority"]),
            source_cache_ts=r["source_cache_ts"],
        )
        for r in rows
    ]


def _touch_last_checked(item_seqs: Sequence[str]) -> int:
    """콘텐츠 변경 없이 확인 완료된 품목의 last_checked_at만 경량 갱신."""
    unique = list(dict.fromkeys(item_seqs))
    if not unique:
        return 0
    engine = get_engine()
    with engine.begin() as conn:
        result = conn.execute(
            text(
                "UPDATE src.nedrug_item_enrichment "
                "SET last_checked_at = NOW() "
                "WHERE item_seq = ANY(:item_seqs) AND NOT is_deleted"
            ),
            {"item_seqs": unique},
        )
    return int(result.rowcount or 0)


def _record_error_rows(errors: Sequence[tuple[str, str, int | None]]) -> None:
    """HTTP/타임아웃 실패 품목을 ERROR 상태로 기록 (기존 OK 콘텐츠는 덮어쓰지 않음)."""
    if not errors:
        return
    deduped = {item_seq: (msg, http_status) for item_seq, msg, http_status in errors}
    engine = get_engine()
    now = datetime.datetime.now(datetime.UTC)
    rows: list[dict[str, Any]] = []
    for item_seq, (msg, http_status) in deduped.items():
        clean_msg = msg[:500]
        payload = {
            "item_seq": item_seq,
            "status": "ERROR",
            "http_status": http_status,
            "error_message": clean_msg,
        }
        rows.append(
            {
                "item_seq": item_seq,
                "http_status": http_status,
                "error_message": clean_msg,
                "last_checked_at": now,
                "row_hash": compute_enrichment_content_hash(payload),
            }
        )

    sql = text(
        """
        INSERT INTO src.nedrug_item_enrichment (
            item_seq, http_status, status, error_message, last_checked_at, row_hash
        )
        VALUES (
            :item_seq, :http_status, 'ERROR', :error_message, :last_checked_at, :row_hash
        )
        ON CONFLICT (item_seq) DO UPDATE SET
            http_status     = EXCLUDED.http_status,
            status          = CASE
                                  WHEN src.nedrug_item_enrichment.status = 'OK' THEN 'OK'
                                  ELSE 'ERROR'
                              END,
            error_message   = EXCLUDED.error_message,
            last_checked_at = EXCLUDED.last_checked_at,
            is_deleted      = FALSE,
            deleted_at      = NULL
        """
    )
    with engine.begin() as conn:
        conn.execute(sql, rows)


def _build_not_found_row(
    item_seq: str,
    final_url: str,
    cache_ts: str | None,
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "item_seq": item_seq,
        "is_rmp_target": None,
        "rmp_summary": None,
        "unit_weight_text": None,
        "pack_detail_text": None,
        "insert_pdf_url": None,
        "eguide_video_url": None,
        "ee_html": None,
        "ud_html": None,
        "nb_html": None,
        "has_html_table": False,
        "source_cache_ts": cache_ts,
        "source_url": final_url,
        "http_status": 404,
        "status": "NOT_FOUND",
        "error_message": "HTTP 404",
        "last_checked_at": datetime.datetime.now(datetime.UTC),
    }
    row["row_hash"] = compute_enrichment_content_hash(row)
    return row


def _check_structure_wap(parsed_200_count: int, parse_warn_count: int) -> None:
    """마크업 개편 감지 가드: 200 응답 10건 이상에서 80% 이상 파싱 실패 시 차단."""
    if parsed_200_count >= 10 and (parse_warn_count / parsed_200_count) >= 0.8:
        raise WapViolationError(
            f"[구조 변경 감지] {SOURCE_NAME}: 200 응답 {parsed_200_count}건 중 "
            f"{parse_warn_count}건({parse_warn_count / parsed_200_count * 100:.1f}%)에서 "
            "핵심 DOM 섹션을 찾지 못해 DB 적재를 중단했습니다."
        )


def sync_nedrug_enrichment(
    *,
    run_date: str | None = None,
    run_mode: str = "daily",
    limit: int = 100,
    item_seqs: Sequence[str] | None = None,
    retry_errors: bool = False,
    refresh_days: int = 90,
    force: bool = False,
    min_interval_sec: float = 0.8,
    jitter_sec: float = 0.6,
    flush_size: int = 25,
    client_factory: type[NedrugClient] = NedrugClient,
) -> NedrugSyncSummary:
    """의약품안전나라 증분 보강 수집 파이프라인 (독립 실행, 기존 OpenAPI와 격리)."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()

    candidates = select_nedrug_candidates(
        limit=limit,
        item_seqs=item_seqs,
        retry_errors=retry_errors,
        refresh_days=refresh_days,
    )
    summary = NedrugSyncSummary(candidates=len(candidates))

    if not candidates:
        print(f"[{SOURCE_NAME}] 수집 대상 품목이 없습니다 (스킵).")
        return summary

    print(
        f"[{SOURCE_NAME}] 증분 수집 시작 "
        f"(candidates={len(candidates):,}, force={force}, delay>={min_interval_sec:.1f}s)"
    )

    enr_buf: list[dict[str, Any]] = []
    prod_buf: list[dict[str, Any]] = []
    chg_buf: list[dict[str, Any]] = []
    touch_buf: list[str] = []
    err_buf: list[tuple[str, str, int | None]] = []
    parsed_200_count = 0

    def _flush(ctx_stats: UpsertStats) -> None:
        if enr_buf:
            st = upsert_records("src", "nedrug_item_enrichment", enr_buf, ["item_seq"])
            summary.enrichment_stats.add(st)
            ctx_stats.add(st)
            # 무변경(unchanged)으로 스킵된 품목도 last_checked_at을 갱신해 큐 후순위로 이동
            if st.unchanged > 0:
                touch_buf.extend(r["item_seq"] for r in enr_buf)
            enr_buf.clear()

        if prod_buf:
            st_p = upsert_records(
                "src",
                "nedrug_production_records",
                prod_buf,
                ["item_seq", "prod_year"],
            )
            summary.production_stats.add(st_p)
            prod_buf.clear()

        if chg_buf:
            st_c = upsert_records(
                "src",
                "nedrug_change_history",
                chg_buf,
                ["change_key"],
            )
            summary.change_history_stats.add(st_c)
            chg_buf.clear()

        if touch_buf:
            _touch_last_checked(touch_buf)
            touch_buf.clear()

        if err_buf:
            _record_error_rows(err_buf)
            err_buf.clear()

    with (
        etl_run(
            SOURCE_NAME,
            schema_name="src",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        BronzeWriter(SOURCE_NAME, mode="delta", run_date=today, run_id=ctx.run_id) as bw,
        client_factory(
            min_interval_sec=min_interval_sec,
            jitter_sec=jitter_sec,
        ) as client,
    ):
        ctx.api_total_count = len(candidates)
        ctx.bronze_path = bw.relative_path
        bw.api_total_count = len(candidates)

        try:
            for idx, cand in enumerate(candidates, start=1):
                known_ts = None if force else cand.source_cache_ts
                try:
                    res = client.fetch_item_detail(
                        cand.item_seq,
                        known_cache_ts=known_ts,
                    )
                except CircuitOpenError:
                    _check_structure_wap(parsed_200_count, summary.parse_warnings)
                    _flush(ctx.stats)
                    raise
                except httpx.HTTPError as exc:
                    summary.errors += 1
                    err_status = (
                        exc.response.status_code
                        if isinstance(exc, httpx.HTTPStatusError)
                        else None
                    )
                    err_buf.append((cand.item_seq, str(exc), err_status))
                    bw.write(
                        {
                            "item_seq": cand.item_seq,
                            "status": "ERROR",
                            "error": str(exc),
                        }
                    )
                    print(f"  [{SOURCE_NAME}] WARN item_seq={cand.item_seq}: {exc}")
                    continue

                if res.cache_hit:
                    summary.cache_hits += 1
                    ctx.stats.fetched += 1
                    ctx.stats.unchanged += 1
                    touch_buf.append(cand.item_seq)
                    bw.write(
                        {
                            "item_seq": cand.item_seq,
                            "status_code": res.status_code,
                            "cache_hit": True,
                            "cache_ts": res.cache_ts,
                        }
                    )
                elif res.status_code == 404 or res.html is None:
                    summary.not_found += 1
                    enr_buf.append(
                        _build_not_found_row(
                            cand.item_seq,
                            res.final_url,
                            res.cache_ts,
                        )
                    )
                    bw.write(
                        {
                            "item_seq": cand.item_seq,
                            "status_code": res.status_code,
                            "status": "NOT_FOUND",
                            "final_url": res.final_url,
                        }
                    )
                else:
                    parsed = parse_item_detail_html(
                        cand.item_seq,
                        res.html,
                        final_url=res.final_url,
                        http_status=res.status_code,
                    )
                    parsed_200_count += 1
                    if parsed.enrichment["status"] == "PARSE_WARN":
                        summary.parse_warnings += 1

                    enr_buf.append(parsed.enrichment)
                    prod_buf.extend(parsed.production_records)
                    chg_buf.extend(parsed.change_history)

                    bw.write(
                        {
                            "item_seq": cand.item_seq,
                            "status_code": res.status_code,
                            "cache_hit": False,
                            "cache_ts": res.cache_ts,
                            "status": parsed.enrichment["status"],
                            "is_rmp_target": parsed.enrichment["is_rmp_target"],
                            "has_html_table": parsed.enrichment["has_html_table"],
                            "prod_count": len(parsed.production_records),
                            "change_count": len(parsed.change_history),
                            "warnings": parsed.parse_warnings,
                        }
                    )

                if len(enr_buf) + len(touch_buf) + len(err_buf) >= flush_size:
                    _check_structure_wap(parsed_200_count, summary.parse_warnings)
                    _flush(ctx.stats)

                if idx % 25 == 0:
                    elapsed = time.perf_counter() - started
                    print(
                        f"  [{SOURCE_NAME}] {idx:,}/{len(candidates):,} | "
                        f"cache_hit={summary.cache_hits:,}, warn={summary.parse_warnings:,}, "
                        f"err={summary.errors:,} | elapsed={elapsed:.1f}s"
                    )

            _check_structure_wap(parsed_200_count, summary.parse_warnings)
            _flush(ctx.stats)
        except WapViolationError:
            enr_buf.clear()
            prod_buf.clear()
            chg_buf.clear()
            touch_buf.clear()
            err_buf.clear()
            raise

    elapsed = time.perf_counter() - started
    print(
        f"[{SOURCE_NAME}] 완료 ({elapsed:.1f}s) | "
        f"cand={summary.candidates:,}, cache_hit={summary.cache_hits:,}, "
        f"404={summary.not_found:,}, warn={summary.parse_warnings:,}, err={summary.errors:,}\n"
        f"  - enrichment : ins={summary.enrichment_stats.inserted:,}, "
        f"upd={summary.enrichment_stats.updated:,}, unchg={summary.enrichment_stats.unchanged:,}\n"
        f"  - production : ins={summary.production_stats.inserted:,}, "
        f"upd={summary.production_stats.updated:,}, unchg={summary.production_stats.unchanged:,}\n"
        f"  - changes    : ins={summary.change_history_stats.inserted:,}, "
        f"upd={summary.change_history_stats.updated:,}, unchg={summary.change_history_stats.unchanged:,}"
    )
    return summary
