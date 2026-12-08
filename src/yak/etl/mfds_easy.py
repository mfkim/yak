from __future__ import annotations

import argparse
import datetime
import math
import os
import re
import time
from html import unescape
from urllib.parse import unquote

import httpx
import pandas as pd
from dotenv import load_dotenv

from yak.bronze import BronzeWriter
from yak.db import parse_yyyymmdd, upsert_dataframe

load_dotenv()

DEFAULT_EASY_URL = (
    "https://apis.data.go.kr/1471000/DrbEasyDrugInfoService/getDrbEasyDrugList"
)


def get_api_config() -> tuple[str, str]:
    api_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError(".env 파일에 DATA_GO_KR_API_KEY를 먼저 입력해 주세요.")
    api_url = os.environ.get("MFDS_EASY_URL", DEFAULT_EASY_URL).strip()
    return api_url, unquote(api_key)


def clean_text(val: object) -> str | None:
    if val is None:
        return None
    text = str(val).strip()
    return text if text else None


def clean_html(val: object) -> str | None:
    text = clean_text(val)
    if not text:
        return None
    text = unescape(text)
    text = re.sub(r"<br\s*/?>|</p>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned or None


def parse_flexible_date(val: object) -> datetime.date | None:
    text = clean_text(val)
    if not text:
        return None
    digits = re.sub(r"\D", "", text)
    return parse_yyyymmdd(digits[:8]) if len(digits) >= 8 else None


def fetch_page(
    client: httpx.Client,
    api_url: str,
    service_key: str,
    page_no: int,
    num_of_rows: int = 100,
    max_retries: int = 4,
) -> dict:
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
            code = root.get("header", {}).get("resultCode")
            if code != "00":
                msg = root.get("header", {}).get("resultMsg")
                raise RuntimeError(f"e약은요 API 오류 (code={code}, msg={msg})")
            return root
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


def extract_items(payload: dict) -> tuple[int, list[dict]]:
    body = payload.get("body", {})
    total_count = int(body.get("totalCount") or 0)
    raw_items = body.get("items", [])
    if isinstance(raw_items, dict):
        items = raw_items.get("item", [])
        if isinstance(items, dict):
            items = [items]
    elif isinstance(raw_items, list):
        items = raw_items
    else:
        items = []
    return total_count, items


def transform_items(items: list[dict]) -> pd.DataFrame:
    rows = []
    for item in items:
        item_seq = clean_text(item.get("itemSeq"))
        if not item_seq:
            continue
        rows.append(
            {
                "item_seq": item_seq,
                "item_name": clean_text(item.get("itemName")) or "",
                "entp_name": clean_text(item.get("entpName")),
                "bizrno": clean_text(item.get("bizrno")),
                "efcy_qesitm": clean_html(item.get("efcyQesitm")),
                "use_method_qesitm": clean_html(item.get("useMethodQesitm")),
                "atpn_warn_qesitm": clean_html(item.get("atpnWarnQesitm")),
                "atpn_qesitm": clean_html(item.get("atpnQesitm")),
                "intrc_qesitm": clean_html(item.get("intrcQesitm")),
                "se_qesitm": clean_html(item.get("seQesitm")),
                "deposit_method_qesitm": clean_html(item.get("depositMethodQesitm")),
                "item_image": clean_text(item.get("itemImage")),
                "open_date": parse_flexible_date(item.get("openDe")),
                "update_date": parse_flexible_date(item.get("updateDe")),
            }
        )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).drop_duplicates(subset=["item_seq"], keep="last")


def load_mfds_easy(
    start_page: int = 1,
    max_pages: int | None = None,
    page_size: int = 100,
    delay: float = 0.05,
    flush_every: int = 10,
) -> int:
    api_url, service_key = get_api_config()
    print(f"[e약은요 적재] 시작={start_page}, 페이지 크기={page_size}")

    total_loaded = 0
    buffer: list[dict] = []

    with (
        httpx.Client() as client,
        BronzeWriter("mfds_drug_guides", append=start_page > 1) as bronze,
    ):
        first_payload = fetch_page(client, api_url, service_key, start_page, page_size)
        total_count, first_items = extract_items(first_payload)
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
                payload = fetch_page(client, api_url, service_key, page, page_size)
                _, items = extract_items(payload)

            if items:
                bronze.write_batch(items)
                buffer.extend(items)

            should_flush = ((page - start_page + 1) % flush_every == 0) or (
                page == end_page
            )
            if should_flush and buffer:
                df = transform_items(buffer)
                upsert_dataframe(
                    df, table_name="mfds_drug_guides", pk_columns=["item_seq"]
                )
                total_loaded += len(df)
                buffer.clear()
                print(
                    f"  진행률: [{page}/{end_page}] 페이지 완료 (누적 {total_loaded:,}건)"
                )

            if delay > 0 and page < end_page:
                time.sleep(delay)

    print(f"[e약은요 적재 완료] 총 {total_loaded:,}건")
    return total_loaded


def main() -> None:
    parser = argparse.ArgumentParser(description="식약처 e약은요(복약안내) ETL")
    parser.add_argument("--start-page", type=int, default=1)
    parser.add_argument("--max-pages", type=int, default=None)
    args = parser.parse_args()
    load_mfds_easy(start_page=args.start_page, max_pages=args.max_pages)


if __name__ == "__main__":
    main()
