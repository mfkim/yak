from __future__ import annotations

from dataclasses import replace

from fastapi.testclient import TestClient

from yak.api.core.config import get_api_settings
from yak.api.main import create_app
from yak.etl.mfds_ext import (
    normalize_patent_no,
    transform_bundle,
    transform_domestic_patent,
    transform_patent_info,
    transform_safety_letter,
)


def test_mfds_ext_transforms_and_patent_no_normalization() -> None:
    assert normalize_patent_no("10-0074758-0000") == "100074758"
    assert normalize_patent_no("10-0074758") == "100074758"
    assert normalize_patent_no("-") is None

    sl = transform_safety_letter(
        {
            "SAFT_LETT_NO": "517",
            "TITLE": "안전성 서한 배포 알림",
            "PBANC_DIVS_NM": "안전성서한",
            "PBANC_YMD": "2026-11-10",
            "ATTACH_FILE_URL": "https://nedrug.mfds.go.kr/cmn/edms/down/1Q75ugua1EA",
        }
    )
    assert sl is not None and sl["letter_no"] == "517"

    bd = transform_bundle(
        {
            "trustIndutyCode": "198000058",
            "trustItemName": "디페인정",
            "trustManuf": "동광제약 평택공장",
            "cnsgnItemSeq": "201602311",
            "cnsgnItemName": "클로디펜정",
        }
    )
    assert bd is not None and len(bd["bundle_key"]) == 32

    assert (
        transform_patent_info(
            {"ITEM_SEQ": "202007464", "DOMESTIC_PATENT_NO": "-", "PMS_END_DATE": "-"}
        )
        is None
    )
    pt = transform_patent_info(
        {
            "ITEM_SEQ": "202007464",
            "DOMESTIC_PATENT_NO": "10-2758574",
            "PATENT_GB_CODE": "제법",
            "DOMESTIC_END_DATE": "2035-07-17",
        }
    )
    assert pt is not None and pt["patent_no_norm"] == "102758574"

    dp = transform_domestic_patent(
        {
            "PTNT_PRDLST_CRTR_CD": "199300319",
            "PTNT_NO": "10-0074758-0000",
            "PTNT_REG_DT": "1994-06-24",
        }
    )
    assert dp is not None and dp["patent_no_norm"] == "100074758"


def test_mfds_ext_live_api_endpoints() -> None:
    app = create_app(replace(get_api_settings(), app_env="development"))
    with TestClient(app) as client:
        r_sl = client.get("/api/v1/safety-letters", params={"size": 5})
        assert r_sl.status_code == 200
        assert r_sl.json()["pagination"]["total"] > 0

        for sub_ep in ("bundles", "patents", "revaluations", "safety-letters"):
            r_tab = client.get(f"/api/v1/drugs/200410090/{sub_ep}")
            assert r_tab.status_code == 200
            assert "data" in r_tab.json()


def test_track1_public_data_search_filters_and_compare() -> None:
    from yak.api.core.database import create_api_engine

    settings = replace(get_api_settings(), app_env="development")
    engine = create_api_engine(settings)
    app = create_app(settings)
    app.state.db_engine = engine
    try:
        with TestClient(app) as client:
            # 1) 신규 검색 필터 4종(안전상비약 · 위수탁 묶음 · 등재특허 · 안전성 서한) 검증
            r_otc = client.get(
                "/api/v1/drugs", params={"is_safety_otc": "true", "size": 10}
            )
            assert r_otc.status_code == 200
            otc_body = r_otc.json()
            assert otc_body["pagination"]["total"] >= 10
            assert all(item["is_safety_otc"] is True for item in otc_body["data"])

            r_bundle = client.get(
                "/api/v1/drugs", params={"has_bundle": "true", "size": 5}
            )
            assert r_bundle.status_code == 200
            assert r_bundle.json()["pagination"]["total"] > 100
            assert all(item["bundle_count"] > 0 for item in r_bundle.json()["data"])

            r_patent = client.get(
                "/api/v1/drugs", params={"has_patent": "true", "size": 5}
            )
            assert r_patent.status_code == 200
            assert r_patent.json()["pagination"]["total"] > 100
            assert all(item["patent_count"] > 0 for item in r_patent.json()["data"])

            r_sletter = client.get(
                "/api/v1/drugs", params={"has_safety_letter": "true", "size": 5}
            )
            assert r_sletter.status_code == 200
            assert r_sletter.json()["pagination"]["total"] > 100
            assert all(
                item["safety_letter_count"] > 0 for item in r_sletter.json()["data"]
            )

            # 2) 다중 비교 확장 필드(안전상비약 · 묶음 클러스터 · 특허 · 재평가 · 안전성 서한) 검증
            bundle_seq = r_bundle.json()["data"][0]["item_seq"]
            r_cmp = client.post(
                "/api/v1/drugs/compare",
                json={"item_seqs": ["202106092", "200410090", bundle_seq]},
            )
            assert r_cmp.status_code == 200
            cmp_items = {i["item_seq"]: i for i in r_cmp.json()["data"]["items"]}
            assert cmp_items["202106092"]["special_flags"]["is_safety_otc"] is True
            assert cmp_items[bundle_seq]["bundle_count"] > 0
            assert cmp_items[bundle_seq]["bundle_trust_seq"] is not None
            assert cmp_items[bundle_seq]["bundle_role"] in {"TRUST", "CONSIGN"}
            assert "patent_count" in cmp_items["200410090"]
            assert "safety_letter_count" in cmp_items["200410090"]["safety_brief"]
    finally:
        engine.dispose()
