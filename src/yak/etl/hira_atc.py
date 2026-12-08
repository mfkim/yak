from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from yak.db import build_raw_payload, clean_str_series, upsert_dataframe
from yak.etl.odcloud import fetch_odcloud_rows

RAW_DIR = Path("data/raw")
ATC_NAMESPACE = "15118958/v1"
DEFAULT_ATC_API_URL = (
    "https://api.odcloud.kr/api/15118958/v1/uddi:2cb18994-fd32-419a-b389-8441beeecc01"
)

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
    if df_raw.empty:
        return pd.DataFrame(columns=[*COLUMN_MAP.values(), "raw_payload"])

    df_norm = df_raw.rename(columns={c: str(c).strip() for c in df_raw.columns})
    missing = [col for col in COLUMN_MAP if col not in df_norm.columns]
    if missing:
        raise KeyError(f"ATC 데이터에 필수 컬럼이 누락되었습니다: {missing}")

    raw_payloads = [build_raw_payload(r) for r in df_norm.to_dict("records")]

    df = df_norm[list(COLUMN_MAP.keys())].rename(columns=COLUMN_MAP)
    for col in df.columns:
        df[col] = clean_str_series(df[col])

    # odcloud JSON 정수 변환으로 잘린 보험코드 앞자리 0 복원 (예: 50500010 -> 050500010)
    df["edi_code"] = df["edi_code"].apply(
        lambda v: v.zfill(9) if isinstance(v, str) and v.isdigit() and len(v) < 9 else v
    )
    df["raw_payload"] = raw_payloads

    df = df.dropna(subset=["edi_code", "atc_code"])
    return df.drop_duplicates(subset=["edi_code", "atc_code"], keep="last")


def load_hira_atc_api(url_override: str | None = None) -> int:
    print("[HIRA ATC 매핑 API 적재]")
    rows = fetch_odcloud_rows(
        namespace=ATC_NAMESPACE,
        default_url=DEFAULT_ATC_API_URL,
        env_var="HIRA_ATC_API_URL",
        url_override=url_override,
    )
    if not rows:
        return 0

    df_raw = pd.DataFrame(rows)
    df = transform_atc(df_raw)
    print(f"  원본 {len(df_raw):,}행 -> 정제 후 {len(df):,}행")

    loaded = upsert_dataframe(
        df,
        table_name="hira_atc_master",
        pk_columns=["edi_code", "atc_code"],
        chunk_size=2000,
    )
    print(f"[HIRA ATC 매핑 API 적재 완료] 총 {loaded:,}건")
    return loaded


def load_hira_atc_csv(file_path: Path | None = None) -> int:
    target = file_path or find_atc_file()
    print(f"[HIRA ATC 매핑 CSV 적재] 파일: {target.name}")

    df_raw = read_atc_file(target)
    df = transform_atc(df_raw)
    print(f"  원본 {len(df_raw):,}행 -> 정제 후 {len(df):,}행")

    loaded = upsert_dataframe(
        df,
        table_name="hira_atc_master",
        pk_columns=["edi_code", "atc_code"],
        chunk_size=2000,
    )
    print(f"[HIRA ATC 매핑 CSV 적재 완료] 총 {loaded:,}건")
    return loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="심평원 ATC코드 매핑 목록 ETL")
    parser.add_argument(
        "--source",
        choices=("api", "csv"),
        default="api",
        help="데이터 소스 선택 (기본값: api)",
    )
    parser.add_argument("--url", default=None, help="odcloud API URL 직접 지정")
    parser.add_argument("--file", type=Path, default=None, help="CSV/XLSX 파일 경로")
    args = parser.parse_args()

    if args.source == "csv" or args.file is not None:
        load_hira_atc_csv(file_path=args.file)
    else:
        load_hira_atc_api(url_override=args.url)


if __name__ == "__main__":
    main()
