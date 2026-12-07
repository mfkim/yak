from fastapi.testclient import TestClient

from yak.api.main import app

client = TestClient(app)

from sqlalchemy import text

from yak.db import get_engine


def test_health() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["drugs"] > 40_000


def test_drug_search_and_exclude_additive() -> None:
    resp = client.get("/api/v1/drugs/search", params={"q": "아세트아미노펜", "size": 5})
    assert resp.status_code == 200
    data = resp.json()
    assert data["meta"]["total"] > 0
    assert len(data["items"]) <= 5

    resp_excl = client.get(
        "/api/v1/drugs/search",
        params={"q": "아세트아미노펜", "exclude_additive": "유당", "size": 5},
    )
    assert resp_excl.status_code == 200
    assert resp_excl.json()["meta"]["total"] <= data["meta"]["total"]


def test_drug_suggest() -> None:
    resp = client.get("/api/v1/drugs/suggest", params={"q": "엘리퀴스", "limit": 5})
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) > 0
    assert any("엘리퀴스" in it["item_name"] for it in items)


def test_drug_detail_and_tabs() -> None:
    item_seq = "201305918"  # 엘리퀴스정5밀리그램(아픽사반)

    detail = client.get(f"/api/v1/drugs/{item_seq}")
    assert detail.status_code == 200
    assert detail.json()["master"]["item_seq"] == item_seq

    for path in (
        f"/api/v1/drugs/{item_seq}/sections",
        f"/api/v1/drugs/{item_seq}/organ-dosing",
        f"/api/v1/drugs/{item_seq}/monographs",
        f"/api/v1/drugs/{item_seq}/guide",
        f"/api/v1/drugs/{item_seq}/alternatives",
        f"/api/v1/drugs/{item_seq}/price-history",
        f"/api/v1/drugs/{item_seq}/interactions",
        f"/api/v1/drugs/{item_seq}/diseases",
    ):
        r = client.get(path)
        assert r.status_code == 200, f"Failed: {path} -> {r.text}"

    mono = client.get(f"/api/v1/drugs/{item_seq}/monographs").json()
    assert mono["count"] >= 1
    assert mono["items"][0]["canonical_name"].lower() == "apixaban"


def test_pill_options_and_identify() -> None:
    opts = client.get("/api/v1/pills/options")
    assert opts.status_code == 200
    assert len(opts.json()["shapes"]) > 0

    ident = client.get(
        "/api/v1/pills/identify", params={"shape": "원형", "color": "하양", "size": 5}
    )
    assert ident.status_code == 200
    assert ident.json()["meta"]["total"] > 0


def test_safety_check() -> None:
    resp = client.post(
        "/api/v1/safety/check",
        json={"item_seqs": ["201305918", "199302514", "INVALID_SEQ"]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"]["total_drugs"] == 2
    assert body["missing_item_seqs"] == ["INVALID_SEQ"]
    assert body["summary"]["risk_level"] == "CAUTION"


def test_disease_search_and_reverse_lookup() -> None:
    search = client.get("/api/v1/diseases/search", params={"q": "고혈압", "size": 5})
    assert search.status_code == 200
    items = search.json()["items"]
    assert len(items) > 0

    sick_cd = items[0]["sick_cd"]
    drugs_resp = client.get(f"/api/v1/diseases/{sick_cd}/drugs", params={"size": 5})
    assert drugs_resp.status_code == 200
    assert drugs_resp.json()["disease"]["sick_cd"] == sick_cd


def test_safety_check_high_risk_combo() -> None:
    with get_engine().connect() as conn:
        pair = conn.execute(
            text(
                """
                SELECT c.item_seq, d.item_seq
                FROM mv_drug_dur_combo c
                         JOIN mv_dur_ingr_drugs d ON d.dur_ingr_code = c.target_ingr_code
                WHERE c.item_seq < d.item_seq
                LIMIT 1
                """
            )
        ).first()
    assert pair is not None

    resp = client.post(
        "/api/v1/safety/check",
        json={"item_seqs": [pair[0], pair[1]]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"]["combo_count"] >= 1
    assert body["summary"]["risk_level"] == "HIGH"


def test_safety_check_duplicate_ingredient() -> None:
    with get_engine().connect() as conn:
        rows = conn.execute(
            text(
                """
                SELECT item_seq
                FROM mfds_drug_ingredients
                WHERE role = 'MAIN'
                  AND ingr_name ILIKE '%아세트아미노펜%'
                LIMIT 2
                """
            )
        ).all()
    seqs = [r[0] for r in rows]
    assert len(seqs) == 2

    resp = client.post("/api/v1/safety/check", json={"item_seqs": seqs})
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"]["dup_ingr_count"] >= 1
    assert body["summary"]["risk_level"] in ("MEDIUM", "HIGH")


def test_safety_check_all_missing() -> None:
    resp = client.post(
        "/api/v1/safety/check",
        json={"item_seqs": ["INVALID_1", "INVALID_2"]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"]["total_drugs"] == 0
    assert body["summary"]["risk_level"] == "LOW"
    assert body["missing_item_seqs"] == ["INVALID_1", "INVALID_2"]


def test_root_redirect() -> None:
    resp = client.get("/", follow_redirects=False)
    assert resp.status_code == 307
    assert resp.headers["location"] == "/docs"


def test_drug_search_typo_tolerance() -> None:
    # '아세트아미노펜'의 마지막 글자 오타('팬')로 검색 시 word_similarity로 정상 매칭
    resp = client.get("/api/v1/drugs/search", params={"q": "아세트아미노팬", "size": 5})
    assert resp.status_code == 200
    body = resp.json()
    assert body["meta"]["total"] > 0
    assert any("아세트아미노펜" in it["item_name"] for it in body["items"])
