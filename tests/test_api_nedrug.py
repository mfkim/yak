from __future__ import annotations

from fastapi.testclient import TestClient

from yak.api.main import app


def test_detail_exposes_nedrug_production_and_rmp() -> None:
    with TestClient(app) as client:
        r_geb = client.get("/api/v1/drugs/197900277")
        assert r_geb.status_code == 200
        d = r_geb.json()["data"]
        assert d["latest_prod_year"] == 2025
        assert d["latest_prod_amount"] == 17709180
        assert d["has_nedrug_html_table"] is True
        assert d["has_nedrug_enrichment"] is True
        assert d["tab_counts"]["prod_year_count"] >= 7
        assert d["tab_counts"]["nedrug_change_count"] >= 20
        assert d["eguide_video_url"] is not None

        r_rmp = client.get("/api/v1/drugs/202401586")
        assert r_rmp.status_code == 200
        d_rmp = r_rmp.json()["data"]
        assert d_rmp["special_flags"]["is_rmp_target"] is True
        assert d_rmp["special_flags"]["rmp_summary"]


def test_search_rmp_filter_and_prod_desc_sort() -> None:
    with TestClient(app) as client:
        r_rmp = client.get("/api/v1/drugs", params={"is_rmp_target": "true", "size": 5})
        assert r_rmp.status_code == 200
        items = r_rmp.json()["data"]
        assert len(items) >= 1
        assert all(item["is_rmp_target"] is True for item in items)

        r_prod = client.get("/api/v1/drugs", params={"sort": "prod_desc", "size": 10})
        assert r_prod.status_code == 200
        amounts = [
            item["latest_prod_amount"]
            for item in r_prod.json()["data"]
            if item["latest_prod_amount"] is not None
        ]
        assert len(amounts) >= 2
        assert amounts == sorted(amounts, reverse=True)


def test_nedrug_docs_production_and_change_history_endpoints() -> None:
    with TestClient(app) as client:
        r_docs = client.get("/api/v1/drugs/197900277/nedrug-docs")
        assert r_docs.status_code == 200
        docs = r_docs.json()["data"]
        assert docs is not None
        assert docs["has_html_table"] is True
        assert "<table" in (docs["nb_html"] or "").lower()
        assert "<script" not in (docs["nb_html"] or "").lower()

        r_prod = client.get("/api/v1/drugs/197900277/production")
        assert r_prod.status_code == 200
        prod = r_prod.json()["data"]
        assert prod["latest_prod_year"] == 2025
        assert prod["total"] >= 7
        years = [i["prod_year"] for i in prod["items"]]
        assert years == sorted(years, reverse=True)
        assert prod["items"][0]["yoy_change_pct"] is not None

        r_chg = client.get(
            "/api/v1/drugs/197900277/change-history",
            params={"doc_scope": "NB", "size": 5},
        )
        assert r_chg.status_code == 200
        chg = r_chg.json()
        assert chg["counts_by_scope"].get("NB", 0) >= 1
        assert len(chg["data"]) >= 1
        assert all(row["doc_scope"] == "NB" for row in chg["data"])

        # 미존재 품목 404 검증
        assert client.get("/api/v1/drugs/999999999/nedrug-docs").status_code == 404
        assert client.get("/api/v1/drugs/999999999/production").status_code == 404
        assert client.get("/api/v1/drugs/999999999/change-history").status_code == 404
