from __future__ import annotations

import datetime
import os
from functools import lru_cache

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import Engine, MetaData, Table, create_engine, func
from sqlalchemy.dialects.postgresql import insert

load_dotenv()


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    database_url = os.environ["DATABASE_URL"]
    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )


def clean_str_series(series: pd.Series) -> pd.Series:
    """앞뒤 공백을 제거하고 빈 문자열·'nan'을 결측치(pd.NA)로 통일"""
    cleaned = series.astype("string").str.strip()
    return cleaned.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA})


def parse_yyyymmdd(val: str | None) -> datetime.date | None:
    """YYYYMMDD 문자열을 Python date로 변환 (99991231 지원, 잘못된 날짜는 None)"""
    if val is None or pd.isna(val):
        return None
    s = str(val).strip()
    if len(s) != 8 or not s.isdigit():
        return None
    try:
        return datetime.date(int(s[:4]), int(s[4:6]), int(s[6:8]))
    except ValueError:
        return None


def parse_date_series(series: pd.Series) -> pd.Series:
    """고유 날짜 문자열만 캐싱해 대용량(50만 행+) 컬럼을 빠르게 변환"""
    cleaned = clean_str_series(series)
    unique_vals = cleaned.dropna().unique()
    mapping = {v: parse_yyyymmdd(v) for v in unique_vals}
    return cleaned.map(mapping)


def build_raw_payload(
    record: dict[str, object],
    *,
    exclude_keys: frozenset[str] = frozenset(),
) -> dict[str, object] | None:
    """API 원본 dict에서 결측·빈문자열·대용량 제외 키를 제거해 JSONB-safe dict로 정제"""
    cleaned: dict[str, object] = {}
    for key, val in record.items():
        if key in exclude_keys or val is None:
            continue
        if isinstance(val, float) and pd.isna(val):
            continue
        if isinstance(val, str):
            text = val.strip()
            if not text or text.lower() in ("nan", "none"):
                continue
            cleaned[key] = text
        else:
            cleaned[key] = val
    return cleaned or None


def upsert_dataframe(
    df: pd.DataFrame,
    table_name: str,
    pk_columns: list[str],
    chunk_size: int = 2000,
) -> int:
    """DataFrame을 청크 단위로 나누어 PostgreSQL ON CONFLICT DO UPDATE 수행"""
    total = len(df)
    if total == 0:
        print(f"  [{table_name}] 적재할 데이터가 없습니다.")
        return 0

    engine = get_engine()
    metadata = MetaData()
    table = Table(table_name, metadata, autoload_with=engine)
    for col in table.columns:
        if hasattr(col.type, "none_as_null"):
            col.type.none_as_null = True

    insert_cols = [c for c in df.columns if c in table.columns]
    df_sub = df[insert_cols]

    with engine.begin() as conn:
        for start in range(0, total, chunk_size):
            end = min(start + chunk_size, total)
            chunk_df = df_sub.iloc[start:end].astype(object)
            chunk_df = chunk_df.where(pd.notna(chunk_df), None)
            chunk = chunk_df.to_dict(orient="records")

            stmt = insert(table).values(chunk)
            update_cols = {
                col: (
                    func.coalesce(stmt.excluded[col], table.c[col])
                    if col == "raw_payload"
                    else stmt.excluded[col]
                )
                for col in insert_cols
                if col not in pk_columns and col != "loaded_at"
            }
            if "loaded_at" in table.columns:
                update_cols["loaded_at"] = func.now()

            upsert_stmt = stmt.on_conflict_do_update(
                index_elements=pk_columns,
                set_=update_cols,
            )
            conn.execute(upsert_stmt)

            if end == total or (start // chunk_size + 1) % 25 == 0:
                print(f"  [{table_name}] {end:,} / {total:,} 행 적재 완료")

    return total
