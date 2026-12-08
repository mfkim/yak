from __future__ import annotations

import argparse

import pandas as pd

from yak.db import build_raw_payload, clean_str_series, upsert_dataframe
from yak.etl.odcloud import fetch_odcloud_rows

DISEASE_NAMESPACE = "15067467/v1"
DEFAULT_DISEASE_API_URL = (
    "https://api.odcloud.kr/api/15067467/v1/uddi:8c640eb3-d877-4d6a-a4bd-d326f1688d69"
)

COLUMN_MAP = {
    "상병기호": "sick_cd",
    "한글명": "sick_kor_name",
    "영문명": "sick_eng_name",
    "완전코드구분": "complete_yn",
    "주상병사용구분": "main_sick_yn",
    "성별구분": "sex_type",
    "하한연령": "min_age",
    "상한연령": "max_age",
    "양한방구분": "med_type",
    "법정감염병구분": "infect_type",
}

META_COLUMNS = (
    "sick_eng_name",
    "complete_yn",
    "main_sick_yn",
    "sex_type",
    "min_age",
    "max_age",
    "med_type",
    "infect_type",
)

OUTPUT_COLUMNS = [
    "sick_cd",
    "sick_kor_name",
    "sick_eng_name",
    "synonyms_kor",
    "synonyms_eng",
    "alias_count",
    "complete_yn",
    "main_sick_yn",
    "sex_type",
    "min_age",
    "max_age",
    "med_type",
    "infect_type",
    "raw_payload",
]


def _is_valid(val: object) -> bool:
    return val is not None and not pd.isna(val) and str(val).strip() != ""


def transform_disease(df_raw: pd.DataFrame) -> pd.DataFrame:
    if df_raw.empty:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    df_norm = df_raw.rename(columns={c: str(c).strip() for c in df_raw.columns})
    missing = [col for col in COLUMN_MAP if col not in df_norm.columns]
    if missing:
        raise KeyError(f"상병마스터 데이터에 필수 컬럼이 누락되었습니다: {missing}")

    raw_payloads = [build_raw_payload(r) for r in df_norm.to_dict("records")]

    df = df_norm[list(COLUMN_MAP.keys())].rename(columns=COLUMN_MAP)
    for col in df.columns:
        df[col] = clean_str_series(df[col])

    df["_raw_payload"] = raw_payloads
    df = df.dropna(subset=["sick_cd", "sick_kor_name"])

    # 원본 API 순서 유지: 첫 행을 공식 대표명으로 두고 나머지 행은 동의어로 병합
    grouped: dict[str, dict[str, object]] = {}
    kor_aliases: dict[str, list[str]] = {}
    eng_aliases: dict[str, list[str]] = {}
    raw_groups: dict[str, list[dict[str, object]]] = {}

    for row in df.to_dict("records"):
        raw_rec = row.pop("_raw_payload")
        code = str(row["sick_cd"])
        kor = row["sick_kor_name"]
        eng = row["sick_eng_name"]

        if code not in grouped:
            grouped[code] = dict(row)
            kor_aliases[code] = []
            eng_aliases[code] = []
            raw_groups[code] = [raw_rec] if raw_rec else []
            continue

        if raw_rec:
            raw_groups[code].append(raw_rec)

        base = grouped[code]
        for meta_col in META_COLUMNS:
            if not _is_valid(base[meta_col]) and _is_valid(row[meta_col]):
                base[meta_col] = row[meta_col]

        if (
            _is_valid(kor)
            and kor != base["sick_kor_name"]
            and kor not in kor_aliases[code]
        ):
            kor_aliases[code].append(str(kor))
        if (
            _is_valid(eng)
            and eng != base["sick_eng_name"]
            and eng not in eng_aliases[code]
        ):
            eng_aliases[code].append(str(eng))

    records: list[dict[str, object]] = []
    for code, base in grouped.items():
        k_list = kor_aliases[code]
        e_list = eng_aliases[code]
        base["synonyms_kor"] = " | ".join(k_list) if k_list else None
        base["synonyms_eng"] = " | ".join(e_list) if e_list else None
        base["alias_count"] = len(k_list)

        r_list = raw_groups[code]
        if not r_list:
            base["raw_payload"] = None
        elif len(r_list) == 1:
            base["raw_payload"] = r_list[0]
        else:
            base["raw_payload"] = {**r_list[0], "_alias_rows": r_list[1:]}

        records.append(base)

    return pd.DataFrame(records, columns=OUTPUT_COLUMNS)


def load_hira_disease_api(url_override: str | None = None) -> int:
    print("[HIRA 상병마스터 API 적재]")
    rows = fetch_odcloud_rows(
        namespace=DISEASE_NAMESPACE,
        default_url=DEFAULT_DISEASE_API_URL,
        env_var="HIRA_DISEASE_API_URL",
        url_override=url_override,
    )
    if not rows:
        return 0

    df_raw = pd.DataFrame(rows)
    df = transform_disease(df_raw)
    total_aliases = int(df["alias_count"].sum())
    print(
        f"  원본 {len(df_raw):,}행 -> 고유 상병 {len(df):,}건 "
        f"(보존된 동의어 {total_aliases:,}건)"
    )

    loaded = upsert_dataframe(
        df,
        table_name="hira_disease_master",
        pk_columns=["sick_cd"],
        chunk_size=3000,
    )
    print(f"[HIRA 상병마스터 API 적재 완료] 총 {loaded:,}건")
    return loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="심평원 상병마스터(KCD) ETL")
    parser.add_argument("--url", default=None, help="odcloud API URL 직접 지정")
    args = parser.parse_args()
    load_hira_disease_api(url_override=args.url)


if __name__ == "__main__":
    main()
