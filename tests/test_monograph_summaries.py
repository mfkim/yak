from __future__ import annotations

import datetime
import json
from dataclasses import replace

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from yak.api.core.cache import CacheClient
from yak.api.core.config import get_api_settings
from yak.api.core.database import create_api_engine
from yak.api.main import create_app
from yak.config import get_settings
from yak.db import get_engine, upsert_records
from yak.etl.summarize_monographs import (
    _extract_candidate_json_text,
    build_monograph_prompt_input,
    parse_and_normalize_summary,
    sync_monograph_summaries,
)


class _IsolatedRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self.store.get(key)

    def set(self, key: str, value: str, *, nx: bool = False) -> bool:
        if nx and key in self.store:
            return False
        self.store[key] = str(value)
        return True

    def setex(self, key: str, _ttl: int, value: str) -> bool:
        self.store[key] = str(value)
        return True

    def incr(self, key: str) -> int:
        cur = int(self.store.get(key, "0")) + 1
        self.store[key] = str(cur)
        return cur

    def ping(self) -> bool:
        return True

    def close(self) -> None:
        return None


@pytest.fixture(autouse=True)
def cleanup_summary_test_rows():
    with get_engine().connect() as conn:
        max_run_id = conn.execute(
            text("SELECT COALESCE(MAX(run_id), 0) FROM ops.etl_run_logs")
        ).scalar_one()
    yield
    get_settings.cache_clear()
    with get_engine().begin() as conn:
        conn.execute(
            text(
                "DELETE FROM core.ingr_monograph_summaries "
                "WHERE monograph_key LIKE '__TEST_SUM_%'"
            )
        )
        conn.execute(
            text(
                "DELETE FROM core.drug_monograph_links "
                "WHERE monograph_key LIKE '__TEST_SUM_%'"
            )
        )
        conn.execute(
            text(
                "DELETE FROM src.ext_ingr_monographs "
                "WHERE monograph_key LIKE '__TEST_SUM_%'"
            )
        )
        conn.execute(
            text(
                "DELETE FROM ops.etl_watermarks "
                "WHERE source_name = 'ingr_monograph_summaries' AND last_run_id > :mid"
            ),
            {"mid": max_run_id},
        )
        conn.execute(
            text("DELETE FROM ops.etl_run_logs WHERE run_id > :mid"),
            {"mid": max_run_id},
        )


def test_prompt_builder_and_thinking_part_filtering() -> None:
    prompt = build_monograph_prompt_input(
        {
            "canonical_name": "atorvastatin",
            "unii": "A0JWA85V8F",
            "fda_route": ["ORAL"],
            "pharm_class_epc": ["HMG-CoA Reductase Inhibitor [EPC]"],
            "indications_and_usage": "Reduction of risk of MI and stroke." * 200,
        }
    )
    assert "Ingredient (Canonical): atorvastatin" in prompt
    assert "[INDICATIONS AND USAGE]" in prompt
    assert len(prompt) < 3500

    sample_summary = {
        "ingr_name_kor": "아토르바스타틴",
        "drug_class_kor": "스타틴계 지질저하제",
        "one_line_summary": "간 내 콜레스테롤 합성을 억제하여 심혈관 위험을 낮춥니다.",
        "boxed_warning_kor": "원문 별도 기재 없음",
        "indications_kor": ["원발성 고콜레스테롤혈증 개선"],
        "dosage_highlights_kor": "1일 1회 10~80mg 경구 투여.",
        "mechanism_kor": "HMG-CoA 환원효소를 선택적으로 억제합니다.",
        "contraindications_warnings_kor": ["활동성 간질환 환자 금기"],
        "adverse_reactions_kor": "근육통, 관절통, 설사.",
        "interactions_populations_kor": "강력한 CYP3A4 억제제 병용 주의.",
    }
    gemini_payload = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"thought": True, "text": "internal reasoning tokens..."},
                        {"text": json.dumps(sample_summary, ensure_ascii=False)},
                    ]
                },
                "finishReason": "STOP",
            }
        ]
    }
    extracted = _extract_candidate_json_text(gemini_payload)
    norm = parse_and_normalize_summary(
        extracted,
        source_row_hash="a" * 64,
        fda_effective_date=datetime.date(2026, 12, 1),
        boxed_warning_present=False,
    )
    assert norm["ingr_name_kor"] == "아토르바스타틴"
    assert norm["boxed_warning_kor"] is None
    assert norm["source_row_hash"] == "a" * 64
    assert norm["fda_effective_date"] == "2026-12-01"


def test_sync_monograph_summaries_incremental_hash_and_api_serving(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-dummy-gemini-key")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")
    get_settings.cache_clear()

    upsert_records(
        "src",
        "ext_ingr_monographs",
        [
            {
                "monograph_key": "__TEST_SUM_01",
                "unii": "__TEST_SUM_01",
                "canonical_name": "teststatin",
                "fda_effective_date": datetime.date(2026, 12, 1),
                "is_single_ingredient_label": True,
                "section_score": 999,
                "indications_and_usage": "Used for hypercholesterolemia.",
                "dosage_and_administration": "10 mg once daily orally.",
            }
        ],
        ["monograph_key"],
    )
    # 마트(mv_drug_master)에 이미 존재하는 대표 품목(200410090)에 임시 브리지 연결 (종료 시 자동 삭제)
    upsert_records(
        "core",
        "drug_monograph_links",
        [
            {
                "item_seq": "200410090",
                "monograph_key": "__TEST_SUM_01",
                "raw_ingr_norm": "__test_statin",
                "display_order": 99,
            }
        ],
        ["item_seq", "monograph_key"],
    )

    post_calls = 0

    def _mock_get(self: httpx.Client, url: str, **_kw: object) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "name": "models/gemini-2.5-flash",
                "supportedGenerationMethods": ["generateContent"],
            },
            request=httpx.Request("GET", url),
        )

    def _mock_post(self: httpx.Client, url: str, **kw: object) -> httpx.Response:
        nonlocal post_calls
        post_calls += 1
        assert "key=" not in url, (
            "API 키는 URL 쿼리가 아닌 x-goog-api-key 헤더로만 전달되어야 합니다"
        )
        headers = kw.get("headers") or {}
        assert (
            isinstance(headers, dict)
            and headers.get("x-goog-api-key") == "test-dummy-gemini-key"
        )
        fake_out = {
            "ingr_name_kor": "테스트스타틴",
            "drug_class_kor": "지질저하제",
            "one_line_summary": f"고콜레스테롤혈증 치료 성분 (호출 {post_calls}회차).",
            "boxed_warning_kor": "",
            "indications_kor": ["원발성 고콜레스테롤혈증"],
            "dosage_highlights_kor": "1일 1회 10mg 경구 투여.",
            "mechanism_kor": "콜레스테롤 합성 효소 억제.",
            "contraindications_warnings_kor": ["활동성 간질환 금기"],
            "adverse_reactions_kor": "근육통 및 소화불량.",
            "interactions_populations_kor": "임부 투여 금기.",
        }
        return httpx.Response(
            200,
            json={
                "candidates": [{"content": {"parts": [{"text": json.dumps(fake_out)}]}}]
            },
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(httpx.Client, "get", _mock_get)
    monkeypatch.setattr(httpx.Client, "post", _mock_post)

    # 1) 최초 실행 -> __TEST_SUM_01 요약 1건 생성
    stats1 = sync_monograph_summaries(
        monograph_keys=["__TEST_SUM_01"],
        workers=1,
        rpm=0,
        bump_cache=False,
    )
    assert stats1.inserted == 1
    assert post_calls == 1

    # 2) 원문 무변경 재실행 -> source_row_hash 일치로 API 호출 0건 스킵 검증
    stats2 = sync_monograph_summaries(
        monograph_keys=["__TEST_SUM_01"],
        workers=1,
        rpm=0,
        bump_cache=False,
    )
    assert stats2.fetched == 0
    assert post_calls == 1

    # 3) yak_api 읽기 전용 계정으로 FastAPI /monographs 호출 시 summary_kor · summary_model_name 노출 검증
    api_settings = replace(get_api_settings(), app_env="development")
    api_engine = create_api_engine(api_settings)
    app = create_app(api_settings)
    app.state.db_engine = api_engine
    app.state.cache = CacheClient(_IsolatedRedis(), version_local_ttl=0.0)  # type: ignore[arg-type]
    try:
        with TestClient(app) as client:
            r = client.get(
                "/api/v1/drugs/200410090/monographs",
                params={"summary_only": "true"},
            )
            assert r.status_code == 200
            matched = [
                it
                for it in r.json()["data"]["items"]
                if it["monograph_key"] == "__TEST_SUM_01"
            ]
            assert len(matched) == 1
            assert matched[0]["summary_model_name"] == "gemini-2.5-flash"
            assert matched[0]["summary_kor"]["ingr_name_kor"] == "테스트스타틴"
    finally:
        api_engine.dispose()
