from __future__ import annotations

from pathlib import Path

import pandas as pd

from yak.db import clean_str_series, parse_date_series, upsert_dataframe

RAW_DIR = Path("data/raw")


def read_header_columns(title_csv: Path) -> list[str]:
    for enc in ("cp949", "utf-8-sig", "euc-kr"):
        try:
            with title_csv.open("r", encoding=enc) as f:
                return [c.strip() for c in f.readline().strip().split(",")]
        except UnicodeDecodeError:
            continue
    raise ValueError(f"헤더 파일 인코딩을 판별할 수 없습니다: {title_csv}")


def load_kpis_standard_codes(
    data_csv: Path = RAW_DIR / "StdCdList.csv",
    title_csv: Path = RAW_DIR / "StdCdListTitle.csv",
) -> int:
    print(f"[KPIS 표준코드] 파일 읽는 중: {data_csv.name}")
    columns = read_header_columns(title_csv)

    raw = pd.read_csv(
        data_csv,
        skiprows=1,
        header=None,
        names=columns,
        dtype=str,
        encoding="utf-8-sig",
    )
    print(f"  원본 행 수: {len(raw):,}건")

    kd_barcode = clean_str_series(raw["표준코드"])

    df = pd.DataFrame(
        {
            "kd_barcode": kd_barcode,
            "apply_start_date": parse_date_series(raw["적용개시일자"]),
            "apply_end_date": parse_date_series(raw["적용종료일자"]),
            "edi_code": kd_barcode.str.slice(3, 12),
            "item_seq": clean_str_series(raw["품목기준코드"]),
            "std_name": clean_str_series(raw["표준코드명칭"]),
            "transfer_start_date": parse_date_series(raw["양도개시일자"]),
            "transfer_end_date": parse_date_series(raw["양도종료일자"]),
            "pack_total_qty": pd.to_numeric(
                clean_str_series(raw["포장내제품총수량"]), errors="coerce"
            ).astype("Int64"),
            "max_price": pd.to_numeric(
                clean_str_series(raw["상한가"]), errors="coerce"
            ).astype("Int64"),
            "pay_type_code": clean_str_series(raw["급여/비급여구분"]),
            "is_safety_otc": clean_str_series(raw["안전상비의약품여부"])
            .map({"Y": True, "N": False})
            .astype("boolean"),
            "etc_otc_code": clean_str_series(raw["일반/전문구분"]),
            "is_special_drug": clean_str_series(raw["퇴장방지/저가/방사선여부"])
            .map({"Y": True, "N": False})
            .astype("boolean"),
            "mfds_cancel_date": parse_date_series(raw["식약처취소일자"]),
            "serial_excl_code": clean_str_series(raw["일련번호제외여부코드"]),
            "serial_excl_reason_code": clean_str_series(raw["일련번호제외사유코드"]),
            "reader_type_code": clean_str_series(raw["의약품판독장비구분코드"]),
        }
    ).drop_duplicates(subset=["kd_barcode", "apply_start_date"])

    print(
        f"  정제 완료: 총 {len(df):,}건 (고유 표준코드 {df['kd_barcode'].nunique():,}개)"
    )

    return upsert_dataframe(
        df,
        table_name="kpis_standard_codes",
        pk_columns=["kd_barcode", "apply_start_date"],
        chunk_size=2000,
    )


if __name__ == "__main__":
    load_kpis_standard_codes()
