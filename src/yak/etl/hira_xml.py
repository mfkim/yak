from __future__ import annotations

import argparse
import datetime
from typing import Any

from yak.db import UpsertStats
from yak.etl.runner import run_datagokr_full
from yak.utils import clean_str, parse_date, parse_int

URL_HIRA_DGAMT = "https://apis.data.go.kr/B551182/dgamtCrtrInfoService1.2/getDgamtList"
URL_HIRA_INGR = (
    "https://apis.data.go.kr/B551182/msupCmpnMeftInfoService/getMajorCmpnNmCdList"
)
_FALLBACK_DATE = datetime.date(1900, 1, 1)


def _normalize_edi(val: Any) -> str | None:
    s = clean_str(val)
    if not s:
        return None
    if s.isdigit() and len(s) < 9:
        return s.zfill(9)
    return s[:9]


def _non_negative_int(val: Any) -> int | None:
    n = parse_int(val)
    return n if n is not None and n >= 0 else None


def transform_hira_dgamt(raw: dict[str, Any]) -> dict[str, Any] | None:
    edi_code = _normalize_edi(raw.get("mdsCd"))
    if not edi_code:
        return None
    apply_start_date = parse_date(raw.get("adtStaDd")) or _FALLBACK_DATE
    return {
        "edi_code": edi_code,
        "apply_start_date": apply_start_date,
        "item_name": clean_str(raw.get("itmNm")) or "(미기재)",
        "entp_name": clean_str(raw.get("mnfEntpNm")),
        "ingr_code": clean_str(raw.get("gnlNmCd")),
        "meft_div_no": clean_str(raw.get("meftDivNo")),
        "route": clean_str(raw.get("injcPthNm")),
        "spec": clean_str(raw.get("nomNm")),
        "unit": clean_str(raw.get("unit")),
        "max_price": _non_negative_int(raw.get("mxCprc")),
        "pay_type": clean_str(raw.get("payTpNm")),
        "etc_otc": clean_str(raw.get("spcGnlTpNm")),
        "subst_possible_type": clean_str(raw.get("sbstPsblTpNm")),
        "low_price_ess_type": clean_str(raw.get("lprcEssTpNm")),
        "low_price_ess_add_price": _non_negative_int(raw.get("lprcEssAddcCuprc")),
        "opt_compound_type": clean_str(raw.get("optCpmdImplTpNm")),
        "prev_edi_code": clean_str(raw.get("chgBfMdsCd")),
        "next_edi_code": clean_str(raw.get("chgAfMdsCd")),
        "sell_expect_date": parse_date(raw.get("sellEptDd")),
    }


def transform_hira_ingr(raw: dict[str, Any]) -> dict[str, Any] | None:
    ingr_code = clean_str(raw.get("gnlNmCd"))
    if not ingr_code:
        return None
    return {
        "ingr_code": ingr_code,
        "ingr_name": clean_str(raw.get("gnlNm")) or "",
        "quantity_text": clean_str(raw.get("iqtyTxt")) or "",
        "unit_name": clean_str(raw.get("unit")) or "",
        "meft_div_no": clean_str(raw.get("meftDivNo")),
        "div_name": clean_str(raw.get("divNm")),
        "route": clean_str(raw.get("injcPthCdNm")),
        "form_name": clean_str(raw.get("fomnTpCdNm")),
    }


def sync_hira_dgamt(
    *,
    apply_date: str | None = None,
    run_mode: str | None = None,
    run_date: str | None = None,
) -> UpsertStats:
    """심평원 약가기준정보 수집 (전량: itmNm=%, 월간 증분: adtStaDd=YYYYMMDD)."""
    is_incremental = bool(apply_date)
    effective_mode = run_mode or ("monthly" if is_incremental else "full")
    extra = {"adtStaDd": apply_date} if apply_date else {"itmNm": "%"}
    return run_datagokr_full(
        source_name="hira_dgamt",
        url=URL_HIRA_DGAMT,
        pk_columns=["edi_code", "apply_start_date"],
        transform=transform_hira_dgamt,
        run_mode=effective_mode,
        bronze_mode="delta" if is_incremental else "full",
        run_date=run_date,
        watermark_from=apply_date,
        watermark_to=apply_date or run_date,
        extra_params=extra,
        num_of_rows=500,
        response_format="xml",
        type_param=None,
        timeout=60.0,
        delay=0.25,
        flush_size=2000,
        enable_soft_delete=False,  # SCD Type 2 이력 보존 테이블
        check_wap=not is_incremental,
        log_every_pages=20,
    )


def sync_hira_ingr(
    *, run_mode: str = "full", run_date: str | None = None
) -> UpsertStats:
    return run_datagokr_full(
        source_name="hira_ingr_master",
        url=URL_HIRA_INGR,
        pk_columns=["ingr_code", "ingr_name", "quantity_text", "unit_name"],
        transform=transform_hira_ingr,
        run_mode=run_mode,
        run_date=run_date,
        extra_params={"gnlNmCd": "%"},
        num_of_rows=500,
        response_format="xml",
        type_param=None,
        timeout=60.0,
        delay=0.2,
        flush_size=2000,
        log_every_pages=10,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="심평원 XML 2종(약가기준·성분약효) ETL"
    )
    parser.add_argument("--target", choices=["dgamt", "ingr", "all"], default="all")
    parser.add_argument("--date", default=None, help="약가 증분 적용시작일자 YYYYMMDD")
    parser.add_argument("--mode", choices=["full", "monthly"], default=None)
    parser.add_argument("--run-date", default=None, help="YYYYMMDD (기본: 오늘)")
    args = parser.parse_args()

    if args.target in {"dgamt", "all"}:
        sync_hira_dgamt(
            apply_date=args.date, run_mode=args.mode, run_date=args.run_date
        )
    if args.target in {"ingr", "all"}:
        sync_hira_ingr(run_mode=args.mode or "full", run_date=args.run_date)


if __name__ == "__main__":
    main()
