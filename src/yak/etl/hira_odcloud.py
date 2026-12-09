from __future__ import annotations

import argparse
import datetime
import math
import os
import re
import time
from collections.abc import Iterator, Sequence
from typing import Any

import httpx

from yak.bronze import BronzeWriter
from yak.config import get_settings
from yak.db import UpsertStats, soft_delete_missing, upsert_records
from yak.http import ApiRequestError, create_http_client, request_with_retry
from yak.ops import WapViolationError, etl_run
from yak.utils import clean_str

ODCLOUD_API_BASE = "https://api.odcloud.kr/api"
ODCLOUD_OAS_URL = "https://infuser.odcloud.kr/oas/docs"

ATC_NAMESPACE = "15118958/v1"
DEFAULT_ATC_URL = (
    "https://api.odcloud.kr/api/15118958/v1/uddi:2cb18994-fd32-419a-b389-8441beeecc01"
)

DISEASE_NAMESPACE = "15067467/v1"
DEFAULT_DISEASE_URL = (
    "https://api.odcloud.kr/api/15067467/v1/uddi:8c640eb3-d877-4d6a-a4bd-d326f1688d69"
)

_ATC_REQUIRED_KEYS = (
    "식약분류",
    "주성분코드",
    "제품코드",
    "제품명",
    "업체명",
    "ATC코드",
    "ATC코드 명칭",
)

_DISEASE_COLUMN_MAP = {
    "상병기호": "disease_code",
    "한글명": "disease_kor_name",
    "영문명": "disease_eng_name",
    "완전코드구분": "complete_flag",
    "주상병사용구분": "main_disease_flag",
    "성별구분": "sex_type",
    "하한연령": "min_age",
    "상한연령": "max_age",
    "양한방구분": "med_type",
    "법정감염병구분": "infect_type",
}

_DISEASE_META_COLS = (
    "disease_eng_name",
    "complete_flag",
    "main_disease_flag",
    "sex_type",
    "min_age",
    "max_age",
    "med_type",
    "infect_type",
)


def _extract_date_key(summary: str) -> str:
    dates = re.findall(r"20\d{6}", summary)
    return dates[-1] if dates else "00000000"


def resolve_latest_odcloud_url(
    client: httpx.Client,
    namespace: str,
    default_url: str,
) -> tuple[str, str]:
    """odcloud OAS 명세에서 기준일이 가장 최신인 uddi 경로를 자동 탐색."""
    try:
        resp = client.get(
            ODCLOUD_OAS_URL, params={"namespace": namespace}, timeout=15.0
        )
        resp.raise_for_status()
        paths = resp.json().get("paths", {})
        candidates: list[tuple[str, str, str]] = []
        for path, info in paths.items():
            summary = str(info.get("get", {}).get("summary", ""))
            candidates.append((_extract_date_key(summary), path, summary))
        if candidates:
            candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
            _, latest_path, latest_summary = candidates[0]
            return f"{ODCLOUD_API_BASE}{latest_path}", latest_summary
    except (httpx.HTTPError, ValueError) as err:
        print(f"  [안내] OAS 자동 탐색 실패 ({err}) -> 기본 URL 사용")
    return default_url, "default"


def _normalize_row(raw: dict[str, Any]) -> dict[str, str | None]:
    return {str(k).strip(): clean_str(v) for k, v in raw.items()}


def fetch_odcloud_pages(
    client: httpx.Client,
    api_url: str,
    *,
    per_page: int = 1000,
    delay: float = 0.05,
) -> Iterator[tuple[int, int, list[dict[str, Any]]]]:
    key = get_settings().data_go_kr_api_key
    if not key:
        raise ApiRequestError("DATA_GO_KR_API_KEY 환경변수가 비어 있습니다.")

    page = 1
    total_pages = 1
    while page <= total_pages:
        resp = request_with_retry(
            client,
            api_url,
            params={"page": page, "perPage": per_page, "serviceKey": key},
        )
        payload = resp.json()
        total_count = int(payload.get("totalCount") or 0)
        data = payload.get("data") or []
        total_pages = math.ceil(total_count / per_page) if total_count else 0

        yield page, total_count, [r for r in data if isinstance(r, dict)]

        if total_pages == 0 or not data or page >= total_pages:
            break
        page += 1
        if delay > 0:
            time.sleep(delay)


def transform_atc_row(raw: dict[str, Any]) -> dict[str, Any] | None:
    norm = _normalize_row(raw)
    edi = norm.get("제품코드")
    atc = norm.get("ATC코드")
    if not edi or not atc:
        return None
    if edi.isdigit() and len(edi) < 9:
        edi = edi.zfill(9)
    return {
        "edi_code": edi[:20],
        "atc_code": atc[:20],
        "atc_name": norm.get("ATC코드 명칭"),
        "ingr_code": norm.get("주성분코드"),
        "meft_div_no": norm.get("식약분류"),
        "item_name": norm.get("제품명"),
        "entp_name": norm.get("업체명"),
    }


def transform_disease_rows(raw_rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """동일 상병기호 중복 행의 첫 행을 대표명으로 두고 나머지를 동의어로 병합."""
    grouped: dict[str, dict[str, Any]] = {}
    kor_aliases: dict[str, list[str]] = {}
    eng_aliases: dict[str, list[str]] = {}

    for raw in raw_rows:
        norm = _normalize_row(raw)
        code = norm.get("상병기호")
        kor = norm.get("한글명")
        if not code or not kor:
            continue

        mapped = {dst: norm.get(src) for src, dst in _DISEASE_COLUMN_MAP.items()}
        eng = mapped["disease_eng_name"]

        if code not in grouped:
            grouped[code] = mapped
            kor_aliases[code] = []
            eng_aliases[code] = []
            continue

        base = grouped[code]
        for meta_col in _DISEASE_META_COLS:
            if base[meta_col] is None and mapped[meta_col] is not None:
                base[meta_col] = mapped[meta_col]

        if kor != base["disease_kor_name"] and kor not in kor_aliases[code]:
            kor_aliases[code].append(kor)
        if eng and eng != base["disease_eng_name"] and eng not in eng_aliases[code]:
            eng_aliases[code].append(eng)

    records: list[dict[str, Any]] = []
    for code, base in grouped.items():
        k_list = kor_aliases[code]
        e_list = eng_aliases[code]
        base["synonyms_kor"] = " | ".join(k_list) if k_list else None
        base["synonyms_eng"] = " | ".join(e_list) if e_list else None
        base["alias_count"] = len(k_list)
        records.append(base)
    return records


def _resolve_target_url(
    client: httpx.Client,
    *,
    namespace: str,
    default_url: str,
    env_var: str,
    url_override: str | None,
) -> tuple[str, str]:
    explicit = url_override or os.environ.get(env_var, "").strip()
    if explicit:
        return explicit, "explicit"
    return resolve_latest_odcloud_url(client, namespace, default_url)


def sync_hira_atc(
    *,
    run_mode: str = "full",
    run_date: str | None = None,
    url_override: str | None = None,
) -> UpsertStats:
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    pk_columns = ["edi_code", "atc_code"]

    with (
        etl_run(
            "hira_atc_master", schema_name="src", run_mode=run_mode, watermark_to=today
        ) as ctx,
        create_http_client(timeout=45.0) as client,
        BronzeWriter("hira_atc_master", mode="full", run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path
        api_url, summary = _resolve_target_url(
            client,
            namespace=ATC_NAMESPACE,
            default_url=DEFAULT_ATC_URL,
            env_var="HIRA_ATC_API_URL",
            url_override=url_override,
        )
        print(f"[hira_atc_master] 엔드포인트: {api_url} ({summary})")

        buffer: list[dict[str, Any]] = []
        active_keys: set[tuple[Any, ...]] = set()
        wap_checked = False
        header_checked = False
        api_total = 0

        for page, total_count, raw_items in fetch_odcloud_pages(client, api_url):
            if not wap_checked:
                api_total = total_count
                ctx.api_total_count = total_count
                bw.api_total_count = total_count
                ctx.assert_wap_safe(total_count)
                wap_checked = True
                print(f"[hira_atc_master] 수집 시작 (api_total={total_count:,})")

            if not header_checked and raw_items:
                sample_keys = {str(k).strip() for k in raw_items[0]}
                missing = [k for k in _ATC_REQUIRED_KEYS if k not in sample_keys]
                if missing:
                    raise KeyError(f"hira_atc_master 필수 컬럼 누락: {missing}")
                header_checked = True

            for raw in raw_items:
                bw.write(raw)
                rec = transform_atc_row(raw)
                if rec is None:
                    continue
                active_keys.add((rec["edi_code"], rec["atc_code"]))
                buffer.append(rec)

            if len(buffer) >= 2000:
                ctx.stats.add(
                    upsert_records("src", "hira_atc_master", buffer, pk_columns)
                )
                buffer.clear()

            if page % 10 == 0:
                print(
                    f"  [hira_atc_master] page={page:,} | raw={bw.record_count:,}/{api_total:,}"
                )

        if buffer:
            ctx.stats.add(upsert_records("src", "hira_atc_master", buffer, pk_columns))
            buffer.clear()

        if api_total > 0 and bw.record_count < int(api_total * 0.95):
            raise WapViolationError(
                f"[수집 불완전] hira_atc_master: total={api_total:,} vs 실수집={bw.record_count:,}"
            )

        if active_keys:
            ctx.stats.deleted = soft_delete_missing(
                "src", "hira_atc_master", pk_columns, active_keys
            )

        elapsed = time.perf_counter() - started
        print(
            f"[hira_atc_master] 완료 ({elapsed:.1f}s) | "
            f"fetched={ctx.stats.fetched:,}, ins={ctx.stats.inserted:,}, "
            f"upd={ctx.stats.updated:,}, unchg={ctx.stats.unchanged:,}, "
            f"del={ctx.stats.deleted:,} | bronze={bw.relative_path}"
        )
        return ctx.stats


def sync_hira_disease(
    *,
    run_mode: str = "full",
    run_date: str | None = None,
    url_override: str | None = None,
) -> UpsertStats:
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    pk_columns = ["disease_code"]

    with (
        etl_run(
            "hira_disease_master",
            schema_name="src",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        create_http_client(timeout=45.0) as client,
        BronzeWriter("hira_disease_master", mode="full", run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path
        api_url, summary = _resolve_target_url(
            client,
            namespace=DISEASE_NAMESPACE,
            default_url=DEFAULT_DISEASE_URL,
            env_var="HIRA_DISEASE_API_URL",
            url_override=url_override,
        )
        print(f"[hira_disease_master] 엔드포인트: {api_url} ({summary})")

        all_raw: list[dict[str, Any]] = []
        wap_checked = False
        header_checked = False
        api_total = 0

        for page, total_count, raw_items in fetch_odcloud_pages(client, api_url):
            if not wap_checked:
                api_total = total_count
                ctx.api_total_count = total_count
                bw.api_total_count = total_count
                ctx.assert_wap_safe(total_count)
                wap_checked = True
                print(f"[hira_disease_master] 수집 시작 (api_total={total_count:,})")

            if not header_checked and raw_items:
                sample_keys = {str(k).strip() for k in raw_items[0]}
                missing = [k for k in _DISEASE_COLUMN_MAP if k not in sample_keys]
                if missing:
                    raise KeyError(f"hira_disease_master 필수 컬럼 누락: {missing}")
                header_checked = True

            for raw in raw_items:
                bw.write(raw)
                all_raw.append(raw)

            if page % 10 == 0:
                print(
                    f"  [hira_disease_master] page={page:,} | raw={bw.record_count:,}/{api_total:,}"
                )

        if api_total > 0 and bw.record_count < int(api_total * 0.95):
            raise WapViolationError(
                f"[수집 불완전] hira_disease_master: total={api_total:,} vs 실수집={bw.record_count:,}"
            )

        records = transform_disease_rows(all_raw)
        total_aliases = sum(int(r["alias_count"]) for r in records)
        print(
            f"  [hira_disease_master] 원본 {len(all_raw):,}행 -> "
            f"고유 상병 {len(records):,}건 (동의어 {total_aliases:,}건)"
        )

        if records:
            ctx.stats.add(
                upsert_records(
                    "src", "hira_disease_master", records, pk_columns, chunk_size=1500
                )
            )
            active_keys = {(r["disease_code"],) for r in records}
            ctx.stats.deleted = soft_delete_missing(
                "src", "hira_disease_master", pk_columns, active_keys
            )

        elapsed = time.perf_counter() - started
        print(
            f"[hira_disease_master] 완료 ({elapsed:.1f}s) | "
            f"fetched={ctx.stats.fetched:,}, ins={ctx.stats.inserted:,}, "
            f"upd={ctx.stats.updated:,}, unchg={ctx.stats.unchanged:,}, "
            f"del={ctx.stats.deleted:,} | bronze={bw.relative_path}"
        )
        return ctx.stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="심평원 odcloud 2종(ATC 매핑 · KCD 상병마스터) ETL"
    )
    parser.add_argument("--target", choices=["atc", "disease", "all"], default="all")
    parser.add_argument("--mode", choices=["full", "monthly"], default="full")
    parser.add_argument("--run-date", default=None, help="YYYYMMDD (기본: 오늘)")
    parser.add_argument(
        "--url", default=None, help="단일 타깃 실행 시 odcloud URL 직접 지정"
    )
    args = parser.parse_args()

    if args.target in {"atc", "all"}:
        sync_hira_atc(
            run_mode=args.mode,
            run_date=args.run_date,
            url_override=args.url if args.target == "atc" else None,
        )
    if args.target in {"disease", "all"}:
        sync_hira_disease(
            run_mode=args.mode,
            run_date=args.run_date,
            url_override=args.url if args.target == "disease" else None,
        )


if __name__ == "__main__":
    main()
