from __future__ import annotations

import datetime
import time
from collections.abc import Callable, Sequence
from typing import Any

from yak.bronze import BronzeWriter
from yak.db import UpsertStats, soft_delete_missing, upsert_records
from yak.http import create_http_client, fetch_datagokr_pages
from yak.ops import WapViolationError, etl_run

TransformFn = Callable[[dict[str, Any]], dict[str, Any] | None]


def run_datagokr_full(
    *,
    source_name: str,
    url: str,
    pk_columns: Sequence[str],
    transform: TransformFn,
    schema: str = "src",
    run_mode: str = "full",
    bronze_mode: str = "full",
    run_date: str | None = None,
    watermark_from: str | None = None,
    watermark_to: str | None = None,
    extra_params: dict[str, Any] | None = None,
    num_of_rows: int = 100,
    response_format: str = "json",
    page_param: str = "pageNo",
    rows_param: str = "numOfRows",
    type_param: str | None = "type",
    timeout: float = 45.0,
    delay: float = 0.0,
    flush_size: int = 2000,
    enable_soft_delete: bool = True,
    check_wap: bool = True,
    log_every_pages: int = 50,
) -> UpsertStats:
    """Data.go.kr 수집 -> Bronze 저장 -> Hash-Diff UPSERT -> Soft Delete 표준 러너."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    wm_to = watermark_to or today
    started = time.perf_counter()

    with (
        etl_run(
            source_name,
            schema_name=schema,
            run_mode=run_mode,
            watermark_from=watermark_from,
            watermark_to=wm_to,
        ) as ctx,
        create_http_client(timeout=timeout) as client,
        BronzeWriter(source_name, mode=bronze_mode, run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path
        buffer: list[dict[str, Any]] = []
        active_keys: set[tuple[Any, ...]] = set()
        wap_checked = False
        api_total = 0

        for page_no, total_count, raw_items in fetch_datagokr_pages(
            client,
            url,
            extra_params=extra_params,
            num_of_rows=num_of_rows,
            response_format=response_format,
            page_param=page_param,
            rows_param=rows_param,
            type_param=type_param,
            delay=delay,
        ):
            if not wap_checked:
                api_total = total_count
                ctx.api_total_count = total_count
                bw.api_total_count = total_count
                if check_wap:
                    ctx.assert_wap_safe(total_count)
                wap_checked = True
                print(
                    f"[{source_name}] 수집 시작 "
                    f"(api_total={total_count:,}, mode={run_mode}, bronze={bronze_mode})"
                )

            for raw in raw_items:
                bw.write(raw)
                rec = transform(raw)
                if rec is None:
                    continue
                active_keys.add(tuple(rec[c] for c in pk_columns))
                buffer.append(rec)

            if len(buffer) >= flush_size:
                ctx.stats.add(upsert_records(schema, source_name, buffer, pk_columns))
                buffer.clear()

            if page_no % log_every_pages == 0:
                elapsed = time.perf_counter() - started
                print(
                    f"  [{source_name}] page={page_no:,} | "
                    f"raw={bw.record_count:,}/{api_total:,} | elapsed={elapsed:.1f}s"
                )

        if buffer:
            ctx.stats.add(upsert_records(schema, source_name, buffer, pk_columns))
            buffer.clear()

        if check_wap and api_total > 0 and bw.record_count < int(api_total * 0.95):
            raise WapViolationError(
                f"[수집 불완전] {source_name}: API totalCount={api_total:,} 대비 "
                f"실수집 {bw.record_count:,}건 (95% 미만) — Soft Delete 및 커밋 중단"
            )

        if bw.record_count > 0 and ctx.stats.fetched < max(
            1, int(bw.record_count * 0.5)
        ):
            raise WapViolationError(
                f"[변환 급감 차단] {source_name}: 원본 {bw.record_count:,}건 대비 "
                f"변환 통과 {ctx.stats.fetched:,}건 (50% 미만 — 응답 구조 변경 의심)"
            )

        if enable_soft_delete and active_keys:
            ctx.stats.deleted = soft_delete_missing(
                schema, source_name, pk_columns, active_keys
            )

        elapsed = time.perf_counter() - started
        print(
            f"[{source_name}] 완료 ({elapsed:.1f}s) | "
            f"fetched={ctx.stats.fetched:,}, ins={ctx.stats.inserted:,}, "
            f"upd={ctx.stats.updated:,}, unchg={ctx.stats.unchanged:,}, "
            f"del={ctx.stats.deleted:,} | bronze={bw.relative_path}"
        )
        return ctx.stats
