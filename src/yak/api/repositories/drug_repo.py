from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection

_MASTER_CARD_COLS = (
    "m.item_seq, m.item_name, m.item_eng_name, m.entp_name, "
    "m.etc_otc_name, m.cancel_status, m.is_active_permit, m.permit_date, "
    "m.main_ingr_kor, m.main_ingr_eng, m.main_ingr_count, m.hira_ingr_summary, "
    "m.edi_code, m.pay_type, m.max_price, m.hira_spec, m.hira_unit, "
    "m.class_name, m.route, m.form_name, m.atc_code, m.atc_lvl4, m.item_image, "
    "m.has_pill_ident, m.has_easy_guide, m.is_bioeq, m.is_comp_drug, "
    "m.is_rare_drug, m.is_narcotic, m.has_dur_pregnancy, m.has_active_recall, "
    "m.has_renal_info, m.has_hepatic_info, m.has_monograph, "
    "m.dur_rule_count, m.dur_combo_count, "
    "m.bundle_count, m.patent_count, m.reval_count, m.safety_letter_count, "
    "m.supply_shortage_count, m.has_recent_supply_shortage, m.is_supply_report_target, "
    "m.admin_disposition_count, m.has_active_admin_disposition, "
    "EXISTS ("
    "SELECT 1 FROM gold.v_drug_code_packages cp "
    "WHERE cp.item_seq = m.item_seq AND cp.is_safety_otc"
    ") AS is_safety_otc, "
    "m.rank_score"
)

_DETAIL_COLS = (
    "d.item_seq, d.item_name, d.item_eng_name, d.entp_name, d.entp_eng_name, "
    "d.entp_no, d.biz_reg_no, d.permit_no, d.consign_manufacturer, "
    "d.etc_otc_name, d.permit_kind_name, d.product_category, d.industry_type, "
    "d.cancel_status, d.is_active_permit, d.permit_date, d.cancel_date, d.change_date, "
    "d.is_rare_drug, d.appearance, d.total_content, d.package_unit, "
    "d.storage_method, d.validity_period, d.change_history, "
    "d.reexam_target, d.reexam_period, d.data_protect_start_date, d.data_protect_end_date, "
    "d.ee_doc_url, d.ud_doc_url, d.nb_doc_url, d.insert_file_url, "
    "d.main_ingr_kor, d.main_ingr_eng, d.main_ingr_count, "
    "d.edi_code, d.pay_type, d.max_price, d.price_apply_date, "
    "d.hira_spec, d.hira_unit, d.subst_possible_type, d.sell_expect_date, "
    "d.low_price_ess_type, d.low_price_ess_add_price, d.opt_compound_type, "
    "d.edi_count, d.barcode_count, d.ingr_code, d.ingr_base_code, "
    "d.kfdc_class_no, d.meft_div_no, d.class_name, d.route, d.form_name, "
    "d.hira_ingr_summary, d.atc_code, d.atc_lvl4, d.atc_name, "
    "d.item_image, d.big_image_url, d.has_pill_ident, d.has_easy_guide, "
    "d.is_bioeq, d.bioeq_notice_date, d.is_comp_drug, d.comp_drug_type, d.comp_notice_date, "
    "d.new_drug_class, d.narcotic_kind, d.is_narcotic, d.is_new_drug, d.is_imported, "
    "d.has_pn_doc, d.dur_rule_count, d.dur_type_codes, d.dur_type_names, "
    "d.recall_count, d.has_active_recall, d.latest_recall_date, "
    "d.has_renal_info, d.has_hepatic_info, d.parsed_main_ingr_count, "
    "d.additive_count, d.dur_combo_count, d.disease_link_count, "
    "d.monograph_count, d.has_monograph, "
    "d.bundle_count, d.patent_count, d.reval_count, d.safety_letter_count, "
    "d.supply_shortage_count, d.has_recent_supply_shortage, d.latest_supply_shortage_date, "
    "d.is_supply_report_target, d.supply_report_year, "
    "d.admin_disposition_count, d.has_active_admin_disposition, "
    "d.caution_additive_codes, d.rank_score"
)

_ETC_OTC_ALIASES = {
    "전문": "전문의약품",
    "일반": "일반의약품",
}

# 일상 환자 검색어 -> 공식 상병명/효능군 확장 사전 (mode=smart 전용)
_SMART_SYNONYMS: dict[str, tuple[str, ...]] = {
    "고지혈증": ("고지혈", "고콜레스테롤혈증", "콜레스테롤", "이상지질혈증", "지질"),
    "고지혈": ("고지혈", "고콜레스테롤혈증", "콜레스테롤", "이상지질혈증", "지질"),
    "역류성식도염": ("역류성 식도염", "위-식도역류", "식도염"),
    "역류성 식도염": ("역류성 식도염", "위-식도역류", "식도염"),
    "감기": ("감기", "비인두염", "상기도감염", "급성 기관지염"),
    "두통": ("두통", "편두통"),
    "무좀": ("무좀", "백선"),
    "불면증": ("불면증", "수면장애"),
    "소화불량": ("소화불량", "위염"),
}


def _escape_like(raw: str) -> str:
    return raw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _normalize_etc_otc(value: str | None) -> str | None:
    if not value:
        return None
    stripped = value.strip()
    if not stripped:
        return None
    return _ETC_OTC_ALIASES.get(stripped, stripped)


def _expand_smart_terms(q_clean: str) -> list[str]:
    terms: list[str] = [q_clean]
    compact = q_clean.replace(" ", "")
    for key in (q_clean, compact):
        for syn in _SMART_SYNONYMS.get(key, ()):
            if syn not in terms:
                terms.append(syn)
    return terms


def _find_smart_disease_item_seqs(
    conn: Connection, *, q_clean: str, terms: list[str]
) -> list[str]:
    """mode=smart 전용: hira_disease_master GIN/B-tree 인덱스를 타도록 조건 분리 선조회."""
    conds: list[str] = []
    params: dict[str, Any] = {}

    if q_clean.isascii():
        code_upper = q_clean.upper()
        if len(code_upper) >= 2 and code_upper[0].isalpha() and code_upper[1].isdigit():
            params["code_lo"] = code_upper
            params["code_hi"] = code_upper[:-1] + chr(ord(code_upper[-1]) + 1)
            conds.append("(gd.disease_code >= :code_lo AND gd.disease_code < :code_hi)")
        for idx, term in enumerate(terms):
            pname = f"sq_en_{idx}"
            params[pname] = f"%{_escape_like(term)}%"
            conds.append(f"gd.disease_eng_name ILIKE :{pname} ESCAPE '\\'")
    else:
        for idx, term in enumerate(terms):
            pname = f"sq_ko_{idx}"
            params[pname] = f"%{_escape_like(term)}%"
            conds.append(f"gd.disease_kor_name ILIKE :{pname} ESCAPE '\\'")

    if not conds:
        return []
    sql = (
        "SELECT DISTINCT gd.item_seq FROM gold.v_drug_diseases gd WHERE "
        + " OR ".join(conds)
    )
    return [str(r[0]) for r in conn.execute(text(sql), params).all()]


def _build_token_match_sql(
    tok: str, idx: int, params: dict[str, Any], *, include_class_atc: bool = False
) -> str:
    esc = _escape_like(tok)
    p_exact = f"qt_exact_{idx}"
    p_upper = f"qt_upper_{idx}"
    p_like = f"qt_like_{idx}"
    params[p_exact] = tok
    params[p_upper] = tok.upper()
    params[p_like] = f"%{esc}%"

    cond = (
        f"(m.item_seq = :{p_exact} "
        f"OR m.edi_code = :{p_exact} "
        f"OR m.ingr_code = :{p_upper} "
        f"OR m.atc_code = :{p_upper} "
        f"OR m.item_name ILIKE :{p_like} ESCAPE '\\' "
        f"OR m.item_eng_name ILIKE :{p_like} ESCAPE '\\' "
        f"OR m.main_ingr_kor ILIKE :{p_like} ESCAPE '\\' "
        f"OR m.main_ingr_eng ILIKE :{p_like} ESCAPE '\\' "
        f"OR m.hira_ingr_summary ILIKE :{p_like} ESCAPE '\\' "
        f"OR m.entp_name ILIKE :{p_like} ESCAPE '\\'"
    )
    if include_class_atc:
        cond += (
            f" OR m.class_name ILIKE :{p_like} ESCAPE '\\'"
            f" OR m.atc_name ILIKE :{p_like} ESCAPE '\\'"
        )
    if tok.isdigit() and len(tok) >= 6:
        cond += (
            " OR EXISTS ("
            "SELECT 1 FROM gold.v_drug_code_packages cp "
            "WHERE cp.item_seq = m.item_seq "
            f"  AND (cp.kd_barcode = :{p_exact} OR cp.edi_code = :{p_exact})"
            ")"
        )
    elif tok.isascii() and len(tok) >= 6 and tok[:4].isdigit() and tok.isalnum():
        p_ingr_pref = f"qt_ipref_{idx}"
        params[p_ingr_pref] = f"{_escape_like(tok.upper())}%"
        cond += f" OR m.ingr_code LIKE :{p_ingr_pref} ESCAPE '\\'"

    cond += ")"
    return cond


def search_drugs(
    conn: Connection,
    *,
    q: str | None,
    mode: str,
    etc_otc: str | None,
    is_active_permit: bool | None,
    pay_type: str | None,
    has_dur_pregnancy: bool | None,
    has_active_recall: bool | None,
    atc_lvl4: str | None,
    ingr_code: str | None = None,
    is_bioeq: bool | None,
    is_narcotic: bool | None,
    is_rare_drug: bool | None,
    has_monograph: bool | None,
    is_safety_otc: bool | None = None,
    has_bundle: bool | None = None,
    has_patent: bool | None = None,
    has_safety_letter: bool | None = None,
    has_supply_shortage: bool | None = None,
    is_supply_report_target: bool | None = None,
    sort: str,
    page: int,
    size: int,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """의약품 통합 검색(standard/smart) + 유통 중/중지 Facet 집계."""
    base_clauses: list[str] = []
    params: dict[str, Any] = {}

    q_clean = q.strip() if q else ""
    has_q = bool(q_clean)
    if has_q:
        escaped = _escape_like(q_clean)
        params["q_exact"] = q_clean
        params["q_upper"] = q_clean.upper()
        params["q_prefix"] = f"{escaped}%"
        params["q_like"] = f"%{escaped}%"

        phrase_inner = _build_token_match_sql(q_clean, 0, params)[1:-1]
        if mode == "smart":
            smart_terms = _expand_smart_terms(q_clean)
            for idx, term in enumerate(smart_terms):
                pname = f"smart_like_{idx}"
                params[pname] = f"%{_escape_like(term)}%"
                phrase_inner += (
                    f" OR m.class_name ILIKE :{pname} ESCAPE '\\' "
                    f" OR m.atc_name ILIKE :{pname} ESCAPE '\\'"
                )
            smart_seqs = _find_smart_disease_item_seqs(
                conn, q_clean=q_clean, terms=smart_terms
            )
            if smart_seqs:
                params["smart_seqs"] = smart_seqs
                phrase_inner += " OR m.item_seq = ANY(:smart_seqs)"

        phrase_cond = f"({phrase_inner})"
        tokens = [t for t in q_clean.split() if t][:6]
        if len(tokens) >= 2:
            token_conds: list[str] = []
            for t_idx, tok in enumerate(tokens, start=1):
                t_sql = _build_token_match_sql(
                    tok, t_idx, params, include_class_atc=(mode == "smart")
                )
                if mode == "smart":
                    t_terms = _expand_smart_terms(tok)
                    t_seqs = _find_smart_disease_item_seqs(
                        conn, q_clean=tok, terms=t_terms
                    )
                    if t_seqs:
                        p_tseqs = f"smart_tseqs_{t_idx}"
                        params[p_tseqs] = t_seqs
                        t_sql = f"({t_sql[1:-1]} OR m.item_seq = ANY(:{p_tseqs}))"
                token_conds.append(t_sql)
            multi_cond = "(" + " AND ".join(token_conds) + ")"
            base_clauses.append(f"({phrase_cond} OR {multi_cond})")
        else:
            base_clauses.append(phrase_cond)

    etc_norm = _normalize_etc_otc(etc_otc)
    if etc_norm:
        base_clauses.append("m.etc_otc_name = :etc_otc")
        params["etc_otc"] = etc_norm

    if pay_type and pay_type.strip():
        pt = pay_type.strip()
        if pt == "비급여":
            base_clauses.append("(m.pay_type IS NULL OR BTRIM(m.pay_type) = '')")
        else:
            base_clauses.append("m.pay_type = :pay_type")
            params["pay_type"] = pt

    if has_dur_pregnancy is not None:
        base_clauses.append("m.has_dur_pregnancy = :has_dur_pregnancy")
        params["has_dur_pregnancy"] = has_dur_pregnancy

    if has_active_recall is not None:
        base_clauses.append("m.has_active_recall = :has_active_recall")
        params["has_active_recall"] = has_active_recall

    if atc_lvl4 and atc_lvl4.strip():
        atc_clean = atc_lvl4.strip().upper()
        if len(atc_clean) == 5:
            base_clauses.append("(m.atc_lvl4 = :atc_exact OR m.atc_code = :atc_exact)")
            params["atc_exact"] = atc_clean
        elif len(atc_clean) == 7:
            base_clauses.append("m.atc_code = :atc_exact")
            params["atc_exact"] = atc_clean
        else:
            base_clauses.append("m.atc_code LIKE :atc_prefix ESCAPE '\\'")
            params["atc_prefix"] = f"{_escape_like(atc_clean)}%"

    if ingr_code and ingr_code.strip():
        ic = ingr_code.strip().upper()
        if ic.startswith("M") and ic[1:].isdigit():
            params["ingr_mcode_like"] = f"%[{_escape_like(ic)}]%"
            base_clauses.append(
                "UPPER(m.main_ingr_kor) LIKE :ingr_mcode_like ESCAPE '\\'"
            )
        elif len(ic) == 4:
            params["ingr_base_exact"] = ic
            base_clauses.append("m.ingr_base_code = :ingr_base_exact")
        elif len(ic) == 9:
            params["ingr_exact"] = ic
            base_clauses.append("m.ingr_code = :ingr_exact")
        else:
            params["ingr_prefix"] = f"{_escape_like(ic)}%"
            base_clauses.append("m.ingr_code LIKE :ingr_prefix ESCAPE '\\'")

    if is_bioeq is not None:
        base_clauses.append("m.is_bioeq = :is_bioeq")
        params["is_bioeq"] = is_bioeq

    if is_narcotic is not None:
        base_clauses.append("m.is_narcotic = :is_narcotic")
        params["is_narcotic"] = is_narcotic

    if is_rare_drug is not None:
        base_clauses.append("m.is_rare_drug = :is_rare_drug")
        params["is_rare_drug"] = is_rare_drug

    if has_monograph is not None:
        base_clauses.append("m.has_monograph = :has_monograph")
        params["has_monograph"] = has_monograph

    if is_safety_otc is True:
        base_clauses.append(
            "EXISTS (SELECT 1 FROM gold.v_drug_code_packages cp "
            "WHERE cp.item_seq = m.item_seq AND cp.is_safety_otc)"
        )
    elif is_safety_otc is False:
        base_clauses.append(
            "NOT EXISTS (SELECT 1 FROM gold.v_drug_code_packages cp "
            "WHERE cp.item_seq = m.item_seq AND cp.is_safety_otc)"
        )

    if has_bundle is not None:
        base_clauses.append(
            "m.bundle_count > 0" if has_bundle else "m.bundle_count = 0"
        )

    if has_patent is not None:
        base_clauses.append(
            "m.patent_count > 0" if has_patent else "m.patent_count = 0"
        )

    if has_safety_letter is not None:
        base_clauses.append(
            "m.safety_letter_count > 0"
            if has_safety_letter
            else "m.safety_letter_count = 0"
        )

    if has_supply_shortage is not None:
        base_clauses.append("m.has_recent_supply_shortage = :has_supply_shortage")
        params["has_supply_shortage"] = has_supply_shortage

    if is_supply_report_target is not None:
        base_clauses.append("m.is_supply_report_target = :is_supply_report_target")
        params["is_supply_report_target"] = is_supply_report_target

    facet_where = ("WHERE " + " AND ".join(base_clauses)) if base_clauses else ""

    facet_sql = (
        "SELECT "
        "  COUNT(*) FILTER (WHERE m.is_active_permit) AS active_permit, "
        "  COUNT(*) FILTER (WHERE NOT m.is_active_permit) AS inactive_permit "
        "FROM gold.v_drug_master m " + facet_where
    )
    facet_row = conn.execute(text(facet_sql), params).mappings().one()
    active_cnt = int(facet_row["active_permit"])
    inactive_cnt = int(facet_row["inactive_permit"])
    facets = {
        "active_permit": active_cnt,
        "inactive_permit": inactive_cnt,
        "total": active_cnt + inactive_cnt,
    }

    target_total = (
        active_cnt
        if is_active_permit is True
        else inactive_cnt
        if is_active_permit is False
        else facets["total"]
    )
    if target_total == 0:
        return [], facets

    list_clauses = list(base_clauses)
    if is_active_permit is not None:
        list_clauses.append("m.is_active_permit = :is_active_permit")
        params["is_active_permit"] = is_active_permit
    list_where = ("WHERE " + " AND ".join(list_clauses)) if list_clauses else ""

    if sort == "name_asc":
        order_by = "m.item_name ASC, m.item_seq ASC"
    elif sort == "name_desc":
        order_by = "m.item_name DESC, m.item_seq ASC"
    elif sort == "price_asc":
        order_by = "m.max_price ASC NULLS LAST, m.item_name ASC"
    elif sort == "price_desc":
        order_by = "m.max_price DESC NULLS LAST, m.item_name ASC"
    elif sort == "permit_date_desc":
        order_by = "m.permit_date DESC NULLS LAST, m.item_seq DESC"
    elif has_q:
        order_by = (
            "CASE "
            "  WHEN m.item_seq = :q_exact OR m.edi_code = :q_exact OR m.ingr_code = :q_upper OR m.atc_code = :q_upper THEN 0 "
            "  WHEN m.item_name ILIKE :q_prefix ESCAPE '\\' THEN 1 "
            "  WHEN m.item_name ILIKE :q_like ESCAPE '\\' THEN 2 "
            "  WHEN m.main_ingr_kor ILIKE :q_prefix ESCAPE '\\' "
            "    OR m.main_ingr_eng ILIKE :q_prefix ESCAPE '\\' THEN 3 "
            "  WHEN m.main_ingr_kor ILIKE :q_like ESCAPE '\\' "
            "    OR m.main_ingr_eng ILIKE :q_like ESCAPE '\\' THEN 4 "
            "  ELSE 5 "
            "END ASC, "
            "m.is_active_permit DESC, m.rank_score DESC, "
            "m.has_pill_ident DESC, m.item_name ASC, m.item_seq ASC"
        )
    else:
        order_by = (
            "m.is_active_permit DESC, m.rank_score DESC, "
            "m.has_pill_ident DESC, m.permit_date DESC NULLS LAST, m.item_seq DESC"
        )

    params["limit"] = size
    params["offset"] = (page - 1) * size
    list_sql = (
        "SELECT "
        + _MASTER_CARD_COLS
        + " FROM gold.v_drug_master m "
        + list_where
        + " ORDER BY "
        + order_by
        + " LIMIT :limit OFFSET :offset"
    )
    rows = [dict(r) for r in conn.execute(text(list_sql), params).mappings().all()]
    return rows, facets


def autocomplete_drugs(
    conn: Connection,
    *,
    q: str,
    limit: int,
    active_only: bool,
    code_candidates: list[str] | None = None,
) -> list[dict[str, Any]]:
    """검색창 자동완성 (제품·성분·업체명 + EDI/표준바코드/품목코드 즉시 매칭)."""
    q_clean = q.strip()
    escaped = _escape_like(q_clean)
    cands = [c for c in (code_candidates or []) if c]

    pkg_seqs: list[str] = []
    if cands:
        pkg_seqs = [
            str(r[0])
            for r in conn.execute(
                text(
                    """
                    SELECT DISTINCT item_seq
                    FROM gold.v_drug_code_packages
                    WHERE kd_barcode = ANY(:cands)
                       OR rep_kd_barcode = ANY(:cands)
                       OR edi_code = ANY(:cands)
                    LIMIT 25
                    """
                ),
                {"cands": cands},
            ).all()
            if r[0] is not None
        ]

    params: dict[str, Any] = {
        "q_prefix": f"{escaped}%",
        "q_like": f"%{escaped}%",
        "limit": limit,
    }
    extra_or = ""
    code_rank_when = ""
    if q_clean.isascii() and any(ch.isdigit() for ch in q_clean):
        extra_or += (
            " OR m.edi_code ILIKE :q_prefix ESCAPE '\\'"
            " OR m.item_seq ILIKE :q_prefix ESCAPE '\\'"
        )
    if cands:
        params["cands"] = cands
        extra_or += " OR m.item_seq = ANY(:cands) OR UPPER(COALESCE(m.edi_code, '')) = ANY(:cands)"
        code_rank_when = (
            "WHEN m.item_seq = ANY(:cands) "
            "  OR UPPER(COALESCE(m.edi_code, '')) = ANY(:cands)"
        )
        if pkg_seqs:
            params["pkg_seqs"] = pkg_seqs
            extra_or += " OR m.item_seq = ANY(:pkg_seqs)"
            code_rank_when += " OR m.item_seq = ANY(:pkg_seqs)"
        code_rank_when += " THEN -1 "

    active_clause = "AND m.is_active_permit " if active_only else ""
    sql = (
        "SELECT m.item_seq, m.item_name, m.entp_name, m.etc_otc_name, "
        "       m.is_active_permit, m.pay_type, m.edi_code, m.item_image "
        "FROM gold.v_drug_master m "
        "WHERE ("
        "    m.item_name ILIKE :q_like ESCAPE '\\' "
        "    OR m.main_ingr_kor ILIKE :q_like ESCAPE '\\' "
        "    OR m.main_ingr_eng ILIKE :q_like ESCAPE '\\' "
        "    OR m.entp_name ILIKE :q_prefix ESCAPE '\\'"
        + extra_or
        + ") "
        + active_clause
        + "ORDER BY "
        "    CASE "
        + code_rank_when
        + "        WHEN m.item_name ILIKE :q_prefix ESCAPE '\\' THEN 0 "
        "        WHEN m.item_name ILIKE :q_like ESCAPE '\\' THEN 1 "
        "        WHEN m.main_ingr_kor ILIKE :q_prefix ESCAPE '\\' "
        "          OR m.main_ingr_eng ILIKE :q_prefix ESCAPE '\\' THEN 2 "
        "        ELSE 3 "
        "    END ASC, "
        "    m.is_active_permit DESC, "
        "    m.has_pill_ident DESC, "
        "    LENGTH(SPLIT_PART(m.item_name, '(', 1)) ASC, "
        "    m.rank_score DESC, "
        "    LENGTH(m.item_name) ASC, "
        "    m.item_name ASC "
        "LIMIT :limit"
    )
    rows = conn.execute(text(sql), params).mappings().all()
    return [dict(r) for r in rows]


def find_drugs_by_code(
    conn: Connection, *, code: str
) -> tuple[str | None, list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    """13자리 표준바코드(kd_barcode) · 9자리 보험코드(edi_code) · 품목코드 역조회."""
    clean_code = code.strip()
    pkg_rows = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT item_seq, kd_barcode, edi_code, std_name, pack_total_qty,
                       hira_pay_type, hira_max_price, hira_spec, hira_unit,
                       COALESCE(is_safety_otc, FALSE) AS is_safety_otc,
                       COALESCE(is_special_drug, FALSE) AS is_special_drug
                FROM gold.v_drug_code_packages
                WHERE kd_barcode = :code OR edi_code = :code
                ORDER BY item_seq, apply_start_date DESC NULLS LAST
                LIMIT 50
                """
            ),
            {"code": clean_code},
        )
        .mappings()
        .all()
    ]

    matched_by: str | None = None
    pkg_by_seq: dict[str, list[dict[str, Any]]] = {}
    if pkg_rows:
        matched_by = (
            "barcode"
            if any(r.get("kd_barcode") == clean_code for r in pkg_rows)
            else "edi"
        )
        for pkg in pkg_rows:
            pkg_by_seq.setdefault(str(pkg["item_seq"]), []).append(pkg)
        target_seqs = list(pkg_by_seq.keys())
        drugs = [
            dict(r)
            for r in conn.execute(
                text(
                    "SELECT "
                    + _MASTER_CARD_COLS
                    + " FROM gold.v_drug_master m "
                    + "WHERE m.item_seq = ANY(:seqs) "
                    + "ORDER BY m.is_active_permit DESC, m.item_seq ASC"
                ),
                {"seqs": target_seqs},
            )
            .mappings()
            .all()
        ]
        if drugs:
            return matched_by, drugs, pkg_by_seq

    fallback = [
        dict(r)
        for r in conn.execute(
            text(
                "SELECT "
                + _MASTER_CARD_COLS
                + " FROM gold.v_drug_master m "
                + "WHERE m.edi_code = :code OR m.item_seq = :code "
                + "ORDER BY m.is_active_permit DESC, m.item_seq ASC "
                + "LIMIT 20"
            ),
            {"code": clean_code},
        )
        .mappings()
        .all()
    ]
    if not fallback:
        return None, [], {}
    matched_by = (
        "edi" if any(r.get("edi_code") == clean_code for r in fallback) else "item_seq"
    )
    return matched_by, fallback, {}


def _fetch_package_flags(
    conn: Connection, item_seqs: list[str]
) -> dict[str, dict[str, bool]]:
    if not item_seqs:
        return {}
    rows = (
        conn.execute(
            text(
                """
            SELECT item_seq,
                   COALESCE(BOOL_OR(is_safety_otc), FALSE) AS is_safety_otc,
                   COALESCE(BOOL_OR(is_special_drug), FALSE) AS is_special_drug
            FROM gold.v_drug_code_packages
            WHERE item_seq = ANY(:seqs)
            GROUP BY item_seq
            """
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    return {
        str(r["item_seq"]): {
            "is_safety_otc": bool(r["is_safety_otc"]),
            "is_special_drug": bool(r["is_special_drug"]),
        }
        for r in rows
    }


def drug_exists(conn: Connection, item_seq: str) -> bool:
    row = conn.execute(
        text("SELECT 1 FROM gold.v_drug_master WHERE item_seq = :seq LIMIT 1"),
        {"seq": item_seq},
    ).scalar_one_or_none()
    return row is not None


def _fetch_efficacy_brief(
    conn: Connection, item_seq: str
) -> tuple[str | None, str | None]:
    eg = conn.execute(
        text(
            "SELECT efficacy_text FROM gold.v_drug_easy_guide "
            "WHERE item_seq = :seq AND NULLIF(BTRIM(efficacy_text), '') IS NOT NULL "
            "LIMIT 1"
        ),
        {"seq": item_seq},
    ).scalar_one_or_none()
    if eg:
        return str(eg), "easy_guide"

    ee_rows = (
        conn.execute(
            text(
                """
                SELECT section_title, content
                FROM gold.v_drug_sections
                WHERE item_seq = :seq AND doc_type = 'EE'
                ORDER BY (section_group = 'SUMMARY') DESC, section_seq ASC NULLS LAST
                LIMIT 3
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    )
    if not ee_rows:
        return None, None

    generic_titles = {
        "효능효과",
        "효능·효과",
        "효능ㆍ효과",
        "효능및효과",
        "주효능효과",
        "주효능·효과",
    }
    parts: list[str] = []
    for r in ee_rows:
        st = str(r.get("section_title") or "").strip()
        sc = str(r.get("content") or "").strip()
        st_compact = st.replace(" ", "")
        if st and st_compact not in generic_titles and not sc.startswith(st):
            parts.append(f"{st}: {sc}" if sc else st)
        elif sc:
            parts.append(sc)
    joined = " ".join(parts).strip()
    return (joined, "permit_ee") if joined else (None, None)


def get_drug_detail(conn: Connection, item_seq: str) -> dict[str, Any] | None:
    row = (
        conn.execute(
            text(
                "SELECT "
                + _DETAIL_COLS
                + " FROM gold.v_drug_detail d "
                + "WHERE d.item_seq = :seq "
                + "LIMIT 1"
            ),
            {"seq": item_seq},
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        return None
    rec = dict(row)
    flags = _fetch_package_flags(conn, [item_seq]).get(item_seq, {})
    rec["is_safety_otc"] = flags.get("is_safety_otc", False)
    rec["is_special_drug"] = flags.get("is_special_drug", False)
    eff_raw, eff_src = _fetch_efficacy_brief(conn, item_seq)
    rec["efficacy_raw"] = eff_raw
    rec["efficacy_source"] = eff_src
    return rec


def _fetch_compare_ext_briefs(
    conn: Connection, item_seqs: list[str]
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    if not item_seqs:
        return {}, {}

    bundle_rows = (
        conn.execute(
            text(
                """
                SELECT member_item_seq, cluster_trust_seq, member_role, manuf_name
                FROM gold.v_drug_bundles
                WHERE member_item_seq = ANY(:seqs)
                ORDER BY member_item_seq,
                         (member_role = 'TRUST') DESC,
                         cluster_trust_seq ASC
                """
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    bundle_map: dict[str, dict[str, Any]] = {}
    for r in bundle_rows:
        seq = str(r["member_item_seq"])
        if seq not in bundle_map:
            bundle_map[seq] = {
                "bundle_trust_seq": r.get("cluster_trust_seq"),
                "bundle_role": r.get("member_role"),
                "bundle_manuf_name": r.get("manuf_name"),
            }

    patent_rows = (
        conn.execute(
            text(
                """
                SELECT item_seq,
                       COUNT(*) FILTER (WHERE is_active_patent)::INTEGER AS active_patent_count,
                       MAX(patent_end_date) AS latest_patent_end_date
                FROM gold.v_drug_patents
                WHERE item_seq = ANY(:seqs)
                GROUP BY item_seq
                """
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    patent_map = {
        str(r["item_seq"]): {
            "active_patent_count": int(r["active_patent_count"] or 0),
            "latest_patent_end_date": r.get("latest_patent_end_date"),
        }
        for r in patent_rows
    }
    return bundle_map, patent_map


def get_drugs_for_compare(
    conn: Connection, item_seqs: list[str]
) -> dict[str, dict[str, Any]]:
    rows = (
        conn.execute(
            text(
                "SELECT "
                + _DETAIL_COLS
                + " FROM gold.v_drug_detail d "
                + "WHERE d.item_seq = ANY(:seqs)"
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    flags_map = _fetch_package_flags(conn, item_seqs)
    bundle_map, patent_map = _fetch_compare_ext_briefs(conn, item_seqs)
    result: dict[str, dict[str, Any]] = {}
    for row in rows:
        rec = dict(row)
        seq = str(rec["item_seq"])
        flags = flags_map.get(seq, {})
        b_info = bundle_map.get(seq, {})
        p_info = patent_map.get(seq, {})
        rec["is_safety_otc"] = flags.get("is_safety_otc", False)
        rec["is_special_drug"] = flags.get("is_special_drug", False)
        rec["bundle_trust_seq"] = b_info.get("bundle_trust_seq")
        rec["bundle_role"] = b_info.get("bundle_role")
        rec["bundle_manuf_name"] = b_info.get("bundle_manuf_name")
        rec["active_patent_count"] = p_info.get("active_patent_count", 0)
        rec["latest_patent_end_date"] = p_info.get("latest_patent_end_date")
        result[seq] = rec
    return result


def get_drug_ident(conn: Connection, item_seq: str) -> dict[str, Any] | None:
    row = (
        conn.execute(
            text(
                """
            SELECT item_seq, appearance, image_url, print_front, print_back,
                   drug_shape, color_front, color_back, line_front, line_back,
                   length_long, length_short, thickness, dosage_form_name,
                   class_no, class_name, etc_otc_name,
                   mark_front_desc, mark_back_desc, mark_front_img_url,
                   mark_back_img_url, mark_front_code, mark_back_code,
                   permit_date, image_regist_date, change_date
            FROM gold.v_drug_ident
            WHERE item_seq = :seq
            LIMIT 1
            """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row is not None else None


def get_drug_easy_guide(conn: Connection, item_seq: str) -> dict[str, Any] | None:
    row = (
        conn.execute(
            text(
                """
            SELECT item_seq, item_name, entp_name, efficacy_text, usage_text,
                   warning_text, precaution_text, interaction_text,
                   side_effect_text, storage_text, image_url,
                   open_date, update_date
            FROM gold.v_drug_easy_guide
            WHERE item_seq = :seq
            LIMIT 1
            """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .one_or_none()
    )
    return dict(row) if row is not None else None


def get_drug_ingredients(
    conn: Connection, item_seq: str
) -> dict[str, list[dict[str, Any]]]:
    main_ingrs = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT ingr_key, total_amount_seq, material_seq, material_code,
                       material_name, quantity, unit_name, main_ingr_eng,
                       active_content_note
                FROM gold.v_drug_main_ingrs
                WHERE item_seq = :seq
                ORDER BY total_amount_seq NULLS LAST, material_seq NULLS LAST, ingr_key
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    ]

    parsed = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT role, raw_code, ingr_name, display_order
                FROM gold.v_drug_ingredients
                WHERE item_seq = :seq
                ORDER BY role, display_order NULLS LAST, ingr_name
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    ]

    materials = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT seq_no, total_qty, ingr_name, amount, unit, standard, ingr_info
                FROM gold.v_drug_materials
                WHERE item_seq = :seq
                ORDER BY seq_no NULLS LAST, ingr_name
                """
            ),
            {"seq": item_seq},
        )
        .mappings()
        .all()
    ]

    return {
        "main_ingrs": main_ingrs,
        "parsed": parsed,
        "materials": materials,
    }


def fetch_dispense_inputs(
    conn: Connection, item_seqs: list[str]
) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    """분할·분쇄 판정에 필요한 마스터(분할선·제형·경로·성상) 및 DUR 분할주의 원문을 일괄 조회."""
    if not item_seqs:
        return {}, {}
    master_rows = (
        conn.execute(
            text(
                """
                SELECT item_seq, item_name, route, form_name, appearance,
                       line_front, line_back, COALESCE(has_dur_split, FALSE) AS has_dur_split
                FROM gold.v_drug_master
                WHERE item_seq = ANY(:seqs)
                """
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    master_map = {str(r["item_seq"]): dict(r) for r in master_rows}

    split_rows = (
        conn.execute(
            text(
                """
                SELECT item_seq, form_name, prohibit_content, remark
                FROM gold.v_drug_dur_details
                WHERE item_seq = ANY(:seqs) AND dur_type = 'split'
                ORDER BY item_seq ASC, notice_date DESC NULLS LAST
                """
            ),
            {"seqs": item_seqs},
        )
        .mappings()
        .all()
    )
    split_map: dict[str, list[dict[str, Any]]] = {}
    for r in split_rows:
        split_map.setdefault(str(r["item_seq"]), []).append(dict(r))
    return master_map, split_map


def resolve_codes_batch_raw(
    conn: Connection, *, candidates: list[str]
) -> dict[str, Any]:
    """표준바코드(KD) · 보험코드(EDI) · 품목기준코드 · 구 보험코드(전환) 고속 일괄 조회."""
    if not candidates:
        return {
            "pkg_by_barcode": {},
            "pkg_by_edi": {},
            "master_by_edi": {},
            "master_by_seq": {},
            "legacy_to_edi": {},
            "drugs_by_seq": {},
        }

    pkg_rows = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT item_seq, kd_barcode, rep_kd_barcode, edi_code,
                       pack_total_qty, pack_form, hira_unit
                FROM gold.v_drug_code_packages
                WHERE kd_barcode = ANY(:cands)
                   OR rep_kd_barcode = ANY(:cands)
                   OR edi_code = ANY(:cands)
                ORDER BY (kd_barcode = rep_kd_barcode) DESC NULLS LAST,
                         apply_start_date DESC NULLS LAST
                """
            ),
            {"cands": candidates},
        )
        .mappings()
        .all()
    ]

    pkg_by_barcode: dict[str, dict[str, Any]] = {}
    pkg_by_edi: dict[str, list[dict[str, Any]]] = {}
    discovered_seqs: set[str] = set()

    for pr in pkg_rows:
        seq = str(pr["item_seq"])
        discovered_seqs.add(seq)
        kd = (pr.get("kd_barcode") or "").strip()
        rep_kd = (pr.get("rep_kd_barcode") or "").strip()
        edi = (pr.get("edi_code") or "").strip().upper()
        if kd and kd not in pkg_by_barcode:
            pkg_by_barcode[kd] = pr
        if rep_kd and rep_kd not in pkg_by_barcode:
            pkg_by_barcode[rep_kd] = pr
        if edi:
            pkg_by_edi.setdefault(edi, []).append(pr)

    direct_masters = [
        dict(r)
        for r in conn.execute(
            text(
                """
                SELECT item_seq, edi_code, is_active_permit, rank_score
                FROM gold.v_drug_master
                WHERE edi_code = ANY(:cands) OR item_seq = ANY(:cands)
                ORDER BY is_active_permit DESC, rank_score DESC, item_seq ASC
                """
            ),
            {"cands": candidates},
        )
        .mappings()
        .all()
    ]

    master_by_edi: dict[str, str] = {}
    master_by_seq: dict[str, str] = {}
    for mr in direct_masters:
        seq = str(mr["item_seq"])
        discovered_seqs.add(seq)
        master_by_seq[seq] = seq
        edi = (mr.get("edi_code") or "").strip().upper()
        if edi and edi not in master_by_edi:
            master_by_edi[edi] = seq

    matched_so_far = (
        set(pkg_by_barcode.keys())
        | set(pkg_by_edi.keys())
        | set(master_by_edi.keys())
        | set(master_by_seq.keys())
    )
    leftover = [
        c
        for c in candidates
        if c not in matched_so_far and 7 <= len(c) <= 12 and c.isalnum()
    ]

    legacy_to_edi: dict[str, str] = {}
    if leftover:
        leg_rows = (
            conn.execute(
                text(
                    """
                SELECT BTRIM(prev_edi_code) AS old_edi, edi_code AS new_edi
                FROM gold.v_hira_dgamt_latest
                WHERE NULLIF(BTRIM(prev_edi_code), '') IS NOT NULL
                  AND UPPER(BTRIM(prev_edi_code)) = ANY(:leftover)
                  AND BTRIM(prev_edi_code) <> edi_code
                """
                ),
                {"leftover": leftover},
            )
            .mappings()
            .all()
        )
        new_edis: list[str] = []
        for lr in leg_rows:
            old_c = str(lr["old_edi"]).strip().upper()
            new_c = str(lr["new_edi"]).strip().upper()
            if old_c and new_c:
                legacy_to_edi[old_c] = new_c
                new_edis.append(new_c)

        if new_edis:
            leg_masters = (
                conn.execute(
                    text(
                        """
                    SELECT item_seq, edi_code
                    FROM gold.v_drug_master
                    WHERE edi_code = ANY(:edis)
                    ORDER BY is_active_permit DESC, rank_score DESC, item_seq ASC
                    """
                    ),
                    {"edis": new_edis},
                )
                .mappings()
                .all()
            )
            for lm in leg_masters:
                seq = str(lm["item_seq"])
                edi = (lm.get("edi_code") or "").strip().upper()
                discovered_seqs.add(seq)
                if edi and edi not in master_by_edi:
                    master_by_edi[edi] = seq

    drugs_by_seq: dict[str, dict[str, Any]] = {}
    if discovered_seqs:
        full_rows = (
            conn.execute(
                text(
                    """
                SELECT item_seq, item_name, entp_name, etc_otc_name,
                       is_active_permit, cancel_status, edi_code, pay_type,
                       max_price, item_image, route, form_name, appearance,
                       line_front, line_back,
                       COALESCE(has_dur_split, FALSE) AS has_dur_split,
                       rank_score
                FROM gold.v_drug_master
                WHERE item_seq = ANY(:seqs)
                """
                ),
                {"seqs": list(discovered_seqs)},
            )
            .mappings()
            .all()
        )
        for fr in full_rows:
            drugs_by_seq[str(fr["item_seq"])] = dict(fr)

    return {
        "pkg_by_barcode": pkg_by_barcode,
        "pkg_by_edi": pkg_by_edi,
        "master_by_edi": master_by_edi,
        "master_by_seq": master_by_seq,
        "legacy_to_edi": legacy_to_edi,
        "drugs_by_seq": drugs_by_seq,
    }
