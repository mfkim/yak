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
