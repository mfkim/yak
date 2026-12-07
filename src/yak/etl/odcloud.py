from __future__ import annotations

import math
import os
import re
import time
from urllib.parse import unquote

import httpx
from dotenv import load_dotenv

load_dotenv()

ODCLOUD_API_BASE = "https://api.odcloud.kr/api"
ODCLOUD_OAS_URL = "https://infuser.odcloud.kr/oas/docs"


def get_service_key() -> str:
    api_key = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError(".env 파일에 DATA_GO_KR_API_KEY를 먼저 입력해 주세요.")
    return unquote(api_key)


def _extract_date_key(summary: str) -> str:
    dates = re.findall(r"20\d{6}", summary)
    return dates[-1] if dates else "00000000"


def resolve_latest_odcloud_url(
    client: httpx.Client,
    namespace: str,
    default_url: str,
) -> tuple[str, str]:
    """odcloud OAS 명세에서 기준일이 가장 최신인 uddi 경로를 자동 탐색한다."""
    try:
        resp = client.get(
            ODCLOUD_OAS_URL, params={"namespace": namespace}, timeout=15.0
        )
        resp.raise_for_status()
        paths = resp.json().get("paths", {})
        candidates: list[tuple[str, str, str]] = []
        for path, info in paths.items():
            summary = str(info.get("get", {}).get("summary", ""))
            candidates.append((_extract_date_key(summary), path, summary))
        if candidates:
            candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
            _, latest_path, latest_summary = candidates[0]
            return f"{ODCLOUD_API_BASE}{latest_path}", latest_summary
    except (httpx.HTTPError, ValueError) as err:
        print(f"  [안내] OAS 자동 탐색 실패 ({err}) -> 기본 URL 사용")
    return default_url, "default"


def fetch_odcloud_page(
    client: httpx.Client,
    api_url: str,
    service_key: str,
    page: int,
    per_page: int = 1000,
    max_retries: int = 4,
) -> tuple[int, list[dict]]:
    params = {
        "page": page,
        "perPage": per_page,
        "serviceKey": service_key,
    }
    last_err: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = client.get(api_url, params=params, timeout=30.0)
            resp.raise_for_status()
            payload = resp.json()
            total_count = int(payload.get("totalCount") or 0)
            data = payload.get("data") or []
            return total_count, data
        except (httpx.HTTPError, ValueError) as err:
            last_err = err
            if attempt < max_retries:
                wait_sec = 1.5 * attempt
                print(
                    f"  [경고] page {page} 실패 ({err}) -> {wait_sec:.1f}초 후 재시도 "
                    f"({attempt}/{max_retries})"
                )
                time.sleep(wait_sec)
    raise RuntimeError(f"page {page} 최종 실패: {last_err}") from last_err


def normalize_row_strings(row: dict) -> dict[str, str | None]:
    """숫자형 JSON 필드(예: 제품코드 645302132)가 float(.0)으로 깨지지 않게 문자열화."""
    cleaned: dict[str, str | None] = {}
    for key, val in row.items():
        if val is None:
            cleaned[str(key).strip()] = None
        else:
            text = str(val).strip()
            cleaned[str(key).strip()] = text if text else None
    return cleaned


def fetch_odcloud_rows(
    namespace: str,
    default_url: str,
    env_var: str | None = None,
    url_override: str | None = None,
    per_page: int = 1000,
    delay: float = 0.05,
) -> list[dict[str, str | None]]:
    service_key = get_service_key()
    explicit_url = url_override or (
        os.environ.get(env_var, "").strip() if env_var else ""
    )

    all_rows: list[dict[str, str | None]] = []
    with httpx.Client() as client:
        if explicit_url:
            api_url, summary = explicit_url, "explicit"
        else:
            api_url, summary = resolve_latest_odcloud_url(
                client, namespace, default_url
            )

        print(f"  엔드포인트: {api_url} ({summary})")
        total_count, first_data = fetch_odcloud_page(
            client, api_url, service_key, page=1, per_page=per_page
        )
        total_pages = math.ceil(total_count / per_page) if total_count else 0
        if total_pages == 0:
            print("  조회된 데이터가 없습니다.")
            return []

        print(f"  전체: {total_count:,}건 ({total_pages} 페이지, perPage={per_page})")
        all_rows.extend(normalize_row_strings(r) for r in first_data)

        for page in range(2, total_pages + 1):
            _, data = fetch_odcloud_page(
                client, api_url, service_key, page=page, per_page=per_page
            )
            all_rows.extend(normalize_row_strings(r) for r in data)
            if page % 10 == 0 or page == total_pages:
                print(
                    f"  수집 진행: [{page}/{total_pages}] 페이지 ({len(all_rows):,}행)"
                )
            if delay > 0 and page < total_pages:
                time.sleep(delay)

    return all_rows
