from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

import pandas as pd

from yak.db import clean_str_series, upsert_dataframe

RAW_DIR = Path("data/raw")


def find_latest_hira_excel() -> Path:
    files = sorted(RAW_DIR.glob("약제급여목록*.xlsx"))
    if not files:
        raise FileNotFoundError(f"{RAW_DIR}에 약제급여목록*.xlsx 파일이 없습니다.")
    return files[-1]


def extract_apply_date(sheet_name: str) -> datetime.date:
    match = re.search(r"(\d{4})년(\d{1,2})월(\d{1,2})일", sheet_name)
    if not match:
        raise ValueError(f"시트명에서 고시 시행일을 찾을 수 없습니다: {sheet_name}")
    year, month, day = map(int, match.groups())
    return datetime.date(year, month, day)


def load_hira_prices(excel_path: Path | None = None) -> int:
    path = excel_path or find_latest_hira_excel()
    print(f"[HIRA 약가] 파일 읽는 중: {path.name}")

    xls = pd.ExcelFile(path)
    sheet_name = xls.sheet_names[0]
    apply_date = extract_apply_date(sheet_name)
    print(f"  시트명: {sheet_name} (적용일: {apply_date})")

    raw = pd.read_excel(xls, sheet_name=sheet_name, dtype=str)
    raw.columns = raw.columns.str.strip()

    price_clean = (
        raw["상한금액표 금액"]
        .astype("string")
        .str.replace(",", "", regex=False)
        .str.strip()
    )
    max_price = pd.to_numeric(price_clean, errors="coerce").astype("Int64")

    df = pd.DataFrame(
        {
            "apply_date": apply_date,
            "edi_code": clean_str_series(raw["제품코드"]),
            "ingr_code": clean_str_series(raw["주성분코드"]),
            "same_form_ingr_code": clean_str_series(raw["주성분코드\n_동일제형"]),
            "ingr_count": pd.to_numeric(
                clean_str_series(raw["주성분\n개수"]), errors="coerce"
            ).astype("Int64"),
            "ingr_name": clean_str_series(raw["주성분명"]),
            "item_name": clean_str_series(raw["제품명"]),
            "entp_name": clean_str_series(raw["업체명"]),
            "route": clean_str_series(raw["투여"]),
            "class_no": clean_str_series(raw["분류"]),
            "mfds_class_no": clean_str_series(raw["식약분류"]),
            "spec": clean_str_series(raw["규격"]),
            "unit": clean_str_series(raw["단위"]),
            "pay_type": price_clean.apply(
                lambda x: "산정불가" if x == "산정불가" else "급여"
            ),
            "max_price": max_price,
            "etc_otc": clean_str_series(raw["전일"]),
            "note": clean_str_series(raw["비고"]),
        }
    ).drop_duplicates(subset=["apply_date", "edi_code"])

    unpriced_cnt = int(df["max_price"].isna().sum())
    print(f"  정제 완료: 총 {len(df):,}건 (산정불가 {unpriced_cnt}건)")

    return upsert_dataframe(
        df,
        table_name="hira_drug_prices",
        pk_columns=["apply_date", "edi_code"],
    )


if __name__ == "__main__":
    arg_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    load_hira_prices(arg_path)
