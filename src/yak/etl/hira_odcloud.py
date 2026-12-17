from __future__ import annotations

import argparse
import datetime
import math
import os
import re
import time
from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx

from yak.bronze import BronzeWriter
from yak.config import get_settings
from yak.db import UpsertStats, soft_delete_missing, upsert_records
from yak.http import ApiRequestError, create_http_client, request_with_retry
from yak.ops import WapViolationError, etl_run
from yak.utils import clean_str, parse_bool_yn, parse_date, parse_int, sha256_key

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

STD_CODE_NAMESPACE = "15067462/v1"
DEFAULT_STD_CODE_URL = (
    "https://api.odcloud.kr/api/15067462/v1/uddi:809646c2-7da2-4073-b23f-b0eeff3904d0"
)

SUPPLY_TARGET_NAMESPACE = "15054463/v1"
DEFAULT_SUPPLY_TARGET_URL = (
    "https://api.odcloud.kr/api/15054463/v1/uddi:45d57dc0-7039-4943-8c7a-96f844e814fa"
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

_STD_CODE_REQUIRED_KEYS = (
    "표준코드",
    "품목기준코드",
    "한글상품명",
    "제품총수량",
    "전문일반구분",
    "특수관리약품구분",
)

_NON_SPECIAL_LABELS = frozenset(
    {"해당사항없음", "해당없음", "없음", "-", "N", "NO", "0"}
)
_EMPTY_CODE_TOKENS = frozenset({"0", "-", "없음", "해당없음", "해당사항없음"})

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


def _clean_code_token(val: str | None, max_len: int = 20) -> str | None:
    if not val or val in _EMPTY_CODE_TOKENS:
        return None
    return val[:max_len]


def fetch_odcloud_pages(
    client: httpx.Client,
    api_url: str,
    *,
    per_page: int = 1000,
    workers: int = 4,
    delay: float = 0.0,
) -> Iterator[tuple[int, int, list[dict[str, Any]]]]:
    key = get_settings().data_go_kr_api_key
    if not key:
        raise ApiRequestError("DATA_GO_KR_API_KEY 환경변수가 비어 있습니다.")

    def _get_page(p_no: int) -> tuple[int, list[dict[str, Any]]]:
        resp = request_with_retry(
            client,
            api_url,
            params={"page": p_no, "perPage": per_page, "serviceKey": key},
        )
        payload = resp.json()
        t_cnt = int(payload.get("totalCount") or 0)
        rows = [r for r in (payload.get("data") or []) if isinstance(r, dict)]
        return t_cnt, rows

    total_count, first_rows = _get_page(1)
    total_pages = math.ceil(total_count / per_page) if total_count else 0
    yield 1, total_count, first_rows
    if total_pages <= 1 or not first_rows:
        return

    if workers <= 1:
        for page in range(2, total_pages + 1):
            _, rows = _get_page(page)
            yield page, total_count, rows
            if not rows:
                break
            if delay > 0:
                time.sleep(delay)
        return

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for batch_start in range(2, total_pages + 1, workers * 2):
            batch_pages = list(
                range(batch_start, min(batch_start + workers * 2, total_pages + 1))
            )
            futures = [(p_no, pool.submit(_get_page, p_no)) for p_no in batch_pages]
            for p_no, fut in futures:
                _, rows = fut.result()
                yield p_no, total_count, rows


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


def transform_std_code_row(raw: dict[str, Any]) -> dict[str, Any] | None:
    """심평원 약가마스터 의약품표준코드(15067462/v1) 단일 행 정형 변환."""
    norm = _normalize_row(raw)
    kd_raw = norm.get("표준코드")
    if not kd_raw:
        return None
    if kd_raw.isdigit() and len(kd_raw) < 13:
        kd_raw = kd_raw.zfill(13)
    if len(kd_raw) < 12:
        return None
    kd_barcode = kd_raw[:13]

    rep_raw = norm.get("대표코드")
    if rep_raw and rep_raw.isdigit() and len(rep_raw) < 13:
        rep_raw = rep_raw.zfill(13)
    rep_kd_barcode = rep_raw[:13] if rep_raw and len(rep_raw) >= 12 else None

    rev_edi = _clean_code_token(norm.get("제품코드(개정후)"), 20)
    if rev_edi and rev_edi.isdigit() and len(rev_edi) < 9:
        rev_edi = rev_edi.zfill(9)
    edi_code = rev_edi if (rev_edi and len(rev_edi) == 9) else kd_barcode[3:12]

    item_seq = _clean_code_token(norm.get("품목기준코드"), 20)
    qty_parsed = parse_int(norm.get("제품총수량"))
    pack_total_qty = (
        qty_parsed if (qty_parsed is not None and qty_parsed >= 0) else None
    )

    special_mgmt = norm.get("특수관리약품구분")
    is_special_drug = bool(
        special_mgmt and special_mgmt.upper() not in _NON_SPECIAL_LABELS
    )

    atc_raw = _clean_code_token(norm.get("국제표준코드(ATC코드)"), 20)
    atc_code = atc_raw.upper() if atc_raw else None

    return {
        "kd_barcode": kd_barcode,
        "rep_kd_barcode": rep_kd_barcode,
        "edi_code": edi_code,
        "revised_edi_code": rev_edi,
        "item_seq": item_seq,
        "std_name": norm.get("한글상품명") or "(미기재)",
        "entp_name": norm.get("업체명"),
        "drug_spec": _clean_code_token(norm.get("약품규격"), 200),
        "pack_total_qty": pack_total_qty,
        "form_name": (norm.get("제형구분") or "")[:100] or None,
        "pack_form": _clean_code_token(norm.get("포장형태"), 200),
        "etc_otc_name": (norm.get("전문일반구분") or "")[:30] or None,
        "special_mgmt_type": (special_mgmt or "")[:60] or None,
        "is_safety_otc": bool(norm.get("비고") and "안전상비" in str(norm.get("비고"))),
        "is_special_drug": is_special_drug,
        "ingr_code": _clean_code_token(norm.get("일반명코드(성분명코드)"), 20),
        "atc_code": atc_code,
        "permit_date": parse_date(norm.get("품목허가일자")),
        "cancel_date": parse_date(norm.get("취소일자")),
        "transfer_start_date": parse_date(norm.get("양도양수적용(공고)일자")),
        "transfer_end_date": parse_date(norm.get("양도양수종료일자")),
        "is_serial_excluded": parse_bool_yn(norm.get("일련번호생략여부")),
        "serial_excl_reason": _clean_code_token(norm.get("일련번호생략사유"), 200),
        "reader_type_name": (norm.get("의약품판독장비구분") or "")[:50] or None,
        "remark": norm.get("비고"),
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


def sync_hira_std_codes(
    *,
    run_mode: str = "full",
    run_date: str | None = None,
    url_override: str | None = None,
) -> UpsertStats:
    """심평원 약가마스터 의약품표준코드(15067462/v1) 최신 UDDI 자동 탐색 · 무인 전량 동기화."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    pk_columns = ["kd_barcode"]

    with (
        etl_run(
            "hira_std_code_master",
            schema_name="src",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        create_http_client(timeout=60.0) as client,
        BronzeWriter("hira_std_code_master", mode="full", run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path
        api_url, summary = _resolve_target_url(
            client,
            namespace=STD_CODE_NAMESPACE,
            default_url=DEFAULT_STD_CODE_URL,
            env_var="HIRA_STD_CODE_API_URL",
            url_override=url_override,
        )
        print(f"[hira_std_code_master] 엔드포인트: {api_url} ({summary})")

        buffer: list[dict[str, Any]] = []
        active_keys: set[tuple[Any, ...]] = set()
        wap_checked = False
        header_checked = False
        api_total = 0

        for page, total_count, raw_items in fetch_odcloud_pages(
            client, api_url, per_page=1000, workers=4
        ):
            if not wap_checked:
                api_total = total_count
                ctx.api_total_count = total_count
                bw.api_total_count = total_count
                ctx.assert_wap_safe(total_count)
                wap_checked = True
                print(f"[hira_std_code_master] 수집 시작 (api_total={total_count:,})")

            if not header_checked and raw_items:
                sample_keys = {str(k).strip() for k in raw_items[0]}
                missing = [k for k in _STD_CODE_REQUIRED_KEYS if k not in sample_keys]
                if missing:
                    raise KeyError(f"hira_std_code_master 필수 컬럼 누락: {missing}")
                header_checked = True

            for raw in raw_items:
                bw.write(raw)
                rec = transform_std_code_row(raw)
                if rec is None:
                    continue
                active_keys.add((rec["kd_barcode"],))
                buffer.append(rec)

            if len(buffer) >= 5000:
                ctx.stats.add(
                    upsert_records(
                        "src",
                        "hira_std_code_master",
                        buffer,
                        pk_columns,
                        chunk_size=1500,
                    )
                )
                buffer.clear()

            if page % 50 == 0:
                print(
                    f"  [hira_std_code_master] page={page:,} | "
                    f"raw={bw.record_count:,}/{api_total:,} ({time.perf_counter() - started:.1f}s)"
                )

        if buffer:
            ctx.stats.add(
                upsert_records(
                    "src",
                    "hira_std_code_master",
                    buffer,
                    pk_columns,
                    chunk_size=1500,
                )
            )
            buffer.clear()

        if api_total > 0 and bw.record_count < int(api_total * 0.95):
            raise WapViolationError(
                f"[수집 불완전] hira_std_code_master: total={api_total:,} vs 실수집={bw.record_count:,}"
            )

        if active_keys:
            ctx.stats.deleted = soft_delete_missing(
                "src", "hira_std_code_master", pk_columns, active_keys
            )

        elapsed = time.perf_counter() - started
        print(
            f"[hira_std_code_master] 완료 ({elapsed:.1f}s) | "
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


def transform_supply_target_row(raw: dict[str, Any]) -> dict[str, Any] | None:
    """심평원 생산·수입·공급중단 보고대상 의약품(15054463/v1) 단일 행 정형 변환."""
    norm = _normalize_row(raw)
    item_seq = _clean_code_token(norm.get("품목기준코드"), 20)
    rep_raw = _clean_code_token(norm.get("대표코드") or norm.get("표준코드"), 20)
    if rep_raw and rep_raw.isdigit() and 9 < len(rep_raw) < 13:
        rep_raw = rep_raw.zfill(13)
    item_name = norm.get("제품명") or norm.get("품목명")
    if not item_seq and not rep_raw and not item_name:
        return None

    year_int = parse_int(norm.get("공고년도") or norm.get("공고연도"))
    announce_year = (
        year_int if (year_int is not None and 1990 <= year_int <= 2100) else None
    )
    etc_otc = norm.get("전문일반 구분") or norm.get("전문일반구분")
    atc_raw = _clean_code_token(norm.get("ATC코드"), 20)
    atc_code = atc_raw.upper() if atc_raw else None
    tkey = sha256_key(announce_year, rep_raw, item_seq, item_name)

    return {
        "target_key": tkey,
        "item_seq": item_seq,
        "rep_code": rep_raw,
        "item_name": item_name,
        "entp_name": norm.get("업체명"),
        "etc_otc_name": etc_otc[:30] if etc_otc else None,
        "atc_code": atc_code,
        "announce_year": announce_year,
    }


def sync_hira_supply_targets(
    *,
    run_mode: str = "full",
    run_date: str | None = None,
    url_override: str | None = None,
) -> UpsertStats:
    """심평원 생산·수입·공급중단 보고대상 의약품(15054463/v1) 최신 UDDI 자동 탐색 · 무인 동기화."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()
    pk_columns = ["target_key"]

    with (
        etl_run(
            "hira_supply_report_targets",
            schema_name="src",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        create_http_client(timeout=45.0) as client,
        BronzeWriter("hira_supply_report_targets", mode="full", run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path
        api_url, summary = _resolve_target_url(
            client,
            namespace=SUPPLY_TARGET_NAMESPACE,
            default_url=DEFAULT_SUPPLY_TARGET_URL,
            env_var="HIRA_SUPPLY_TARGET_API_URL",
            url_override=url_override,
        )
        print(f"[hira_supply_report_targets] 엔드포인트: {api_url} ({summary})")

        buffer: list[dict[str, Any]] = []
        active_keys: set[tuple[Any, ...]] = set()
        wap_checked = False
        header_checked = False
        api_total = 0

        for _page, total_count, raw_items in fetch_odcloud_pages(client, api_url):
            if not wap_checked:
                api_total = total_count
                ctx.api_total_count = total_count
                bw.api_total_count = total_count
                ctx.assert_wap_safe(total_count)
                wap_checked = True
                print(
                    f"[hira_supply_report_targets] 수집 시작 (api_total={total_count:,})"
                )

            if not header_checked and raw_items:
                sample_keys = {str(k).strip() for k in raw_items[0]}
                if "품목기준코드" not in sample_keys and "대표코드" not in sample_keys:
                    raise KeyError(
                        f"hira_supply_report_targets 필수 식별 컬럼 누락: {sample_keys}"
                    )
                header_checked = True

            for raw in raw_items:
                bw.write(raw)
                rec = transform_supply_target_row(raw)
                if rec is None:
                    continue
                k_tup = (rec["target_key"],)
                if k_tup in active_keys:
                    continue
                active_keys.add(k_tup)
                buffer.append(rec)

            if len(buffer) >= 2000:
                ctx.stats.add(
                    upsert_records(
                        "src", "hira_supply_report_targets", buffer, pk_columns
                    )
                )
                buffer.clear()

        if buffer:
            ctx.stats.add(
                upsert_records("src", "hira_supply_report_targets", buffer, pk_columns)
            )
            buffer.clear()

        if api_total > 0 and bw.record_count < int(api_total * 0.95):
            raise WapViolationError(
                f"[수집 불완전] hira_supply_report_targets: total={api_total:,} vs 실수집={bw.record_count:,}"
            )

        if active_keys:
            ctx.stats.deleted = soft_delete_missing(
                "src", "hira_supply_report_targets", pk_columns, active_keys
            )

        elapsed = time.perf_counter() - started
        print(
            f"[hira_supply_report_targets] 완료 ({elapsed:.1f}s) | "
            f"fetched={ctx.stats.fetched:,}, ins={ctx.stats.inserted:,}, "
            f"upd={ctx.stats.updated:,}, unchg={ctx.stats.unchanged:,}, "
            f"del={ctx.stats.deleted:,} | bronze={bw.relative_path}"
        )
        return ctx.stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="심평원 odcloud 3종(ATC 매핑 · KCD 상병마스터 · 의약품표준코드) ETL"
    )
    parser.add_argument(
        "--target",
        choices=["atc", "disease", "std_code", "supply_target", "all"],
        default="all",
    )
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
    if args.target in {"std_code", "all"}:
        sync_hira_std_codes(
            run_mode=args.mode,
            run_date=args.run_date,
            url_override=args.url if args.target == "std_code" else None,
        )
    if args.target in {"supply_target", "all"}:
        sync_hira_supply_targets(
            run_mode=args.mode,
            run_date=args.run_date,
            url_override=args.url if args.target == "supply_target" else None,
        )


if __name__ == "__main__":
    main()
