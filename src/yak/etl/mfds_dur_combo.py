from __future__ import annotations

import argparse
import datetime
import hashlib
import math
import os
import re
import time
from urllib.parse import unquote

import httpx
import pandas as pd
from dotenv import load_dotenv

from yak.bronze import BronzeWriter
from yak.db import parse_yyyymmdd, upsert_dataframe

load_dotenv()

DEFAULT_DUR_COMBO_URL = (
    "https://apis.data.go.kr/1471000/DURIrdntInfoService03/getUsjntTabooInfoList02"
)


def get_api_config() -> tuple[str, str]:
    api_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError(".env 파일에 DATA_GO_KR_API_KEY를 먼저 입력해 주세요.")
    api_url = os.environ.get("MFDS_DUR_COMBO_URL", DEFAULT_DUR_COMBO_URL).strip()
    return api_url, unquote(api_key)


def clean_text(val: object) -> str | None:
    if val is None:
        return None
    text = str(val).strip()
    return text if text else None


def parse_flexible_date(val: object) -> datetime.date | None:
    text = clean_text(val)
    if not text:
        return None
    digits = re.sub(r"\D", "", text)
    return parse_yyyymmdd(digits[:8]) if len(digits) >= 8 else None


def make_combo_key(
    ingr_code: str,
    mix_type: str | None,
    mix: str | None,
    mixture_ingr_code: str,
    mixture_mix_type: str | None,
    mixture_mix: str | None,
    prohbt_content: str | None,
    del_yn: str | None,
) -> str:
    raw = "|".join(
        [
            ingr_code,
            mix_type or "",
            mix or "",
            mixture_ingr_code,
            mixture_mix_type or "",
            mixture_mix or "",
            prohbt_content or "",
            del_yn or "",
        ]
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def fetch_page(
    client: httpx.Client,
    api_url: str,
    service_key: str,
    page_no: int,
    num_of_rows: int = 100,
    max_retries: int = 4,
) -> tuple[int, list[dict]]:
    params = {
        "serviceKey": service_key,
        "pageNo": page_no,
        "numOfRows": num_of_rows,
        "type": "json",
    }
    last_err: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = client.get(api_url, params=params, timeout=30.0)
            resp.raise_for_status()
            payload = resp.json()
            root = payload.get("response", payload)
            code = str(root.get("header", {}).get("resultCode") or "")
            if code != "00":
                msg = root.get("header", {}).get("resultMsg")
                raise RuntimeError(
                    f"DUR 성분 병용금기 API 오류 (code={code}, msg={msg})"
                )

            body = root.get("body", {})
            total_count = int(body.get("totalCount") or 0)
            raw_items = body.get("items", [])

            if isinstance(raw_items, dict):
                raw_items = raw_items.get("item", [])
                if isinstance(raw_items, dict):
                    raw_items = [raw_items]
            elif not isinstance(raw_items, list):
                raw_items = []

            # [{'item': {...}}, ...] 중첩 포맷 자동 언래핑
            items: list[dict] = []
            for entry in raw_items:
                if isinstance(entry, dict) and isinstance(entry.get("item"), dict):
                    items.append(entry["item"])
                elif isinstance(entry, dict):
                    items.append(entry)

            return total_count, items
        except (httpx.HTTPError, ValueError, RuntimeError) as err:
            last_err = err
            if attempt < max_retries:
                wait_sec = 1.5 * attempt
                print(
                    f"  [경고] page {page_no} 실패 ({err}) -> {wait_sec:.1f}초 후 재시도 "
                    f"({attempt}/{max_retries})"
                )
                time.sleep(wait_sec)
    raise RuntimeError(f"page {page_no} 최종 실패: {last_err}") from last_err


def transform_items(items: list[dict]) -> pd.DataFrame:
    rows = []
    for item in items:
        ingr_code = clean_text(item.get("INGR_CODE"))
        mixture_ingr_code = clean_text(item.get("MIXTURE_INGR_CODE"))
        if not ingr_code or not mixture_ingr_code:
            continue

        mix_type = clean_text(item.get("MIX_TYPE"))
        mix = clean_text(item.get("MIX"))
        mixture_mix_type = clean_text(item.get("MIXTURE_MIX_TYPE"))
        mixture_mix = clean_text(item.get("MIXTURE_MIX"))
        prohbt_content = clean_text(item.get("PROHBT_CONTENT"))
        del_yn = clean_text(item.get("DEL_YN"))

        rows.append(
            {
                "combo_key": make_combo_key(
                    ingr_code,
                    mix_type,
                    mix,
                    mixture_ingr_code,
                    mixture_mix_type,
                    mixture_mix,
                    prohbt_content,
                    del_yn,
                ),
                "type_name": clean_text(item.get("TYPE_NAME")),
                "ingr_code": ingr_code,
                "ingr_kor_name": clean_text(item.get("INGR_KOR_NAME")),
                "ingr_eng_name": clean_text(item.get("INGR_ENG_NAME")),
                "mix_type": mix_type,
                "mix": mix,
                "ori": clean_text(item.get("ORI")),
                "ingr_class": clean_text(item.get("CLASS")),
                "mixture_ingr_code": mixture_ingr_code,
                "mixture_ingr_kor_name": clean_text(item.get("MIXTURE_INGR_KOR_NAME")),
                "mixture_ingr_eng_name": clean_text(item.get("MIXTURE_INGR_ENG_NAME")),
                "mixture_mix_type": mixture_mix_type,
                "mixture_mix": mixture_mix,
                "mixture_ori": clean_text(item.get("MIXTURE_ORI")),
                "mixture_class": clean_text(item.get("MIXTURE_CLASS")),
                "prohbt_content": prohbt_content,
                "remark": clean_text(item.get("REMARK")),
                "del_yn": del_yn,
                "notification_date": parse_flexible_date(item.get("NOTIFICATION_DATE")),
            }
        )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).drop_duplicates(subset=["combo_key"], keep="last")


def load_mfds_dur_combo(
    start_page: int = 1,
    max_pages: int | None = None,
    page_size: int = 100,
    delay: float = 0.05,
    flush_every: int = 10,
) -> int:
    api_url, service_key = get_api_config()
    print(f"[DUR 성분 병용금기 적재] 시작={start_page}, 페이지 크기={page_size}")

    total_loaded = 0
    buffer: list[dict] = []

    with (
        httpx.Client() as client,
        BronzeWriter("mfds_dur_ingr_combo", append=start_page > 1) as bronze,
    ):
        total_count, first_items = fetch_page(
            client, api_url, service_key, start_page, page_size
        )
        total_pages = math.ceil(total_count / page_size) if total_count else 0
        if total_pages == 0:
            print("  조회된 데이터가 없습니다.")
            return 0

        end_page = (
            min(total_pages, start_page + max_pages - 1) if max_pages else total_pages
        )
        print(
            f"  전체: {total_count:,}건 ({start_page}~{end_page} / {total_pages} 페이지)"
        )

        for page in range(start_page, end_page + 1):
            if page == start_page:
                items = first_items
            else:
                _, items = fetch_page(client, api_url, service_key, page, page_size)

            if items:
                bronze.write_batch(items)
                buffer.extend(items)

            should_flush = ((page - start_page + 1) % flush_every == 0) or (
                page == end_page
            )
            if should_flush and buffer:
                df = transform_items(buffer)
                upsert_dataframe(
                    df,
                    table_name="mfds_dur_ingr_combo",
                    pk_columns=["combo_key"],
                )
                total_loaded += len(df)
                buffer.clear()
                print(
                    f"  진행률: [{page}/{end_page}] 페이지 완료 (누적 {total_loaded:,}건)"
                )

            if delay > 0 and page < end_page:
                time.sleep(delay)

    print(f"[DUR 성분 병용금기 적재 완료] 총 {total_loaded:,}건")
    return total_loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="식약처 DUR 성분 단위 병용금기 ETL")
    parser.add_argument("--start-page", type=int, default=1)
    parser.add_argument("--max-pages", type=int, default=None)
    args = parser.parse_args()
    load_mfds_dur_combo(start_page=args.start_page, max_pages=args.max_pages)


if __name__ == "__main__":
    main()
