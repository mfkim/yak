from pathlib import Path
import httpx
import pandas as pd

from yak.etl.kpis_std import RAW_DIR, read_header_columns
from yak.etl.odcloud import (
    fetch_odcloud_page,
    fetch_odcloud_rows,
    get_service_key,
    resolve_latest_odcloud_url,
)

NAMESPACE = "15067462/v1"
FALLBACK_URL = (
    "https://api.odcloud.kr/api/15067462/v1/uddi:8cae86af-2ac7-4dde-a515-a7511994f74b"
)


def main(full_diff: bool = False) -> None:
    key = get_service_key()

    # 1) API 최신 엔드포인트 & 1페이지 메타데이터 확인
    with httpx.Client() as client:
        api_url, summary = resolve_latest_odcloud_url(client, NAMESPACE, FALLBACK_URL)
        total_count, sample = fetch_odcloud_page(
            client, api_url, key, page=1, per_page=5
        )

    api_cols = list(sample[0].keys()) if sample else []
    print(f"[API] 최신 엔드포인트: {api_url}")
    print(f"[API] 기준일/요약: {summary}")
    print(
        f"[API] 전체 행 수: {total_count:,}건 | 컬럼({len(api_cols)}개): {api_cols}\n"
    )

    # 2) 로컬 KPIS CSV 메타데이터 확인
    csv_cols = read_header_columns(RAW_DIR / "StdCdListTitle.csv")
    csv_df = pd.read_csv(
        RAW_DIR / "StdCdList.csv",
        skiprows=1,
        header=None,
        names=csv_cols,
        dtype=str,
        encoding="utf-8-sig",
    )
    print(
        f"[CSV] 전체 행 수: {len(csv_df):,}건 | 고유 표준코드: {csv_df['표준코드'].nunique():,}개"
    )
    print(f"[CSV] 컬럼({len(csv_cols)}개): {csv_cols}\n")

    # 3) 컬럼 차집합
    print("[컬럼 비교]")
    print("  공통:", sorted(set(csv_cols) & set(api_cols)))
    print("  CSV 전용:", sorted(set(csv_cols) - set(api_cols)))
    print("  API 전용:", sorted(set(api_cols) - set(csv_cols)))

    # 4) 전량 비교 (약 300페이지 소요 — 필요 시 full_diff=True로 실행)
    if full_diff:
        rows = fetch_odcloud_rows(
            namespace=NAMESPACE, default_url=FALLBACK_URL, per_page=1000
        )
        api_df = pd.DataFrame(rows)

        csv_barcodes = set(csv_df["표준코드"].dropna().str.strip())
        api_barcodes = set(api_df["표준코드"].dropna().str.strip())

        csv_items = set(csv_df["품목기준코드"].dropna().str.strip())
        api_items = set(api_df["품목기준코드"].dropna().str.strip())

        print("\n[전량 커버리지 비교]")
        print(
            f"  표준코드(kd_barcode): 공통 {len(csv_barcodes & api_barcodes):,} | CSV만 {len(csv_barcodes - api_barcodes):,} | API만 {len(api_barcodes - csv_barcodes):,}"
        )
        print(
            f"  품목코드(item_seq)  : 공통 {len(csv_items & api_items):,} | CSV만 {len(csv_items - api_items):,} | API만 {len(api_items - csv_items):,}"
        )


if __name__ == "__main__":
    # 1단계: 1페이지 스키마·기준일만 즉시 확인 (약 1초)
    # 2단계: 키 커버리지까지 보려면 full_diff=True로 변경
    main(full_diff=False)
