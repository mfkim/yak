from __future__ import annotations

import argparse
import datetime
import json
import random
import time
from concurrent.futures import FIRST_COMPLETED, Future, ThreadPoolExecutor, wait
from typing import Any

import httpx
from sqlalchemy import text

from yak.bronze import BronzeWriter
from yak.config import get_settings
from yak.db import UpsertStats, get_engine, upsert_records
from yak.etl.ext_monographs import RateLimiter
from yak.ops import etl_run
from yak.utils import clean_str

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
FALLBACK_GEMINI_MODELS: tuple[str, ...] = (
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-3-flash-preview",
    "gemini-2.0-flash",
)

SUMMARY_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "ingr_name_kor": {
            "type": "STRING",
            "description": "성분의 표준 한국어명 (예: 아토르바스타틴)",
        },
        "drug_class_kor": {
            "type": "STRING",
            "description": "약리학적 분류 한국어 요약 (예: HMG-CoA 환원효소 억제제 / 스타틴계 지질저하제)",
        },
        "one_line_summary": {
            "type": "STRING",
            "description": "핵심 임상 적응증과 약리기전을 1~2문장으로 요약한 한국어 개요",
        },
        "boxed_warning_kor": {
            "type": "STRING",
            "description": '입력에 BOXED WARNING이 있을 때만 핵심 경고를 한국어로 요약, 없으면 빈 문자열("")',
        },
        "indications_kor": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
            "description": "주요 FDA 승인 적응증 한국어 불릿 목록 (최대 4개)",
        },
        "dosage_highlights_kor": {
            "type": "STRING",
            "description": "성인 표준 투여 경로·용량·용법 핵심 요약 (1~2문장)",
        },
        "mechanism_kor": {
            "type": "STRING",
            "description": "작용기전 및 주요 약동학(흡수·대사·배설) 핵심 요약 (1~2문장)",
        },
        "contraindications_warnings_kor": {
            "type": "ARRAY",
            "items": {"type": "STRING"},
            "description": "투여 금기 및 중대한 경고·주의사항 한국어 불릿 목록 (최대 4개)",
        },
        "adverse_reactions_kor": {
            "type": "STRING",
            "description": "흔하거나 임상적으로 중요한 이상반응 요약 (1~2문장)",
        },
        "interactions_populations_kor": {
            "type": "STRING",
            "description": "주요 약물 상호작용 및 임부·소아·고령자·신/간장애 투여 주의 요약 (1~2문장)",
        },
    },
    "required": [
        "ingr_name_kor",
        "drug_class_kor",
        "one_line_summary",
        "boxed_warning_kor",
        "indications_kor",
        "dosage_highlights_kor",
        "mechanism_kor",
        "contraindications_warnings_kor",
        "adverse_reactions_kor",
        "interactions_populations_kor",
    ],
}

SYSTEM_INSTRUCTION = (
    "당신은 미국 FDA 의약품 허가 라벨(SPL)을 한국 의사·약사 및 환자가 빠르게 파악할 수 있도록 "
    "정확한 한국어 의학·약학 용어로 요약하는 임상약학 전문 에디터입니다.\n"
    "규칙:\n"
    "1. 반드시 제공된 영문 FDA 라벨 본문에 근거하여 사실만 간결하고 명확한 한국어로 작성하세요.\n"
    "2. 원문에 없는 용량·적응증을 추측하거나 과장하지 말고, 해당 섹션 정보가 원문에 없으면 '원문 별도 기재 없음'으로 표기하세요.\n"
    '3. 입력에 [BOXED WARNING] 섹션이 없는 경우 boxed_warning_kor는 반드시 빈 문자열("")로 반환하세요.\n'
    "4. 특정 상표명 홍보 문구는 배제하고 단일 주성분 기준으로 서술하세요."
)

_PROMPT_SECTION_BUDGETS: tuple[tuple[str, str, int], ...] = (
    ("boxed_warning", "BOXED WARNING", 2000),
    ("indications_and_usage", "INDICATIONS AND USAGE", 2200),
    ("dosage_and_administration", "DOSAGE AND ADMINISTRATION", 2200),
    ("contraindications", "CONTRAINDICATIONS", 1500),
    ("warnings_and_cautions", "WARNINGS AND PRECAUTIONS", 2000),
    ("adverse_reactions", "ADVERSE REACTIONS", 1500),
    ("drug_interactions", "DRUG INTERACTIONS", 1400),
    ("use_in_specific_populations", "USE IN SPECIFIC POPULATIONS", 1400),
    ("pregnancy", "PREGNANCY", 900),
    ("mechanism_of_action", "MECHANISM OF ACTION", 1500),
    ("clinical_pharmacology", "CLINICAL PHARMACOLOGY", 1200),
    ("pharmacokinetics", "PHARMACOKINETICS", 1200),
)


def _clip(val: Any, max_chars: int) -> str | None:
    s = clean_str(val)
    if not s:
        return None
    if len(s) <= max_chars:
        return s
    return s[: max_chars - 3].rstrip() + "..."


def _fmt_json_list(val: Any) -> str | None:
    if isinstance(val, list):
        items = [str(x).strip() for x in val if x is not None and str(x).strip()]
        return ", ".join(items[:8]) if items else None
    return clean_str(val)


def build_monograph_prompt_input(row: dict[str, Any]) -> str:
    """FDA 모노그래프 행에서 핵심 임상 섹션만 토큰 예산에 맞춰 정밀 추출."""
    lines: list[str] = [
        f"Ingredient (Canonical): {row.get('canonical_name') or row.get('monograph_key')}",
    ]
    if row.get("unii"):
        lines.append(f"UNII: {row['unii']}")
    if row.get("fda_generic_name"):
        lines.append(f"FDA Generic Name: {row['fda_generic_name']}")
    route_str = _fmt_json_list(row.get("fda_route"))
    if route_str:
        lines.append(f"Route: {route_str}")

    epc = _fmt_json_list(row.get("pharm_class_epc"))
    moa = _fmt_json_list(row.get("pharm_class_moa"))
    if epc or moa:
        lines.append(f"Pharmacologic Class: {' / '.join(x for x in (epc, moa) if x)}")

    for col_name, label, budget in _PROMPT_SECTION_BUDGETS:
        clipped = _clip(row.get(col_name), budget)
        if clipped:
            lines.append(f"\n[{label}]\n{clipped}")

    if len(lines) <= 4 and row.get("description"):
        desc = _clip(row.get("description"), 1500)
        if desc:
            lines.append(f"\n[DESCRIPTION]\n{desc}")

    return "\n".join(lines)


def _extract_candidate_json_text(payload: dict[str, Any]) -> str:
    candidates = payload.get("candidates") or []
    if not candidates:
        block_reason = (payload.get("promptFeedback") or {}).get("blockReason")
        raise ValueError(
            f"Gemini 응답에 candidates가 없습니다 (blockReason={block_reason})"
        )

    cand0 = candidates[0] or {}
    parts = ((cand0.get("content") or {}).get("parts")) or []
    non_thought = [
        str(p.get("text"))
        for p in parts
        if isinstance(p, dict) and not p.get("thought") and p.get("text")
    ]
    if not non_thought:
        non_thought = [
            str(p.get("text")) for p in parts if isinstance(p, dict) and p.get("text")
        ]
    raw_text = "\n".join(non_thought).strip()
    if not raw_text:
        finish_reason = cand0.get("finishReason")
        raise ValueError(
            f"Gemini 응답 텍스트가 비어 있습니다 (finishReason={finish_reason})"
        )

    if raw_text.startswith("```"):
        lines = raw_text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw_text = "\n".join(lines).strip()
    return raw_text


def parse_and_normalize_summary(
    raw_text: str,
    *,
    source_row_hash: str | None,
    fda_effective_date: datetime.date | str | None = None,
    boxed_warning_present: bool = False,
) -> dict[str, Any]:
    """Gemini JSON 문자열을 검증·정규화하고 원천 변경 추적용 메타데이터를 부착."""
    parsed = json.loads(raw_text)
    if not isinstance(parsed, dict):
        raise TypeError("Gemini 요약 응답이 JSON 객체가 아닙니다.")

    def _s(key: str) -> str:
        val = parsed.get(key)
        return str(val).strip() if val is not None else ""

    def _list(key: str) -> list[str]:
        val = parsed.get(key)
        if isinstance(val, list):
            return [str(x).strip() for x in val if x is not None and str(x).strip()][:5]
        if isinstance(val, str) and val.strip():
            return [val.strip()]
        return []

    one_line = _s("one_line_summary")
    if not one_line:
        raise ValueError("one_line_summary 필드가 비어 있습니다.")

    boxed_kor = _s("boxed_warning_kor")
    if not boxed_warning_present or boxed_kor in {
        "",
        "-",
        "없음",
        "해당 없음",
        "해당없음",
        "원문 별도 기재 없음",
    }:
        boxed_final: str | None = None
    else:
        boxed_final = boxed_kor

    eff_str = (
        fda_effective_date.isoformat()
        if isinstance(fda_effective_date, datetime.date)
        else (str(fda_effective_date).strip() if fda_effective_date else None)
    )

    return {
        "ingr_name_kor": _s("ingr_name_kor"),
        "drug_class_kor": _s("drug_class_kor"),
        "one_line_summary": one_line,
        "boxed_warning_kor": boxed_final,
        "indications_kor": _list("indications_kor"),
        "dosage_highlights_kor": _s("dosage_highlights_kor"),
        "mechanism_kor": _s("mechanism_kor"),
        "contraindications_warnings_kor": _list("contraindications_warnings_kor"),
        "adverse_reactions_kor": _s("adverse_reactions_kor"),
        "interactions_populations_kor": _s("interactions_populations_kor"),
        "source_row_hash": source_row_hash,
        "fda_effective_date": eff_str,
    }


def resolve_gemini_model(
    client: httpx.Client,
    *,
    api_key: str,
    requested_model: str,
    strict: bool = False,
) -> str:
    """요청된 Gemini 모델 가용성을 사전 점검하고 404 시 최신 활성 Flash 모델로 자동 폴백."""
    clean_model = requested_model.removeprefix("models/").strip()
    headers = {"x-goog-api-key": api_key}
    check_resp = client.get(f"{GEMINI_API_BASE}/models/{clean_model}", headers=headers)
    if check_resp.status_code == 200:
        return clean_model
    if check_resp.status_code in {401, 403}:
        raise RuntimeError(
            f"Gemini API 인증 실패 (HTTP {check_resp.status_code}): GEMINI_API_KEY를 확인해 주세요."
        )
    if strict or check_resp.status_code != 404:
        check_resp.raise_for_status()
        return clean_model

    list_resp = client.get(
        f"{GEMINI_API_BASE}/models", params={"pageSize": 100}, headers=headers
    )
    list_resp.raise_for_status()
    available: set[str] = set()
    for m in list_resp.json().get("models") or []:
        methods = m.get("supportedGenerationMethods") or []
        name = str(m.get("name") or "").removeprefix("models/")
        if name and "generateContent" in methods:
            available.add(name)

    for candidate in FALLBACK_GEMINI_MODELS:
        if candidate in available:
            print(
                f"  [안내] 요청 모델 '{clean_model}' 미지원(404) -> 활성 모델 '{candidate}' 자동 선택"
            )
            return candidate

    flash_candidates = sorted(
        n
        for n in available
        if "flash" in n.lower()
        and "tts" not in n.lower()
        and "image" not in n.lower()
        and "audio" not in n.lower()
    )
    if flash_candidates:
        chosen = flash_candidates[-1]
        print(f"  [안내] 요청 모델 '{clean_model}' 미지원 -> '{chosen}' 자동 선택")
        return chosen

    raise RuntimeError(
        f"요청한 Gemini 모델('{clean_model}')을 찾을 수 없으며 대체 가능한 Flash 모델이 없습니다."
    )


def call_gemini_summary(
    client: httpx.Client,
    *,
    api_key: str,
    model: str,
    row: dict[str, Any],
    limiter: RateLimiter | None = None,
    max_retries: int = 4,
) -> dict[str, Any]:
    """단일 FDA 모노그래프에 대해 Gemini generateContent REST 호출 및 구조화 요약 반환."""
    url = f"{GEMINI_API_BASE}/models/{model}:generateContent"
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    prompt_input = build_monograph_prompt_input(row)
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "다음 미국 FDA 단일 성분 의약품 라벨 원문을 분석하여 지정된 JSON 스키마에 맞춰 "
                            "한국어 임상 요약을 작성하세요.\n\n"
                            f"{prompt_input}"
                        )
                    }
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 4096,
            "responseMimeType": "application/json",
            "responseSchema": SUMMARY_RESPONSE_SCHEMA,
        },
    }

    last_err: Exception | None = None
    for attempt in range(max_retries + 1):
        if limiter is not None:
            limiter.wait()
        try:
            resp = client.post(url, headers=headers, json=body)
            if resp.status_code in {429, 500, 502, 503, 504}:
                if attempt < max_retries:
                    retry_after = resp.headers.get("Retry-After")
                    wait_sec = (
                        float(retry_after)
                        if (retry_after and retry_after.isdigit())
                        else min(2 ** (attempt + 1), 20) + random.uniform(0.2, 0.8)
                    )
                    time.sleep(wait_sec)
                    continue
                raise RuntimeError(f"Gemini 일시 오류 HTTP {resp.status_code}")
            resp.raise_for_status()
            raw_json_text = _extract_candidate_json_text(resp.json())
            summary_obj = parse_and_normalize_summary(
                raw_json_text,
                source_row_hash=row.get("row_hash"),
                fda_effective_date=row.get("fda_effective_date"),
                boxed_warning_present=bool(clean_str(row.get("boxed_warning"))),
            )
            return {
                "monograph_key": str(row["monograph_key"]),
                "summary_kor": summary_obj,
                "model_name": model[:64],
            }
        except (httpx.HTTPError, ValueError, TypeError, KeyError, RuntimeError) as exc:
            last_err = exc
            if attempt < max_retries:
                time.sleep(min(2**attempt, 10) + random.uniform(0.1, 0.5))
                continue
            break

    raise RuntimeError(
        f"모노그래프 요약 실패 ({row.get('monograph_key')}): {last_err}"
    ) from last_err


def sync_monograph_summaries(
    *,
    run_mode: str = "external",
    run_date: str | None = None,
    limit: int | None = None,
    workers: int = 4,
    rpm: float = 60.0,
    model: str | None = None,
    force: bool = False,
    strict_model: bool = False,
    bump_cache: bool = True,
    monograph_keys: list[str] | None = None,
) -> UpsertStats:
    """미요약 또는 FDA 원문(row_hash)이 변경된 모노그래프를 Gemini로 병렬 국문 요약 후 적재."""
    settings = get_settings()
    api_key = settings.gemini_api_key
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY 환경변수가 설정되어 있지 않습니다 (.env 파일에 GEMINI_API_KEY를 추가해 주세요)."
        )

    today = run_date or datetime.datetime.now().strftime("%Y%m%d")
    requested_model = (model or settings.gemini_model or DEFAULT_GEMINI_MODEL).strip()
    engine = get_engine()

    where_diff = (
        ""
        if force
        else "AND (s.monograph_key IS NULL OR COALESCE(s.summary_kor->>'source_row_hash', '') <> m.row_hash)"
    )
    where_keys = (
        "AND m.monograph_key = ANY(:mkeys)" if monograph_keys is not None else ""
    )
    query_sql = f"""
        WITH link_counts AS (
            SELECT monograph_key, COUNT(*)::INTEGER AS linked_drugs
            FROM core.drug_monograph_links
            GROUP BY monograph_key
        )
        SELECT m.monograph_key, m.unii, m.canonical_name, m.fda_generic_name,
               m.fda_route, m.pharm_class_epc, m.pharm_class_moa,
               m.fda_effective_date, m.boxed_warning, m.indications_and_usage,
               m.dosage_and_administration, m.contraindications,
               m.warnings_and_cautions, m.adverse_reactions,
               m.drug_interactions, m.use_in_specific_populations,
               m.pregnancy, m.mechanism_of_action, m.clinical_pharmacology,
               m.pharmacokinetics, m.description, m.row_hash,
               COALESCE(lc.linked_drugs, 0) AS linked_drugs
        FROM src.ext_ingr_monographs m
        LEFT JOIN core.ingr_monograph_summaries s
          ON s.monograph_key = m.monograph_key
        LEFT JOIN link_counts lc
          ON lc.monograph_key = m.monograph_key
        WHERE NOT m.is_deleted
          {where_diff}
          {where_keys}
        ORDER BY COALESCE(lc.linked_drugs, 0) DESC,
                 m.section_score DESC,
                 m.monograph_key ASC
    """
    params: dict[str, Any] = {}
    if monograph_keys is not None:
        params["mkeys"] = monograph_keys
    if limit is not None and limit > 0:
        query_sql += " LIMIT :lim"
        params["lim"] = limit

    with engine.connect() as conn:
        targets = [
            dict(r) for r in conn.execute(text(query_sql), params).mappings().all()
        ]

    started = time.perf_counter()
    limits = httpx.Limits(
        max_connections=max(workers + 4, 8),
        max_keepalive_connections=max(workers + 2, 6),
    )

    with (
        etl_run(
            "ingr_monograph_summaries",
            schema_name="core",
            run_mode=run_mode,
            watermark_to=today,
        ) as ctx,
        httpx.Client(
            timeout=httpx.Timeout(60.0),
            limits=limits,
            follow_redirects=True,
            headers={"User-Agent": "yak-etl/1.0"},
        ) as client,
        BronzeWriter("ingr_monograph_summaries", mode="full", run_date=today) as bw,
    ):
        ctx.api_total_count = len(targets)
        ctx.bronze_path = bw.relative_path
        bw.api_total_count = len(targets)

        if not targets:
            print(
                "[ingr_monograph_summaries] 신규/변경 대상 모노그래프가 없습니다 (0건)."
            )
            return ctx.stats

        active_model = resolve_gemini_model(
            client,
            api_key=api_key,
            requested_model=requested_model,
            strict=strict_model,
        )
        limiter = RateLimiter(rpm / 60.0 if rpm > 0 else 0.0)
        print(
            f"[ingr_monograph_summaries] 국문 요약 시작 "
            f"(대상={len(targets):,}건, model={active_model}, workers={workers}, rpm={rpm:g})"
        )

        buf: list[dict[str, Any]] = []
        done_cnt = 0
        fail_cnt = 0
        errors: list[str] = []

        with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
            pending: set[Future[dict[str, Any]]] = set()
            it = iter(targets)

            def _submit_next() -> bool:
                try:
                    row = next(it)
                except StopIteration:
                    return False
                pending.add(
                    pool.submit(
                        call_gemini_summary,
                        client,
                        api_key=api_key,
                        model=active_model,
                        row=row,
                        limiter=limiter,
                    )
                )
                return True

            for _ in range(max(1, workers) * 2):
                if not _submit_next():
                    break

            while pending:
                completed, pending = wait(pending, return_when=FIRST_COMPLETED)
                for fut in completed:
                    done_cnt += 1
                    try:
                        rec = fut.result()
                        bw.write(rec)
                        buf.append(rec)
                    except Exception as exc:  # noqa: BLE001
                        fail_cnt += 1
                        msg = str(exc)
                        errors.append(msg)
                        print(f"  [경고] 요약 실패 ({fail_cnt}건째): {msg}")
                    _submit_next()

                if len(buf) >= 10:
                    ctx.stats.add(
                        upsert_records(
                            "core",
                            "ingr_monograph_summaries",
                            buf,
                            ["monograph_key"],
                        )
                    )
                    buf.clear()
                    print(
                        f"  [ingr_monograph_summaries] {done_cnt:,}/{len(targets):,} 진행 "
                        f"(성공={ctx.stats.fetched:,}, 실패={fail_cnt:,}, "
                        f"elapsed={time.perf_counter() - started:.1f}s)"
                    )

        if buf:
            ctx.stats.add(
                upsert_records(
                    "core",
                    "ingr_monograph_summaries",
                    buf,
                    ["monograph_key"],
                )
            )
            buf.clear()

        if ctx.stats.fetched == 0 and fail_cnt > 0:
            raise RuntimeError(f"모노그래프 요약 전량 실패 ({fail_cnt}건): {errors[0]}")

        print(
            f"[ingr_monograph_summaries] 완료 ({time.perf_counter() - started:.1f}s) | "
            f"대상={len(targets):,}, 성공={ctx.stats.fetched:,} "
            f"(ins={ctx.stats.inserted:,}, upd={ctx.stats.updated:,}, unchg={ctx.stats.unchanged:,}), "
            f"실패={fail_cnt:,}"
        )

    if bump_cache and ctx.stats.inserted + ctx.stats.updated > 0:
        from yak.cli import _bump_api_cache_version

        _bump_api_cache_version()

    return ctx.stats


def main() -> None:
    parser = argparse.ArgumentParser(
        description="FDA 영문 모노그래프 -> Gemini 한국어 임상 요약 배치 생성기"
    )
    parser.add_argument("--limit", type=int, default=None, help="요약 생성 건수 상한")
    parser.add_argument("--workers", type=int, default=4, help="병렬 요청 워커 수")
    parser.add_argument(
        "--rpm", type=float, default=60.0, help="분당 최대 호출 수(RPM)"
    )
    parser.add_argument("--model", default=None, help="사용할 Gemini 모델 ID")
    parser.add_argument(
        "--force", action="store_true", help="기요약 항목도 강제 재생성"
    )
    parser.add_argument("--run-date", default=None, help="기준일 YYYYMMDD")
    args = parser.parse_args()

    sync_monograph_summaries(
        run_date=args.run_date,
        limit=args.limit,
        workers=args.workers,
        rpm=args.rpm,
        model=args.model,
        force=args.force,
    )


if __name__ == "__main__":
    main()
