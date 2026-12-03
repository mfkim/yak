from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from yak.db import clean_str_series, upsert_dataframe

RAW_DIR = Path("data/raw")

COLUMN_MAP = {
    "식약분류": "meft_div_no",
    "주성분코드": "ingr_code",
    "제품코드": "edi_code",
    "제품명": "item_name",
    "업체명": "entp_name",
    "ATC코드": "atc_code",
    "ATC코드 명칭": "atc_name",
}


def find_atc_file(raw_dir: Path = RAW_DIR) -> Path:
    candidates = sorted(
        (p for p in raw_dir.iterdir() if p.is_file() and "atc" in p.name.lower()),
        key=lambda p: p.name,
        reverse=True,
    )
    if not candidates:
        raise FileNotFoundError(f"{raw_dir} 폴더에서 ATC 매핑 파일을 찾을 수 없습니다.")
    return candidates[0]


def read_atc_file(file_path: Path) -> pd.DataFrame:
    if file_path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(file_path, sheet_name=0, dtype=str)

    for enc in ("utf-8-sig", "cp949", "euc-kr"):
        try:
            return pd.read_csv(file_path, encoding=enc, dtype=str)
        except UnicodeDecodeError:
            continue
    raise UnicodeError(f"지원하는 인코딩으로 파일을 읽을 수 없습니다: {file_path}")


def transform_atc(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.rename(columns={c: c.strip() for c in df_raw.columns})
    missing = [col for col in COLUMN_MAP if col not in df.columns]
    if missing:
        raise KeyError(f"ATC 파일에 필수 컬럼이 누락되었습니다: {missing}")

    df = df[list(COLUMN_MAP.keys())].rename(columns=COLUMN_MAP)
    for col in df.columns:
        df[col] = clean_str_series(df[col])

    df = df.dropna(subset=["edi_code", "atc_code"])
    return df.drop_duplicates(subset=["edi_code", "atc_code"], keep="last")


def load_hira_atc(file_path: Path | None = None) -> int:
    target = file_path or find_atc_file()
    print(f"[HIRA ATC 매핑 적재] 파일: {target.name}")

    df_raw = read_atc_file(target)
    df = transform_atc(df_raw)
    print(f"  원본 {len(df_raw):,}행 -> 정제 후 {len(df):,}행")

    loaded = upsert_dataframe(
        df,
        table_name="hira_atc_master",
        pk_columns=["edi_code", "atc_code"],
        chunk_size=2000,
    )
    print(f"[HIRA ATC 매핑 적재 완료] 총 {loaded:,}건")
    return loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="심평원 ATC코드 매핑 목록 ETL")
    parser.add_argument("--file", type=Path, default=None, help="ATC CSV/XLSX 파일 경로")
    args = parser.parse_args()
    load_hira_atc(file_path=args.file)


if __name__ == "__main__":
    main()
