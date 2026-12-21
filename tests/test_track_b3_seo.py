from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from urllib.parse import quote

from fastapi.testclient import TestClient
from sqlalchemy import text

from yak.api.main import app
from yak.api.services.seo_service import SeoMeta, build_head_tags
from yak.db import get_engine


def test_robots_txt_and_sharded_sitemaps() -> None:
    """robots.txt와 분할 sitemap.xml(static/companies/drugs-1)이 유효한 XML로 응답."""
    with TestClient(app) as client:
        r_robots = client.get(
            "/robots.txt",
            headers={"Host": "yak.example.com", "X-Forwarded-Proto": "https"},
        )
        assert r_robots.status_code == 200
        assert "Disallow: /api/" in r_robots.text
        assert "Disallow: /_seo/" in r_robots.text
        assert "Sitemap: https://yak.example.com/sitemap.xml" in r_robots.text

        r_idx = client.get(
            "/sitemap.xml",
            headers={"Host": "yak.example.com", "X-Forwarded-Proto": "https"},
        )
        assert r_idx.status_code == 200
        assert "application/xml" in r_idx.headers["content-type"]
        idx_root = ET.fromstring(r_idx.text)
        locs = [el.text for el in idx_root.iter() if el.tag.endswith("loc")]
        assert "https://yak.example.com/sitemap-static.xml" in locs
        assert "https://yak.example.com/sitemap-companies.xml" in locs
        assert "https://yak.example.com/sitemap-drugs-1.xml" in locs

        r_static = client.get(
            "/sitemap-static.xml",
            headers={"Host": "yak.example.com", "X-Forwarded-Proto": "https"},
        )
        assert r_static.status_code == 200
        static_root = ET.fromstring(r_static.text)
        static_locs = [el.text for el in static_root.iter() if el.tag.endswith("loc")]
        assert "https://yak.example.com" in static_locs
        assert "https://yak.example.com/updates" in static_locs

        r_comp = client.get(
            "/sitemap-companies.xml",
            headers={"Host": "yak.example.com", "X-Forwarded-Proto": "https"},
        )
        assert r_comp.status_code == 200
        comp_root = ET.fromstring(r_comp.text)
        comp_locs = [el.text for el in comp_root.iter() if el.tag.endswith("loc")]
        assert len(comp_locs) > 100

        r_drugs = client.get(
            "/sitemap-drugs-1.xml",
            headers={"Host": "yak.example.com", "X-Forwarded-Proto": "https"},
        )
        assert r_drugs.status_code == 200
        drugs_root = ET.fromstring(r_drugs.text)
        drug_locs = [el.text for el in drugs_root.iter() if el.tag.endswith("loc")]
        assert len(drug_locs) == 5000
        assert drug_locs[0] is not None
        assert drug_locs[0].startswith("https://yak.example.com/drugs/")

        r_missing = client.get("/sitemap-drugs-999.xml")
        assert r_missing.status_code == 404


def test_seo_render_drug_company_home_and_404() -> None:
    """/_seo/render가 품목·제약사·홈 메타/OG/JSON-LD와 미존재 품목 404를 정확히 반환."""
    engine = get_engine()
    with engine.connect() as conn:
        drug_row = (
            conn.execute(
                text(
                    """
                    SELECT item_seq, item_name, biz_reg_no, entp_name
                    FROM gold.v_drug_master
                    WHERE is_active_permit
                      AND item_image IS NOT NULL
                      AND biz_reg_no IS NOT NULL
                    LIMIT 1
                    """
                )
            )
            .mappings()
            .one()
        )

    item_seq = str(drug_row["item_seq"])
    item_name = str(drug_row["item_name"])
    entp_name = str(drug_row["entp_name"]).strip()
    biz_digits = "".join(ch for ch in str(drug_row["biz_reg_no"]) if ch.isdigit())

    with TestClient(app) as client:
        # 1) 실제 의약품 상세
        r_drug = client.get(
            "/_seo/render",
            headers={
                "Host": "yak.example.com",
                "X-Forwarded-Proto": "https",
                "X-Original-URI": f"/drugs/{item_seq}?tab=dur",
            },
        )
        assert r_drug.status_code == 200
        assert item_name in r_drug.text
        assert f'href="https://yak.example.com/drugs/{item_seq}"' in r_drug.text
        assert 'property="og:image" content="https://yak.example.com/mfds-img/' in r_drug.text
        assert "nedrug.mfds.go.kr" not in r_drug.text.split("YAK_SEO_HEAD:END")[0]

        m_ld = re.search(
            r'<script type="application/ld\+json">(.*?)</script>',
            r_drug.text,
            re.DOTALL,
        )
        assert m_ld is not None
        ld = json.loads(m_ld.group(1))
        assert ld["@type"] == "Drug"
        assert ld["name"] == item_name
        assert ld["code"]["codeValue"] == item_seq

        # 2) 존재하지 않는 품목은 404 + noindex
        r_404 = client.get("/_seo/render?path=/drugs/999999999")
        assert r_404.status_code == 404
        assert 'content="noindex,nofollow"' in r_404.text
        assert '<div id="root"></div>' in r_404.text

        # 3) 제약사 (사업자등록번호 & UTF-8 퍼센트 인코딩 업체명 둘 다 검증)
        r_comp_biz = client.get(
            "/_seo/render",
            headers={
                "Host": "yak.example.com",
                "X-Forwarded-Proto": "https",
                "X-Original-URI": f"/companies/{biz_digits}",
            },
        )
        assert r_comp_biz.status_code == 200
        assert '"@type":"Organization"' in r_comp_biz.text

        r_comp_kor = client.get(
            "/_seo/render",
            headers={
                "Host": "yak.example.com",
                "X-Forwarded-Proto": "https",
                "X-Original-URI": f"/companies/{quote(entp_name, safe='')}",
            },
        )
        assert r_comp_kor.status_code == 200
        assert entp_name in r_comp_kor.text

        # 4) 홈 (WebSite + SearchAction)
        r_home = client.get(
            "/_seo/render",
            headers={
                "Host": "yak.example.com",
                "X-Forwarded-Proto": "https",
                "X-Original-URI": "/",
            },
        )
        assert r_home.status_code == 200
        assert '"@type":"WebSite"' in r_home.text
        assert "SearchAction" in r_home.text


def test_seo_head_tags_escape_html_and_json_ld_safely() -> None:
    """악의적 태그나 </script> 문자열이 헤드 메타·JSON-LD에 그대로 주입되지 않아야 함."""
    meta = SeoMeta(
        title='Test "</script><script>alert(1)</script>',
        description='Desc "quoted" & <tag>',
        canonical_url="https://yak.example.com/drugs/123",
        json_ld={"@type": "Drug", "name": "</script><script>alert(1)</script>"},
    )
    rendered = build_head_tags(meta)
    assert "<script>alert(1)" not in rendered
    assert "</script><script>" not in rendered
    assert "\\u003c/script\\u003e" in rendered
