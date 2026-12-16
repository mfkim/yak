from __future__ import annotations

from dataclasses import replace

from fastapi.testclient import TestClient

from yak.api.core.cache import CacheClient
from yak.api.core.config import get_api_settings
from yak.api.core.database import create_api_engine
from yak.api.main import create_app
from yak.etl.link_drug_diseases import build_disease_trie, match_diseases_in_text


class _MemRedis:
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


def test_nsaid_indications_recovery_dedup_and_noise_prevention() -> None:
    sample_dict = [
        {
            "disease_code": "G43",
            "disease_kor_name": "편두통",
            "synonyms_kor": None,
            "complete_flag": "N",
        },
        {
            "disease_code": "G439",
            "disease_kor_name": "상세불명의 편두통",
            "synonyms_kor": "편두통 NOS",
            "complete_flag": "Y",
        },
        {
            "disease_code": "M06",
            "disease_kor_name": "기타 류마티스관절염",
            "synonyms_kor": None,
            "complete_flag": "N",
        },
        {
            "disease_code": "M139",
            "disease_kor_name": "상세불명의 관절염",
            "synonyms_kor": None,
            "complete_flag": "Y",
        },
        {
            "disease_code": "M10",
            "disease_kor_name": "통풍",
            "synonyms_kor": None,
            "complete_flag": "N",
        },
        {
            "disease_code": "M109",
            "disease_kor_name": "상세불명의 통풍",
            "synonyms_kor": None,
            "complete_flag": "Y",
        },
        {
            "disease_code": "M19",
            "disease_kor_name": "기타 관절증",
            "synonyms_kor": None,
            "complete_flag": "N",
        },
        {
            "disease_code": "M45",
            "disease_kor_name": "강직척추염",
            "synonyms_kor": None,
            "complete_flag": "N",
        },
        {
            "disease_code": "M545",
            "disease_kor_name": "요통",
            "synonyms_kor": None,
            "complete_flag": "N",
        },
        {
            "disease_code": "M71",
            "disease_kor_name": "기타 윤활낭병증",
            "synonyms_kor": None,
            "complete_flag": "N",
        },
        {
            "disease_code": "M77",
            "disease_kor_name": "기타 골부착부병증",
            "synonyms_kor": "건염 NOS",
            "complete_flag": "N",
        },
        {
            "disease_code": "N946",
            "disease_kor_name": "상세불명의 월경통",
            "synonyms_kor": None,
            "complete_flag": "Y",
        },
        {
            "disease_code": "E10",
            "disease_kor_name": "1형 당뇨병",
            "synonyms_kor": None,
            "complete_flag": "N",
        },
        {
            "disease_code": "E11",
            "disease_kor_name": "2형 당뇨병",
            "synonyms_kor": None,
            "complete_flag": "N",
        },
    ]
    trie = build_disease_trie(sample_dict)

    anaprox_ee = (
        "1. 주효능·효과: 류마티양 관절염, 골관절염(퇴행성 관절질환), 강직성 척추염, 건염, 급성통풍, 월경곤란증\n"
        "2. 다음 질환에도 사용할 수 있다: 활액낭염, 골격근장애(외상, 요천통), 수술후 동통, 편두통, 발치후 동통"
    )
    matches = {
        m["disease_code"]: m for m in match_diseases_in_text("TEST01", anaprox_ee, trie)
    }

    # 주효능 복원 확인
    for expected in ("G43", "M06", "M10", "M19", "M45", "M545", "M71", "M77", "N946"):
        assert expected in matches, f"Missing expected indication code: {expected}"

    # 동일 키워드 중복 .9 코드 및 오매칭 제거 확인
    assert "G439" not in matches
    assert "M109" not in matches
    assert "M139" not in matches
    assert all("NOS" not in m["matched_term"] for m in matches.values())

    # 투여 제외 문맥('제1형 당뇨병 환자에게는 투여하지 않는다') 차단 확인
    dm_ee = "제2형 당뇨병 환자의 혈당조절 개선. 단, 제1형 당뇨병 환자에게는 투여하지 않는다."
    dm_codes = {
        m["disease_code"] for m in match_diseases_in_text("TEST02", dm_ee, trie)
    }
    assert "E11" in dm_codes
    assert "E10" not in dm_codes


def test_hierarchical_subcode_expansion_and_reverse_subcode_lookup() -> None:
    settings = replace(get_api_settings(), app_env="development")
    engine = create_api_engine(settings)
    app = create_app(settings)
    app.state.db_engine = engine
    app.state.cache = CacheClient(_MemRedis(), version_local_ttl=0.0)  # type: ignore[arg-type]
    try:
        with TestClient(app) as client:
            # 1) 리피토정(200410090) 연관 상병이 코드 계층순(ASC)으로 정렬되고 세부코드 포괄 건수를 반환하는지 확인
            r_rep = client.get("/api/v1/drugs/200410090/diseases", params={"size": 50})
            assert r_rep.status_code == 200
            rep_body = r_rep.json()
            codes = [d["disease_code"] for d in rep_body["data"]]
            assert codes == sorted(codes)
            assert rep_body["total_with_subcodes"] >= rep_body["pagination"]["total"]

            expandable = [d for d in rep_body["data"] if d["subcode_count"] > 0]
            if expandable:
                p_code = expandable[0]["disease_code"]
                r_sub = client.get(
                    "/api/v1/drugs/200410090/diseases",
                    params={"parent_code": p_code, "size": 50},
                )
                assert r_sub.status_code == 200
                sub_items = r_sub.json()["data"]
                assert len(sub_items) == expandable[0]["subcode_count"]
                assert all(
                    s["is_subcode"] is True
                    and s["parent_code"] == p_code
                    and s["disease_code"].startswith(p_code)
                    for s in sub_items
                )

            # 2) 세부 청구코드(E119: 합병증을 동반하지 않은 2형 당뇨병) 역조회 시 상위 E11 매핑 의약품까지 계층 반환
            r_search = client.get(
                "/api/v1/diseases/search", params={"q": "E11", "size": 15}
            )
            assert r_search.status_code == 200
            s_map = {i["disease_code"]: i for i in r_search.json()["data"]}
            assert "E11" in s_map and isinstance(s_map["E11"]["is_complete_code"], bool)

            r_e119 = client.get("/api/v1/diseases/E119/drugs", params={"size": 10})
            assert r_e119.status_code == 200
            assert r_e119.json()["pagination"]["total"] > 50
    finally:
        engine.dispose()
