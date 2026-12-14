"""WHO ATC 계층 분류 사전 수집 ETL (NIH NLM RxClass L1~4 + Wikidata CC0 L5)."""

from __future__ import annotations

import datetime
import re
import time
from typing import Any

from yak.bronze import BronzeWriter
from yak.db import UpsertStats, soft_delete_missing, upsert_records
from yak.http import create_http_client
from yak.ops import WapViolationError, etl_run

SOURCE_NAME = "ext_atc_classes"
RXCLASS_ATC_URL = (
    "https://rxnav.nlm.nih.gov/REST/rxclass/allClasses.json?classTypes=ATC1-4"
)
WIKIDATA_SPARQL_URL = "https://query.wikidata.org/sparql"
WIKIDATA_ATC_LVL5_SPARQL = """
SELECT ?code ?label WHERE {
  ?item wdt:P267 ?code ;
        rdfs:label ?label .
  FILTER(LANG(?label) = "en")
  FILTER(STRLEN(?code) = 7)
}
""".strip()

_LEN_TO_LEVEL: dict[int, int] = {1: 1, 3: 2, 4: 3, 5: 4}
_LEVEL_TO_PARENT_LEN: dict[int, int | None] = {1: None, 2: 1, 3: 3, 4: 4}
_ATC_LVL5_RE = re.compile(r"^[A-Z]\d{2}[A-Z]{2}\d{2}$")


def transform_rxclass_atc(raw: dict[str, Any]) -> dict[str, Any] | None:
    """RxClass ATC1-4 항목을 src.ext_atc_classes 레코드로 변환."""
    code = str(raw.get("classId") or "").strip().upper()
    name_en = str(raw.get("className") or "").strip()
    if not code or not name_en:
        return None

    level = _LEN_TO_LEVEL.get(len(code))
    if level is None:
        return None

    parent_len = _LEVEL_TO_PARENT_LEN[level]
    parent_code = code[:parent_len] if parent_len is not None else None

    return {
        "atc_code": code,
        "atc_level": level,
        "parent_code": parent_code,
        "atc_name_en": name_en,
        "atc_name_ko": None,
        "source_system": "NLM_RXCLASS",
    }


def transform_wikidata_atc(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Wikidata SPARQL P267 7자리 항목을 Level 5 레코드로 변환."""
    code_obj = raw.get("code")
    label_obj = raw.get("label")
    code = str(code_obj.get("value") if isinstance(code_obj, dict) else "").strip().upper()
    name_en = str(label_obj.get("value") if isinstance(label_obj, dict) else "").strip()
    if not _ATC_LVL5_RE.match(code) or not name_en:
        return None

    return {
        "atc_code": code,
        "atc_level": 5,
        "parent_code": code[:5],
        "atc_name_en": name_en,
        "atc_name_ko": None,
        "source_system": "WIKIDATA",
    }


def sync_ext_atc_classes(
    *,
    run_date: str | None = None,
    run_mode: str = "full",
    timeout: float = 45.0,
) -> UpsertStats:
    """NLM RxClass(L1~4) + Wikidata CC0(L5) 전량 수집 -> Bronze -> Hash-Diff UPSERT -> Soft Delete."""
    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    started = time.perf_counter()

    with (
        etl_run(
            SOURCE_NAME,
            schema_name="src",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        create_http_client(timeout=timeout) as client,
        BronzeWriter(SOURCE_NAME, mode="full", run_date=today) as bw,
    ):
        ctx.bronze_path = bw.relative_path

        # 1) NLM RxClass Level 1~4
        resp_rx = client.get(RXCLASS_ATC_URL)
        resp_rx.raise_for_status()
        rx_concepts: list[dict[str, Any]] = (
            resp_rx.json()
            .get("rxclassMinConceptList", {})
            .get("rxclassMinConcept", [])
            or []
        )
        if not rx_concepts:
            raise WapViolationError(
                f"[빈 응답 차단] {SOURCE_NAME}: RxClass ATC1-4 응답 건수가 0건입니다."
            )

        # 2) Wikidata CC0 Level 5 (P267)
        resp_wd = client.get(
            WIKIDATA_SPARQL_URL,
            params={"query": WIKIDATA_ATC_LVL5_SPARQL},
            headers={
                "Accept": "application/sparql-results+json",
                "User-Agent": "yak-etl/1.0 (https://github.com/mfkim/yak)",
            },
        )
        resp_wd.raise_for_status()
        wd_bindings: list[dict[str, Any]] = (
            resp_wd.json().get("results", {}).get("bindings", []) or []
        )
        if not wd_bindings:
            raise WapViolationError(
                f"[빈 응답 차단] {SOURCE_NAME}: Wikidata ATC L5 응답 건수가 0건입니다."
            )

        api_total = len(rx_concepts) + len(wd_bindings)
        ctx.api_total_count = api_total
        bw.api_total_count = api_total
        ctx.assert_wap_safe(api_total)

        deduped: dict[str, dict[str, Any]] = {}
        for raw in rx_concepts:
            bw.write({"_source": "NLM_RXCLASS", **raw})
            rec = transform_rxclass_atc(raw)
            if rec is not None:
                deduped.setdefault(rec["atc_code"], rec)

        for raw in wd_bindings:
            bw.write({"_source": "WIKIDATA", **raw})
            rec = transform_wikidata_atc(raw)
            if rec is not None:
                deduped.setdefault(rec["atc_code"], rec)

        records = list(deduped.values())
        if len(records) < max(1, int(api_total * 0.5)):
            raise WapViolationError(
                f"[변환 급감 차단] {SOURCE_NAME}: 원본 {api_total:,}건 대비 "
                f"변환 통과 {len(records):,}건 (50% 미만 — 응답 구조 변경 의심)"
            )

        ctx.stats.add(upsert_records("src", SOURCE_NAME, records, ["atc_code"]))
        active_keys = {(r["atc_code"],) for r in records}
        ctx.stats.deleted = soft_delete_missing(
            "src", SOURCE_NAME, ["atc_code"], active_keys
        )

        elapsed = time.perf_counter() - started
        print(
            f"[{SOURCE_NAME}] 완료 ({elapsed:.1f}s) | "
            f"rx={len(rx_concepts):,}, wd={len(wd_bindings):,}, "
            f"fetched={ctx.stats.fetched:,}, ins={ctx.stats.inserted:,}, "
            f"upd={ctx.stats.updated:,}, unchg={ctx.stats.unchanged:,}, "
            f"del={ctx.stats.deleted:,} | bronze={bw.relative_path}"
        )
        return ctx.stats
