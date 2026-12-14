-- =============================================================================
-- 06_gold_serving.sql : FastAPI 전용 Gold 서빙 계층 (보조 뷰 4 + 마트 5 + 서빙 뷰 21)
-- -----------------------------------------------------------------------------
-- 요구 버전 : PostgreSQL 12+ (pg_trgm 확장 필수)
-- 실행 방법 : psql -v ON_ERROR_STOP=1 -U yak -d yak -f sql/06_gold_serving.sql
--
-- ※ 일상 운영 갱신(`yak refresh`) 순서 (무중단 REFRESH CONCURRENTLY):
--    Step 1 (독립) : gold.mv_drug_master, gold.mv_drug_dur_combo, gold.mv_drug_code_packages
--    Step 2 (의존) : gold.mv_dur_ingr_drugs, gold.mv_drug_flags
-- ※ 대용량 자기조인 뷰(`v_drug_alternatives`, `v_drug_dur_combo_drugs`)는
--    API에서 반드시 `WHERE source_item_seq = :item_seq` + `LIMIT` 조건을 강제할 것.
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS pg_trgm;

BEGIN;

SET LOCAL lock_timeout = '10s';
SET LOCAL work_mem = '128MB';

-- -----------------------------------------------------------------------------
-- [CLEANUP] 역의존 순서로 기존 Gold 오브젝트 정리 (CASCADE 미사용)
-- -----------------------------------------------------------------------------
DROP MATERIALIZED VIEW IF EXISTS
    gold.mv_drug_flags__next,
    gold.mv_dur_ingr_drugs__next,
    gold.mv_drug_dur_combo__next,
    gold.mv_drug_master__next,
    gold.mv_drug_code_packages__next,
    gold.mv_drug_flags__old,
    gold.mv_dur_ingr_drugs__old,
    gold.mv_drug_dur_combo__old,
    gold.mv_drug_master__old,
    gold.mv_drug_code_packages__old;

DROP VIEW IF EXISTS
    gold.v_drug_detail,
    gold.v_drug_master,
    gold.v_drug_easy_guide,
    gold.v_drug_ident,
    gold.v_drug_main_ingrs,
    gold.v_drug_code_packages,
    gold.v_drug_price_history,
    gold.v_drug_dur_details,
    gold.v_drug_dur_combo_drugs,
    gold.v_drug_dur_combo,
    gold.v_drug_alternatives,
    gold.v_drug_recalls,
    gold.v_drug_sections,
    gold.v_drug_organ_dosing,
    gold.v_drug_ingredients,
    gold.v_drug_materials,
    gold.v_drug_diseases,
    gold.v_drug_monographs,
    gold.v_drug_nedrug_docs,
    gold.v_drug_production,
    gold.v_drug_change_history;

DROP MATERIALIZED VIEW IF EXISTS
    gold.mv_drug_code_packages,
    gold.mv_drug_flags,
    gold.mv_dur_ingr_drugs,
    gold.mv_drug_dur_combo,
    gold.mv_drug_master;

DROP VIEW IF EXISTS
    gold.v_dur_combo_bidirectional,
    gold.v_dur_rules_all,
    gold.v_hira_dgamt_latest,
    gold.v_kpis_latest_codes;

-- =============================================================================
-- [PART 1] 보조 정규화 · 스냅샷 뷰 (4종)
-- =============================================================================

-- [1-1] gold.v_kpis_latest_codes : KPIS 표준코드(kd_barcode)별 최신 고시 스냅샷
CREATE VIEW gold.v_kpis_latest_codes AS
SELECT DISTINCT ON (kd_barcode)
       kd_barcode,
       apply_start_date,
       apply_end_date,
       edi_code,
       item_seq,
       std_name,
       transfer_start_date,
       transfer_end_date,
       pack_total_qty,
       max_price,
       pay_type_code,
       is_safety_otc,
       etc_otc_code,
       is_special_drug,
       mfds_cancel_date,
       serial_excl_code,
       serial_excl_reason_code,
       reader_type_code
FROM src.kpis_standard_codes
WHERE NOT is_deleted
ORDER BY kd_barcode,
         apply_start_date DESC NULLS LAST,
         COALESCE(apply_end_date, 'infinity'::DATE) DESC,
         edi_code ASC NULLS LAST,
         item_seq ASC NULLS LAST;

-- [1-2] gold.v_hira_dgamt_latest : 심평원 보험코드(edi_code)별 최신 약가·급여 스냅샷
CREATE VIEW gold.v_hira_dgamt_latest AS
SELECT DISTINCT ON (edi_code)
       edi_code,
       apply_start_date,
       item_name,
       entp_name,
       ingr_code,
       meft_div_no,
       route,
       spec,
       unit,
       max_price,
       pay_type,
       etc_otc,
       subst_possible_type,
       low_price_ess_type,
       low_price_ess_add_price,
       opt_compound_type,
       prev_edi_code,
       next_edi_code,
       sell_expect_date
FROM src.hira_dgamt
WHERE NOT is_deleted
ORDER BY edi_code,
         apply_start_date DESC NULLS LAST,
         CASE pay_type
             WHEN '급여' THEN 1
             WHEN '보훈급여' THEN 2
             WHEN '비급여' THEN 3
             WHEN '산정불가' THEN 4
             WHEN '임의불가' THEN 5
             WHEN '삭제' THEN 8
             ELSE 6
         END,
         max_price DESC NULLS LAST,
         ingr_code ASC NULLS LAST;

-- [1-3] gold.v_dur_rules_all : 식약처 품목 DUR 7개 원천 테이블 통합 뷰
CREATE VIEW gold.v_dur_rules_all AS
SELECT rule_key, 'age'::TEXT AS dur_type, item_seq, type_name, ingr_code, ingr_name, ingr_eng_name,
       mix_type, mix_ingr, main_ingr, NULL::TEXT AS effect_group_name, NULL::TEXT AS series_name,
       prohibit_content, remark, permit_date, notice_date, change_date
FROM src.mfds_dur_age WHERE NOT is_deleted
UNION ALL
SELECT rule_key, 'pregnancy'::TEXT, item_seq, type_name, ingr_code, ingr_name, ingr_eng_name,
       mix_type, mix_ingr, main_ingr, NULL::TEXT, NULL::TEXT,
       prohibit_content, remark, permit_date, notice_date, change_date
FROM src.mfds_dur_pregnancy WHERE NOT is_deleted
UNION ALL
SELECT rule_key, 'elderly'::TEXT, item_seq, type_name, ingr_code, ingr_name, ingr_eng_name,
       mix_type, mix_ingr, main_ingr, NULL::TEXT, NULL::TEXT,
       prohibit_content, remark, permit_date, notice_date, change_date
FROM src.mfds_dur_elderly WHERE NOT is_deleted
UNION ALL
SELECT rule_key, 'dosage'::TEXT, item_seq, type_name, ingr_code, ingr_name, ingr_eng_name,
       mix_type, mix_ingr, main_ingr, NULL::TEXT, NULL::TEXT,
       prohibit_content, remark, permit_date, notice_date, change_date
FROM src.mfds_dur_dosage WHERE NOT is_deleted
UNION ALL
SELECT rule_key, 'duration'::TEXT, item_seq, type_name, ingr_code, ingr_name, ingr_eng_name,
       mix_type, mix_ingr, main_ingr, NULL::TEXT, NULL::TEXT,
       prohibit_content, remark, permit_date, notice_date, change_date
FROM src.mfds_dur_duration WHERE NOT is_deleted
UNION ALL
SELECT rule_key, 'efficacy_dup'::TEXT, item_seq, type_name, ingr_code, ingr_name, ingr_eng_name,
       mix_type, mix_ingr, main_ingr, effect_group_name, series_name,
       prohibit_content, remark, permit_date, notice_date, change_date
FROM src.mfds_dur_efficacy_dup WHERE NOT is_deleted
UNION ALL
SELECT rule_key, 'split'::TEXT, item_seq, type_name, NULL::TEXT, NULL::TEXT, NULL::TEXT,
       mix_type, NULL::TEXT, main_ingr, NULL::TEXT, NULL::TEXT,
       prohibit_content, remark, permit_date, NULL::DATE, change_date
FROM src.mfds_dur_split WHERE NOT is_deleted;

-- [1-4] gold.v_dur_combo_bidirectional : DUR 성분 병용금기(정상) 양방향 전개 + 정방향 우선 중복 제거
CREATE VIEW gold.v_dur_combo_bidirectional AS
WITH expanded AS (
    SELECT
        combo_key,
        TRUE                  AS is_forward,
        ingr_code             AS base_ingr_code,
        ingr_kor_name         AS base_ingr_kor_name,
        ingr_eng_name         AS base_ingr_eng_name,
        origin_raw            AS base_origin_raw,
        ingr_class            AS base_class,
        mixture_ingr_code     AS target_ingr_code,
        mixture_ingr_kor_name AS target_ingr_kor_name,
        mixture_ingr_eng_name AS target_ingr_eng_name,
        mixture_origin_raw    AS target_origin_raw,
        mixture_class         AS target_class,
        prohibit_content,
        remark,
        notice_date,
        mix_type              AS base_mix_type,
        mix_ingr              AS base_mix_ingr,
        mixture_mix_type      AS target_mix_type,
        mixture_mix_ingr      AS target_mix_ingr
    FROM src.mfds_dur_ingr_combo
    WHERE NOT is_deleted
      AND status_name = '정상'
    UNION ALL
    SELECT
        combo_key,
        FALSE                 AS is_forward,
        mixture_ingr_code     AS base_ingr_code,
        mixture_ingr_kor_name AS base_ingr_kor_name,
        mixture_ingr_eng_name AS base_ingr_eng_name,
        mixture_origin_raw    AS base_origin_raw,
        mixture_class         AS base_class,
        ingr_code             AS target_ingr_code,
        ingr_kor_name         AS target_ingr_kor_name,
        ingr_eng_name         AS target_ingr_eng_name,
        origin_raw            AS target_origin_raw,
        ingr_class            AS target_class,
        prohibit_content,
        remark,
        notice_date,
        mixture_mix_type      AS base_mix_type,
        mixture_mix_ingr      AS base_mix_ingr,
        mix_type              AS target_mix_type,
        mix_ingr              AS target_mix_ingr
    FROM src.mfds_dur_ingr_combo
    WHERE NOT is_deleted
      AND status_name = '정상'
      AND ingr_code IS DISTINCT FROM mixture_ingr_code
)
SELECT DISTINCT ON (
    base_ingr_code,
    target_ingr_code,
    COALESCE(base_mix_type, ''),
    COALESCE(base_mix_ingr, ''),
    COALESCE(target_mix_type, ''),
    COALESCE(target_mix_ingr, '')
)
    combo_key,
    base_ingr_code,
    base_ingr_kor_name,
    base_ingr_eng_name,
    base_origin_raw,
    base_class,
    target_ingr_code,
    target_ingr_kor_name,
    target_ingr_eng_name,
    target_origin_raw,
    target_class,
    prohibit_content,
    remark,
    notice_date,
    base_mix_type,
    base_mix_ingr,
    target_mix_type,
    target_mix_ingr
FROM expanded
WHERE base_ingr_code IS NOT NULL
  AND target_ingr_code IS NOT NULL
ORDER BY
    base_ingr_code,
    target_ingr_code,
    COALESCE(base_mix_type, ''),
    COALESCE(base_mix_ingr, ''),
    COALESCE(target_mix_type, ''),
    COALESCE(target_mix_ingr, ''),
    is_forward DESC,
    notice_date DESC NULLS LAST,
    combo_key ASC;

-- =============================================================================
-- [PART 2] 고속 Materialized View 4종 + 운영 인덱스 + ANALYZE
-- =============================================================================

-- [2-1] gold.mv_drug_master : 품목 통합 마스터 마트 (1행 = 1품목 item_seq)
CREATE MATERIALIZED VIEW gold.mv_drug_master AS
WITH kpis_edi_summary AS (
    SELECT item_seq,
           edi_code,
           COALESCE(
               BOOL_OR(COALESCE(apply_end_date, 'infinity'::DATE) >= CURRENT_DATE),
               FALSE
           )                     AS is_active,
           MAX(apply_start_date) AS latest_kpis_date
    FROM src.kpis_standard_codes
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
      AND NULLIF(BTRIM(edi_code), '') IS NOT NULL
    GROUP BY item_seq, edi_code
),
rep_edi AS (
    SELECT DISTINCT ON (ke.item_seq)
           ke.item_seq,
           ke.edi_code,
           CASE WHEN BTRIM(h.ingr_code) = '' THEN NULL ELSE h.ingr_code END AS ingr_code,
           h.meft_div_no,
           h.route,
           h.spec,
           h.unit,
           h.max_price,
           h.pay_type,
           h.etc_otc,
           h.subst_possible_type,
           h.apply_start_date AS price_apply_date
    FROM kpis_edi_summary ke
    LEFT JOIN gold.v_hira_dgamt_latest h ON ke.edi_code = h.edi_code
    ORDER BY ke.item_seq,
             ke.is_active DESC NULLS LAST,
             CASE h.pay_type
                 WHEN '급여' THEN 1
                 WHEN '보훈급여' THEN 2
                 WHEN '비급여' THEN 3
                 WHEN '산정불가' THEN 4
                 WHEN '임의불가' THEN 5
                 WHEN '삭제' THEN 8
                 ELSE 6
             END,
             h.apply_start_date DESC NULLS LAST,
             ke.latest_kpis_date DESC NULLS LAST,
             ke.edi_code ASC
),
pkg_cnt AS (
    SELECT item_seq,
           COUNT(DISTINCT NULLIF(BTRIM(edi_code), ''))::INTEGER   AS edi_count,
           COUNT(DISTINCT NULLIF(BTRIM(kd_barcode), ''))::INTEGER AS barcode_count
    FROM src.kpis_standard_codes
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
    GROUP BY item_seq
),
ingr_agg AS (
    SELECT ingr_code,
           MIN(CASE WHEN BTRIM(ingr_base_code) = '' THEN NULL ELSE ingr_base_code END) AS ingr_base_code,
           MIN(div_name)  AS div_name,
           MIN(route)     AS ingr_route,
           MIN(form_name) AS form_name,
           STRING_AGG(
               TRIM(CONCAT_WS(' ', ingr_name, NULLIF(CONCAT(quantity_text, unit_name), ''))),
               ' + '
               ORDER BY ingr_name
           )              AS hira_ingr_summary
    FROM src.hira_ingr_master
    WHERE NOT is_deleted
      AND NULLIF(BTRIM(ingr_code), '') IS NOT NULL
    GROUP BY ingr_code
),
atc_by_edi AS (
    SELECT DISTINCT ON (edi_code)
           edi_code,
           atc_code,
           atc_name
    FROM src.hira_atc_master
    WHERE NOT is_deleted
      AND NULLIF(BTRIM(edi_code), '') IS NOT NULL
      AND NULLIF(BTRIM(atc_code), '') IS NOT NULL
    ORDER BY edi_code,
             LENGTH(BTRIM(atc_code)) DESC,
             atc_code ASC,
             atc_name ASC NULLS LAST
),
atc_dict AS (
    SELECT DISTINCT ON (atc_code)
           atc_code,
           atc_name
    FROM src.hira_atc_master
    WHERE NOT is_deleted
      AND NULLIF(BTRIM(atc_code), '') IS NOT NULL
      AND NULLIF(BTRIM(atc_name), '') IS NOT NULL
    ORDER BY atc_code,
             atc_name ASC
),
prmsn_1to1 AS (
    SELECT DISTINCT ON (item_seq)
           item_seq,
           etc_otc_name,
           main_ingr_eng,
           main_ingr_count,
           product_type,
           big_image_url
    FROM src.mfds_drug_prmsn_list
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
    ORDER BY item_seq,
             (NULLIF(BTRIM(big_image_url), '') IS NOT NULL) DESC,
             permit_no DESC NULLS LAST
),
ident_1to1 AS (
    SELECT DISTINCT ON (item_seq)
           item_seq,
           image_url,
           drug_shape,
           color_front,
           color_back,
           print_front,
           print_back,
           line_front,
           line_back,
           length_long,
           length_short,
           thickness,
           dosage_form_name,
           class_no,
           class_name,
           etc_otc_name
    FROM src.mfds_drug_idents
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
    ORDER BY item_seq,
             change_date DESC NULLS LAST,
             image_regist_date DESC NULLS LAST,
             permit_date DESC NULLS LAST
),
guide_1to1 AS (
    SELECT DISTINCT ON (item_seq)
           item_seq,
           image_url
    FROM src.mfds_drug_guides
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
    ORDER BY item_seq,
             update_date DESC NULLS LAST,
             open_date DESC NULLS LAST
),
bioeq_1to1 AS (
    SELECT DISTINCT item_seq
    FROM src.mfds_drug_bioeq
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
),
comp_1to1 AS (
    SELECT DISTINCT item_seq
    FROM src.mfds_drug_comp
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
),
dur_agg AS (
    SELECT item_seq,
           COUNT(*)::INTEGER                                         AS dur_rule_count,
           ARRAY_AGG(DISTINCT dur_type ORDER BY dur_type)            AS dur_type_codes,
           ARRAY_AGG(DISTINCT type_name ORDER BY type_name)
               FILTER (WHERE type_name IS NOT NULL)                  AS dur_type_names,
           BOOL_OR(dur_type = 'pregnancy')                           AS has_dur_pregnancy,
           BOOL_OR(dur_type = 'age')                                 AS has_dur_age,
           BOOL_OR(dur_type = 'elderly')                             AS has_dur_elderly,
           BOOL_OR(dur_type = 'dosage')                              AS has_dur_dosage,
           BOOL_OR(dur_type = 'duration')                            AS has_dur_duration,
           BOOL_OR(dur_type = 'efficacy_dup')                        AS has_dur_efficacy_dup,
           BOOL_OR(dur_type = 'split')                               AS has_dur_split
    FROM gold.v_dur_rules_all
    WHERE item_seq IS NOT NULL
    GROUP BY item_seq
),
nedrug_prod_agg AS (
    SELECT item_seq,
           (ARRAY_AGG(prod_year ORDER BY prod_year DESC))[1]::SMALLINT          AS latest_prod_year,
           (ARRAY_AGG(prod_amount_thousand ORDER BY prod_year DESC))[1]::BIGINT AS latest_prod_amount,
           ROUND(AVG(prod_amount_thousand) FILTER (
               WHERE prod_year >= EXTRACT(YEAR FROM CURRENT_DATE)::INTEGER - 3
           ))::BIGINT                                                           AS avg_3y_prod_amount,
           COUNT(*)::INTEGER                                                    AS prod_year_count
    FROM src.nedrug_production_records
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
    GROUP BY item_seq
)
SELECT m.item_seq,
       m.item_name,
       m.item_eng_name,
       m.entp_name,
       m.entp_eng_name,
       CASE COALESCE(
                NULLIF(BTRIM(pl.etc_otc_name), ''),
                NULLIF(BTRIM(ident.etc_otc_name), ''),
                CASE
                    WHEN NULLIF(BTRIM(m.etc_otc_code), '') IS NOT NULL
                     AND BTRIM(m.etc_otc_code) !~ '^[0-9A-Za-z_]+$'
                        THEN BTRIM(m.etc_otc_code)
                END,
                CASE
                    WHEN NULLIF(BTRIM(rep.etc_otc), '') IS NOT NULL
                     AND BTRIM(rep.etc_otc) !~ '^[0-9A-Za-z_]+$'
                        THEN BTRIM(rep.etc_otc)
                END
            )
           WHEN '전문' THEN '전문의약품'
           WHEN '일반' THEN '일반의약품'
           ELSE COALESCE(
                    NULLIF(BTRIM(pl.etc_otc_name), ''),
                    NULLIF(BTRIM(ident.etc_otc_name), ''),
                    CASE
                        WHEN NULLIF(BTRIM(m.etc_otc_code), '') IS NOT NULL
                         AND BTRIM(m.etc_otc_code) !~ '^[0-9A-Za-z_]+$'
                            THEN BTRIM(m.etc_otc_code)
                    END,
                    CASE
                        WHEN NULLIF(BTRIM(rep.etc_otc), '') IS NOT NULL
                         AND BTRIM(rep.etc_otc) !~ '^[0-9A-Za-z_]+$'
                            THEN BTRIM(rep.etc_otc)
                    END
                )
       END                                                         AS etc_otc_name,
       m.cancel_status,
       COALESCE(m.cancel_status = '정상', FALSE)                   AS is_active_permit,
       m.permit_date,
       m.cancel_date,
       m.change_date,
       COALESCE(m.is_rare_drug, FALSE)                             AS is_rare_drug,
       m.appearance,
       m.package_unit,
       m.storage_method,
       m.validity_period,
       m.main_ingr_kor,
       COALESCE(NULLIF(BTRIM(m.main_ingr_eng), ''), NULLIF(BTRIM(pl.main_ingr_eng), '')) AS main_ingr_eng,
       pl.main_ingr_count,

       -- 대표 보험코드 & 심평원 최신 약가/급여
       rep.edi_code,
       rep.pay_type,
       rep.max_price,
       rep.price_apply_date,
       rep.spec                                                    AS hira_spec,
       rep.unit                                                    AS hira_unit,
       rep.subst_possible_type,
       COALESCE(pkg.edi_count, 0)                                  AS edi_count,
       COALESCE(pkg.barcode_count, 0)                              AS barcode_count,

       -- 심평원 주성분 & 약효분류
       rep.ingr_code,
       ingr.ingr_base_code,
       COALESCE(
           NULLIF(BTRIM(ident.class_no), ''),
           NULLIF((regexp_match(pl.product_type, '^\[([^\]]+)\]'))[1], ''),
           CASE WHEN rep.meft_div_no ~ '^\d{3}$' THEN '0' || rep.meft_div_no || '0' END
       )                                                           AS kfdc_class_no,
       COALESCE(
           NULLIF(BTRIM(rep.meft_div_no), ''),
           CASE
               WHEN COALESCE(NULLIF(BTRIM(ident.class_no), ''), (regexp_match(pl.product_type, '^\[([^\]]+)\]'))[1]) ~ '^0\d{3}0$'
                   THEN SUBSTRING(COALESCE(NULLIF(BTRIM(ident.class_no), ''), (regexp_match(pl.product_type, '^\[([^\]]+)\]'))[1]) FROM 2 FOR 3)
           END
       )                                                           AS meft_div_no,
       COALESCE(
           NULLIF(BTRIM(ingr.div_name), ''),
           NULLIF(BTRIM(ident.class_name), ''),
           NULLIF(BTRIM(regexp_replace(pl.product_type, '^\[[^\]]+\]\s*', '')), '')
       )                                                           AS class_name,
       COALESCE(rep.route, ingr.ingr_route)                        AS route,
       COALESCE(ingr.form_name, ident.dosage_form_name)            AS form_name,
       ingr.hira_ingr_summary,

       -- WHO ATC 코드
       COALESCE(
           atc_edi.atc_code,
           CASE WHEN BTRIM(m.atc_code) = '' THEN NULL ELSE m.atc_code END
       )                                                           AS atc_code,
       CASE
           WHEN LENGTH(BTRIM(COALESCE(atc_edi.atc_code, m.atc_code))) >= 5
               THEN LEFT(BTRIM(COALESCE(atc_edi.atc_code, m.atc_code)), 5)
       END                                                         AS atc_lvl4,
       COALESCE(atc_edi.atc_name, atc_d.atc_name)                  AS atc_name,

       -- 낱알식별 & 3단 이미지 폴백
       COALESCE(
           NULLIF(BTRIM(ident.image_url), ''),
           NULLIF(BTRIM(pl.big_image_url), ''),
           NULLIF(BTRIM(guide.image_url), '')
       )                                                           AS item_image,
       (ident.item_seq IS NOT NULL)                                AS has_pill_ident,
       ident.drug_shape,
       ident.color_front,
       ident.color_back,
       ident.print_front,
       ident.print_back,
       ident.line_front,
       ident.line_back,
       ident.length_long,
       ident.length_short,
       ident.thickness,

       -- e약은요 · 생동성 · 대조약 · 규제 배지
       (guide.item_seq IS NOT NULL)                                AS has_easy_guide,
       (bioeq.item_seq IS NOT NULL)                                AS is_bioeq,
       (comp.item_seq IS NOT NULL)                                 AS is_comp_drug,
       m.consign_manufacturer,
       m.permit_kind_name,
       m.product_category,
       m.industry_type,
       m.new_drug_class,
       m.narcotic_kind,
       COALESCE(m.narcotic_kind IN ('마약', '향정', '한외마약'), FALSE) AS is_narcotic,
       (COALESCE(m.new_drug_class, '') LIKE '%신약%')              AS is_new_drug,
       (COALESCE(m.industry_type, '') LIKE '%수입%')               AS is_imported,
       (NULLIF(BTRIM(COALESCE(m.pn_doc_text, '')), '') IS NOT NULL) AS has_pn_doc,

       -- 품목 DUR 7종 요약
       COALESCE(dur.dur_rule_count, 0)                             AS dur_rule_count,
       COALESCE(dur.dur_type_codes, ARRAY[]::TEXT[])               AS dur_type_codes,
       COALESCE(dur.dur_type_names, ARRAY[]::TEXT[])               AS dur_type_names,
       COALESCE(dur.has_dur_pregnancy, FALSE)                      AS has_dur_pregnancy,
       COALESCE(dur.has_dur_age, FALSE)                            AS has_dur_age,
       COALESCE(dur.has_dur_elderly, FALSE)                        AS has_dur_elderly,
       COALESCE(dur.has_dur_dosage, FALSE)                         AS has_dur_dosage,
       COALESCE(dur.has_dur_duration, FALSE)                       AS has_dur_duration,
       COALESCE(dur.has_dur_efficacy_dup, FALSE)                   AS has_dur_efficacy_dup,
       COALESCE(dur.has_dur_split, FALSE)                          AS has_dur_split,

       -- 의약품안전나라 생산실적 집계 (검색·대체약 랭킹 가중치)
       np.latest_prod_year,
       np.latest_prod_amount,
       np.avg_3y_prod_amount,
       COALESCE(np.prod_year_count, 0)                             AS prod_year_count,
       ROUND(LN(1 + COALESCE(np.latest_prod_amount, 0)::NUMERIC), 4)::DOUBLE PRECISION AS prod_rank_score
FROM src.mfds_drugs m
LEFT JOIN prmsn_1to1 pl      ON pl.item_seq      = m.item_seq
LEFT JOIN rep_edi rep        ON rep.item_seq     = m.item_seq
LEFT JOIN pkg_cnt pkg        ON pkg.item_seq     = m.item_seq
LEFT JOIN ingr_agg ingr      ON ingr.ingr_code   = rep.ingr_code
LEFT JOIN atc_by_edi atc_edi ON atc_edi.edi_code = rep.edi_code
LEFT JOIN atc_dict atc_d     ON atc_d.atc_code   = BTRIM(COALESCE(atc_edi.atc_code, m.atc_code))
LEFT JOIN ident_1to1 ident   ON ident.item_seq   = m.item_seq
LEFT JOIN guide_1to1 guide   ON guide.item_seq   = m.item_seq
LEFT JOIN bioeq_1to1 bioeq   ON bioeq.item_seq   = m.item_seq
LEFT JOIN comp_1to1 comp     ON comp.item_seq    = m.item_seq
LEFT JOIN dur_agg dur        ON dur.item_seq     = m.item_seq
LEFT JOIN nedrug_prod_agg np ON np.item_seq      = m.item_seq
WHERE NOT m.is_deleted
  AND m.item_seq IS NOT NULL;

CREATE UNIQUE INDEX idx_gold_mv_drug_master_pk
    ON gold.mv_drug_master (item_seq);
CREATE INDEX idx_gold_mv_drug_master_edi
    ON gold.mv_drug_master (edi_code) WHERE edi_code IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_ingr
    ON gold.mv_drug_master (ingr_code, is_active_permit) WHERE ingr_code IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_ingr_base
    ON gold.mv_drug_master (ingr_base_code, is_active_permit) WHERE ingr_base_code IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_atc
    ON gold.mv_drug_master (atc_code, is_active_permit) WHERE atc_code IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_atc_lvl4
    ON gold.mv_drug_master (atc_lvl4, is_active_permit) WHERE atc_lvl4 IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_active
    ON gold.mv_drug_master (permit_date DESC NULLS LAST, item_seq) WHERE is_active_permit;
CREATE INDEX idx_gold_mv_drug_master_prod_rank
    ON gold.mv_drug_master (prod_rank_score DESC, item_seq) WHERE latest_prod_amount IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_kfdc_class
    ON gold.mv_drug_master (kfdc_class_no) WHERE kfdc_class_no IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_meft_div
    ON gold.mv_drug_master (meft_div_no) WHERE meft_div_no IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_pill_shape_color
    ON gold.mv_drug_master (drug_shape, color_front, color_back) WHERE has_pill_ident;

CREATE INDEX idx_gold_mv_drug_master_item_name_trgm
    ON gold.mv_drug_master USING GIN (item_name gin_trgm_ops) WHERE item_name IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_item_eng_trgm
    ON gold.mv_drug_master USING GIN (item_eng_name gin_trgm_ops) WHERE item_eng_name IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_entp_name_trgm
    ON gold.mv_drug_master USING GIN (entp_name gin_trgm_ops) WHERE entp_name IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_ingr_kor_trgm
    ON gold.mv_drug_master USING GIN (main_ingr_kor gin_trgm_ops) WHERE main_ingr_kor IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_ingr_eng_trgm
    ON gold.mv_drug_master USING GIN (main_ingr_eng gin_trgm_ops) WHERE main_ingr_eng IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_hira_ingr_trgm
    ON gold.mv_drug_master USING GIN (hira_ingr_summary gin_trgm_ops) WHERE hira_ingr_summary IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_print_front_trgm
    ON gold.mv_drug_master USING GIN (print_front gin_trgm_ops) WHERE print_front IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_print_back_trgm
    ON gold.mv_drug_master USING GIN (print_back gin_trgm_ops) WHERE print_back IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_class_name_trgm
    ON gold.mv_drug_master USING GIN (class_name gin_trgm_ops) WHERE class_name IS NOT NULL;
CREATE INDEX idx_gold_mv_drug_master_atc_name_trgm
    ON gold.mv_drug_master USING GIN (atc_name gin_trgm_ops) WHERE atc_name IS NOT NULL;

ANALYZE gold.mv_drug_master;

-- [2-2] gold.mv_drug_dur_combo : 품목별 DUR 병용금기 마트 (단일/복합 교차오염 차단 + TEXT[] 해시 최적화)
CREATE MATERIALIZED VIEW gold.mv_drug_dur_combo AS
WITH
single_ingr_mcodes AS (
    SELECT DISTINCT
        c.base_ingr_code AS dur_ingr_code,
        mat.m_code[1]    AS m_code
    FROM gold.v_dur_combo_bidirectional c
    CROSS JOIN LATERAL regexp_matches(COALESCE(c.base_origin_raw, ''), '\[([A-Z]\d+)\]', 'g') AS mat(m_code)
    WHERE c.base_mix_type = '단일'
      AND c.base_ingr_code IS NOT NULL
),
mix_only_tokens AS (
    SELECT DISTINCT
        c.base_ingr_code     AS dur_ingr_code,
        c.base_ingr_kor_name AS dur_ingr_kor_name,
        c.base_mix_ingr      AS partner_raw,
        tok.part[1]          AS m_code,
        btrim(tok.part[2])   AS m_name
    FROM gold.v_dur_combo_bidirectional c
    CROSS JOIN LATERAL regexp_matches(COALESCE(c.base_origin_raw, ''), '\[([A-Z]\d+)\]([^/]*)', 'g') AS tok(part)
    WHERE COALESCE(c.base_mix_type, '') <> '단일'
      AND c.base_ingr_code IS NOT NULL
      AND NOT EXISTS (
          SELECT 1
          FROM single_ingr_mcodes s
          WHERE s.dur_ingr_code = c.base_ingr_code
      )
),
mix_only_ingr_mcodes AS (
    SELECT DISTINCT
        t.dur_ingr_code,
        t.m_code
    FROM mix_only_tokens t
    WHERE NOT EXISTS (
        SELECT 1
        FROM single_ingr_mcodes s
        WHERE s.m_code = t.m_code
          AND s.dur_ingr_code <> t.dur_ingr_code
    )
      AND NOT EXISTS (
          SELECT 1
          FROM regexp_matches(COALESCE(t.partner_raw, ''), '\(([^()]+)\)', 'g') AS p(kor)
          WHERE length(btrim(p.kor[1])) >= 2
            AND replace(lower(t.m_name), ' ', '') LIKE '%' || replace(lower(btrim(p.kor[1])), ' ', '') || '%'
            AND replace(lower(COALESCE(t.dur_ingr_kor_name, '')), ' ', '') NOT LIKE '%' || replace(lower(btrim(p.kor[1])), ' ', '') || '%'
      )
),
ingr_mcodes AS (
    SELECT dur_ingr_code, m_code FROM single_ingr_mcodes
    UNION
    SELECT dur_ingr_code, m_code FROM mix_only_ingr_mcodes
),
drug_mcodes AS (
    SELECT
        m.item_seq,
        m.item_name,
        btrim(mi.material_code::text) AS m_code
    FROM src.mfds_drugs m
    JOIN src.mfds_drug_main_ingrs mi
      ON mi.item_seq = m.item_seq
     AND NOT mi.is_deleted
    WHERE NOT m.is_deleted
      AND m.item_seq IS NOT NULL
      AND mi.material_code IS NOT NULL
      AND btrim(mi.material_code::text) ~ '^[A-Z]\d+$'
    UNION
    SELECT
        m.item_seq,
        m.item_name,
        mat.m_code[1] AS m_code
    FROM src.mfds_drugs m
    CROSS JOIN LATERAL regexp_matches(COALESCE(m.main_ingr_kor, ''), '\[([A-Z]\d+)\]', 'g') AS mat(m_code)
    WHERE NOT m.is_deleted
      AND m.item_seq IS NOT NULL
),
drug_mcode_counts AS (
    SELECT item_seq, COUNT(DISTINCT m_code) AS m_code_cnt
    FROM drug_mcodes
    GROUP BY item_seq
),
drug_dur_ingrs AS (
    SELECT DISTINCT
        d.item_seq,
        d.item_name,
        im.dur_ingr_code
    FROM drug_mcodes d
    JOIN ingr_mcodes im
      ON im.m_code = d.m_code
    WHERE im.dur_ingr_code IS NOT NULL
),
drug_dur_ingr_sets AS (
    SELECT
        item_seq,
        ARRAY_AGG(dur_ingr_code::TEXT ORDER BY dur_ingr_code::TEXT) AS dur_ingr_codes
    FROM drug_dur_ingrs
    GROUP BY item_seq
),
combo_required_partners AS (
    SELECT
        c.combo_key,
        c.base_ingr_code,
        c.target_ingr_code,
        ARRAY_AGG(DISTINCT p.code[1]::TEXT) AS required_partners
    FROM gold.v_dur_combo_bidirectional c
    CROSS JOIN LATERAL regexp_matches(COALESCE(c.base_mix_ingr, ''), '\[(D\d+)\]', 'g') AS p(code)
    WHERE COALESCE(c.base_mix_type, '') <> '단일'
      AND p.code[1] <> c.base_ingr_code
      AND EXISTS (
          SELECT 1
          FROM ingr_mcodes im
          WHERE im.dur_ingr_code = p.code[1]
      )
    GROUP BY c.combo_key, c.base_ingr_code, c.target_ingr_code
)
SELECT DISTINCT
    d.item_seq,
    d.item_name,
    c.combo_key,
    c.base_ingr_code,
    c.base_ingr_kor_name,
    c.target_ingr_code,
    c.target_ingr_kor_name,
    c.target_ingr_eng_name,
    c.target_class,
    c.prohibit_content,
    c.remark,
    c.notice_date
FROM drug_dur_ingrs d
JOIN drug_dur_ingr_sets ds
  ON ds.item_seq = d.item_seq
JOIN gold.v_dur_combo_bidirectional c
  ON c.base_ingr_code = d.dur_ingr_code
JOIN drug_mcode_counts mc
  ON mc.item_seq = d.item_seq
LEFT JOIN combo_required_partners cp
  ON cp.combo_key        = c.combo_key
 AND cp.base_ingr_code   = c.base_ingr_code
 AND cp.target_ingr_code = c.target_ingr_code
WHERE c.combo_key IS NOT NULL
  AND c.base_ingr_code IS NOT NULL
  AND c.target_ingr_code IS NOT NULL
  AND (
      c.base_mix_type = '단일'
      OR (
          mc.m_code_cnt >= 2
          AND (
              cp.required_partners IS NULL
              OR cp.required_partners <@ ds.dur_ingr_codes
          )
      )
  );

CREATE UNIQUE INDEX idx_gold_mv_drug_dur_combo_pk
    ON gold.mv_drug_dur_combo (item_seq, combo_key, base_ingr_code, target_ingr_code);
CREATE INDEX idx_gold_mv_drug_dur_combo_item
    ON gold.mv_drug_dur_combo (item_seq, notice_date DESC NULLS LAST);
CREATE INDEX idx_gold_mv_drug_dur_combo_base
    ON gold.mv_drug_dur_combo (base_ingr_code, item_seq);
CREATE INDEX idx_gold_mv_drug_dur_combo_target
    ON gold.mv_drug_dur_combo (target_ingr_code);

ANALYZE gold.mv_drug_dur_combo;

-- [2-3] gold.mv_dur_ingr_drugs : DUR 성분코드 ↔ 품목코드 역매핑 마트
CREATE MATERIALIZED VIEW gold.mv_dur_ingr_drugs AS
SELECT DISTINCT
       base_ingr_code AS dur_ingr_code,
       item_seq
FROM gold.mv_drug_dur_combo
WHERE base_ingr_code IS NOT NULL
  AND item_seq IS NOT NULL;

CREATE UNIQUE INDEX idx_gold_mv_dur_ingr_drugs_pk
    ON gold.mv_dur_ingr_drugs (dur_ingr_code, item_seq);
CREATE INDEX idx_gold_mv_dur_ingr_drugs_item
    ON gold.mv_dur_ingr_drugs (item_seq, dur_ingr_code);

ANALYZE gold.mv_dur_ingr_drugs;

-- [2-4] gold.mv_drug_flags : 품목별 요약 배지·카운트 마트
CREATE MATERIALIZED VIEW gold.mv_drug_flags AS
WITH recall_agg AS (
    SELECT item_seq,
           COUNT(*)::INTEGER AS recall_count,
           COALESCE(
               BOOL_OR(
                   (open_end_date IS NOT NULL AND open_end_date >= CURRENT_DATE)
                   OR (open_end_date IS NULL AND command_date >= (CURRENT_DATE - INTERVAL '1 year')::DATE)
               ),
               FALSE
           )                 AS has_active_recall,
           MAX(command_date) AS latest_recall_date
    FROM src.mfds_drug_recalls
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
    GROUP BY item_seq
),
organ_agg AS (
    SELECT item_seq,
           COALESCE(BOOL_OR(has_renal_info), FALSE)   AS has_renal_info,
           COALESCE(BOOL_OR(has_hepatic_info), FALSE) AS has_hepatic_info
    FROM core.drug_sections
    WHERE item_seq IS NOT NULL
    GROUP BY item_seq
),
ingr_agg AS (
    SELECT item_seq,
           COUNT(*) FILTER (WHERE role = 'MAIN')::INTEGER     AS parsed_main_ingr_count,
           COUNT(*) FILTER (WHERE role = 'ADDITIVE')::INTEGER AS additive_count
    FROM core.drug_ingredients
    WHERE item_seq IS NOT NULL
    GROUP BY item_seq
),
combo_agg AS (
    SELECT item_seq,
           COUNT(DISTINCT target_ingr_code)::INTEGER AS dur_combo_count
    FROM gold.mv_drug_dur_combo
    GROUP BY item_seq
),
disease_agg AS (
    SELECT item_seq,
           COUNT(*)::INTEGER AS disease_link_count
    FROM core.drug_disease_links
    WHERE item_seq IS NOT NULL
    GROUP BY item_seq
),
monograph_agg AS (
    SELECT item_seq,
           COUNT(*)::INTEGER AS monograph_count
    FROM core.drug_monograph_links
    WHERE item_seq IS NOT NULL
    GROUP BY item_seq
),
nedrug_enrich_1to1 AS (
    SELECT item_seq,
           COALESCE(is_rmp_target, FALSE)  AS is_rmp_target,
           COALESCE(has_html_table, FALSE) AS has_nedrug_html_table,
           (status = 'OK')                 AS has_nedrug_enrichment
    FROM src.nedrug_item_enrichment
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
),
nedrug_chg_agg AS (
    SELECT item_seq,
           COUNT(*)::INTEGER AS nedrug_change_count,
           MAX(change_date)  AS latest_nedrug_change_date
    FROM src.nedrug_change_history
    WHERE NOT is_deleted
      AND item_seq IS NOT NULL
    GROUP BY item_seq
)
SELECT m.item_seq,
       COALESCE(r.recall_count, 0)           AS recall_count,
       COALESCE(r.has_active_recall, FALSE)  AS has_active_recall,
       r.latest_recall_date,
       COALESCE(o.has_renal_info, FALSE)     AS has_renal_info,
       COALESCE(o.has_hepatic_info, FALSE)   AS has_hepatic_info,
       COALESCE(i.parsed_main_ingr_count, 0) AS parsed_main_ingr_count,
       COALESCE(i.additive_count, 0)         AS additive_count,
       COALESCE(c.dur_combo_count, 0)        AS dur_combo_count,
       COALESCE(d.disease_link_count, 0)     AS disease_link_count,
       COALESCE(mg.monograph_count, 0)           AS monograph_count,
       (COALESCE(mg.monograph_count, 0) > 0)     AS has_monograph,
       COALESCE(ne.is_rmp_target, FALSE)         AS is_rmp_target,
       COALESCE(ne.has_nedrug_html_table, FALSE) AS has_nedrug_html_table,
       COALESCE(ne.has_nedrug_enrichment, FALSE) AS has_nedrug_enrichment,
       COALESCE(nc.nedrug_change_count, 0)       AS nedrug_change_count,
       nc.latest_nedrug_change_date
FROM src.mfds_drugs m
LEFT JOIN recall_agg r     ON r.item_seq  = m.item_seq
LEFT JOIN organ_agg o      ON o.item_seq  = m.item_seq
LEFT JOIN ingr_agg i       ON i.item_seq  = m.item_seq
LEFT JOIN combo_agg c      ON c.item_seq  = m.item_seq
LEFT JOIN disease_agg d    ON d.item_seq  = m.item_seq
LEFT JOIN monograph_agg mg      ON mg.item_seq = m.item_seq
LEFT JOIN nedrug_enrich_1to1 ne ON ne.item_seq = m.item_seq
LEFT JOIN nedrug_chg_agg nc     ON nc.item_seq = m.item_seq
WHERE NOT m.is_deleted
  AND m.item_seq IS NOT NULL;

CREATE UNIQUE INDEX idx_gold_mv_drug_flags_pk
    ON gold.mv_drug_flags (item_seq);
CREATE INDEX idx_gold_mv_drug_flags_active_recall
    ON gold.mv_drug_flags (item_seq) WHERE has_active_recall;
CREATE INDEX idx_gold_mv_drug_flags_monograph
    ON gold.mv_drug_flags (item_seq) WHERE has_monograph;
CREATE INDEX idx_gold_mv_drug_flags_rmp
    ON gold.mv_drug_flags (item_seq) WHERE is_rmp_target;

ANALYZE gold.mv_drug_flags;

-- =============================================================================
-- [PART 3] FastAPI 서빙 뷰 (21종)
-- =============================================================================

-- [3-1] gold.v_drug_master : 검색·목록·필터용 통합 마스터 서빙 뷰
CREATE VIEW gold.v_drug_master AS
SELECT m.item_seq,
       m.item_name,
       m.item_eng_name,
       m.entp_name,
       m.entp_eng_name,
       m.etc_otc_name,
       m.cancel_status,
       m.is_active_permit,
       m.permit_date,
       m.cancel_date,
       m.change_date,
       m.is_rare_drug,
       m.appearance,
       m.package_unit,
       m.storage_method,
       m.validity_period,
       m.main_ingr_kor,
       m.main_ingr_eng,
       m.main_ingr_count,
       m.edi_code,
       m.pay_type,
       m.max_price,
       m.price_apply_date,
       m.hira_spec,
       m.hira_unit,
       m.subst_possible_type,
       m.edi_count,
       m.barcode_count,
       m.ingr_code,
       m.ingr_base_code,
       m.kfdc_class_no,
       m.meft_div_no,
       m.class_name,
       m.route,
       m.form_name,
       m.hira_ingr_summary,
       m.atc_code,
       m.atc_lvl4,
       m.atc_name,
       m.item_image,
       m.has_pill_ident,
       m.drug_shape,
       m.color_front,
       m.color_back,
       m.print_front,
       m.print_back,
       m.line_front,
       m.line_back,
       m.length_long,
       m.length_short,
       m.thickness,
       m.has_easy_guide,
       m.is_bioeq,
       m.is_comp_drug,
       m.consign_manufacturer,
       m.permit_kind_name,
       m.product_category,
       m.industry_type,
       m.new_drug_class,
       m.narcotic_kind,
       m.is_narcotic,
       m.is_new_drug,
       m.is_imported,
       m.has_pn_doc,
       m.dur_rule_count,
       m.dur_type_codes,
       m.dur_type_names,
       m.has_dur_pregnancy,
       m.has_dur_age,
       m.has_dur_elderly,
       m.has_dur_dosage,
       m.has_dur_duration,
       m.has_dur_efficacy_dup,
       m.has_dur_split,
       COALESCE(f.recall_count, 0)           AS recall_count,
       COALESCE(f.has_active_recall, FALSE)  AS has_active_recall,
       f.latest_recall_date,
       COALESCE(f.has_renal_info, FALSE)     AS has_renal_info,
       COALESCE(f.has_hepatic_info, FALSE)   AS has_hepatic_info,
       COALESCE(f.parsed_main_ingr_count, 0) AS parsed_main_ingr_count,
       COALESCE(f.additive_count, 0)         AS additive_count,
       COALESCE(f.dur_combo_count, 0)        AS dur_combo_count,
       COALESCE(f.disease_link_count, 0)     AS disease_link_count,
       COALESCE(f.monograph_count, 0)            AS monograph_count,
       COALESCE(f.has_monograph, FALSE)          AS has_monograph,
       m.latest_prod_year,
       m.latest_prod_amount,
       m.avg_3y_prod_amount,
       m.prod_year_count,
       m.prod_rank_score,
       COALESCE(f.is_rmp_target, FALSE)          AS is_rmp_target,
       COALESCE(f.has_nedrug_html_table, FALSE)  AS has_nedrug_html_table,
       COALESCE(f.has_nedrug_enrichment, FALSE)  AS has_nedrug_enrichment,
       COALESCE(f.nedrug_change_count, 0)        AS nedrug_change_count,
       f.latest_nedrug_change_date
FROM gold.mv_drug_master m
LEFT JOIN gold.mv_drug_flags f ON f.item_seq = m.item_seq;

-- [3-2] gold.v_drug_detail : 상세 페이지 1:1 종합 뷰 (LATERAL LIMIT 1 팬아웃 차단)
CREATE VIEW gold.v_drug_detail AS
SELECT vm.item_seq,
       vm.item_name,
       vm.item_eng_name,
       vm.entp_name,
       vm.entp_eng_name,
       d.entp_no,
       d.biz_reg_no,
       pl.permit_no,
       vm.etc_otc_name,
       vm.cancel_status,
       vm.is_active_permit,
       vm.permit_date,
       vm.cancel_date,
       vm.change_date,
       vm.is_rare_drug,
       vm.appearance,
       d.total_content,
       vm.package_unit,
       vm.storage_method,
       vm.validity_period,
       d.change_history,
       d.reexam_target,
       d.reexam_period,
       d.data_protect_start_date,
       d.data_protect_end_date,
       d.ee_doc_url,
       d.ud_doc_url,
       d.nb_doc_url,
       d.insert_file_url,
       vm.main_ingr_kor,
       vm.main_ingr_eng,
       vm.main_ingr_count,
       vm.edi_code,
       vm.pay_type,
       vm.max_price,
       vm.price_apply_date,
       vm.hira_spec,
       vm.hira_unit,
       vm.subst_possible_type,
       h.sell_expect_date,
       h.low_price_ess_type,
       h.low_price_ess_add_price,
       h.opt_compound_type,
       vm.edi_count,
       vm.barcode_count,
       vm.ingr_code,
       vm.ingr_base_code,
       vm.kfdc_class_no,
       vm.meft_div_no,
       vm.class_name,
       vm.route,
       vm.form_name,
       vm.hira_ingr_summary,
       vm.atc_code,
       vm.atc_lvl4,
       vm.atc_name,
       vm.item_image,
       pl.big_image_url,
       vm.has_pill_ident,
       vm.has_easy_guide,
       vm.is_bioeq,
       bioeq.notice_date AS bioeq_notice_date,
       vm.is_comp_drug,
       comp.comp_drug_type,
       comp.notice_date  AS comp_notice_date,
       vm.consign_manufacturer,
       vm.permit_kind_name,
       vm.product_category,
       vm.industry_type,
       vm.new_drug_class,
       vm.narcotic_kind,
       vm.is_narcotic,
       vm.is_new_drug,
       vm.is_imported,
       vm.has_pn_doc,
       vm.dur_rule_count,
       vm.dur_type_codes,
       vm.dur_type_names,
       vm.recall_count,
       vm.has_active_recall,
       vm.latest_recall_date,
       vm.has_renal_info,
       vm.has_hepatic_info,
       vm.parsed_main_ingr_count,
       vm.additive_count,
       vm.dur_combo_count,
       vm.disease_link_count,
       vm.monograph_count,
       vm.has_monograph,
       vm.latest_prod_year,
       vm.latest_prod_amount,
       vm.avg_3y_prod_amount,
       vm.prod_year_count,
       vm.prod_rank_score,
       vm.is_rmp_target,
       vm.has_nedrug_html_table,
       vm.has_nedrug_enrichment,
       vm.nedrug_change_count,
       vm.latest_nedrug_change_date,
       ne.rmp_summary,
       ne.unit_weight_text,
       ne.pack_detail_text,
       ne.eguide_video_url,
       ne.insert_pdf_url
FROM gold.v_drug_master vm
JOIN src.mfds_drugs d
  ON d.item_seq = vm.item_seq
 AND NOT d.is_deleted
LEFT JOIN LATERAL (
    SELECT pl0.permit_no, pl0.big_image_url
    FROM src.mfds_drug_prmsn_list pl0
    WHERE pl0.item_seq = vm.item_seq AND NOT pl0.is_deleted
    ORDER BY (NULLIF(BTRIM(pl0.big_image_url), '') IS NOT NULL) DESC,
             pl0.permit_no DESC NULLS LAST
    LIMIT 1
) pl ON TRUE
LEFT JOIN gold.v_hira_dgamt_latest h
  ON h.edi_code = vm.edi_code
LEFT JOIN LATERAL (
    SELECT b0.notice_date
    FROM src.mfds_drug_bioeq b0
    WHERE b0.item_seq = vm.item_seq AND NOT b0.is_deleted
    ORDER BY b0.notice_date DESC NULLS LAST
    LIMIT 1
) bioeq ON TRUE
LEFT JOIN LATERAL (
    SELECT c0.comp_drug_type, c0.notice_date
    FROM src.mfds_drug_comp c0
    WHERE c0.item_seq = vm.item_seq AND NOT c0.is_deleted
    ORDER BY c0.notice_date DESC NULLS LAST, c0.comp_drug_type ASC NULLS LAST
    LIMIT 1
) comp ON TRUE
LEFT JOIN src.nedrug_item_enrichment ne
  ON ne.item_seq = vm.item_seq
 AND NOT ne.is_deleted;

-- [3-3] gold.v_drug_easy_guide : 환자용 쉬운 복약안내 e약은요 전용 뷰
CREATE VIEW gold.v_drug_easy_guide AS
SELECT item_seq, item_name, entp_name,
       efficacy_text, usage_text, warning_text, precaution_text,
       interaction_text, side_effect_text, storage_text,
       image_url, open_date, update_date
FROM src.mfds_drug_guides
WHERE NOT is_deleted;

-- [3-4] gold.v_drug_ident : 낱알식별 · 분할선 · 각인 · 마크 전체 정보 뷰
CREATE VIEW gold.v_drug_ident AS
SELECT item_seq, appearance, image_url,
       print_front, print_back, drug_shape,
       color_front, color_back, line_front, line_back,
       length_long, length_short, thickness, dosage_form_name,
       class_no, class_name, etc_otc_name,
       mark_front_desc, mark_back_desc, mark_front_img_url, mark_back_img_url,
       mark_front_code, mark_back_code,
       permit_date, image_regist_date, change_date
FROM src.mfds_drug_idents
WHERE NOT is_deleted;

-- [3-5] gold.v_drug_main_ingrs : 식약처 공식 1:N 주성분·원료코드·함량 뷰
CREATE VIEW gold.v_drug_main_ingrs AS
SELECT mi.ingr_key, mi.item_seq, mi.total_amount_seq, mi.material_seq,
       mi.material_code, mi.material_name, mi.quantity, mi.unit_name,
       mi.main_ingr_eng, mi.active_content_note
FROM src.mfds_drug_main_ingrs mi
JOIN src.mfds_drugs d ON d.item_seq = mi.item_seq AND NOT d.is_deleted
WHERE NOT mi.is_deleted;

-- [3-6] gold.mv_drug_code_packages / v_drug_code_packages : 포장별 표준코드 · 바코드 · 급여·약가 마트/뷰
CREATE MATERIALIZED VIEW gold.mv_drug_code_packages AS
SELECT k.item_seq, k.kd_barcode, k.edi_code, k.std_name, k.pack_total_qty,
       k.max_price               AS kpis_max_price,
       k.pay_type_code           AS kpis_pay_type_code,
       h.pay_type                AS hira_pay_type,
       h.max_price               AS hira_max_price,
       h.spec                    AS hira_spec,
       h.unit                    AS hira_unit,
       h.subst_possible_type, h.sell_expect_date, h.low_price_ess_type,
       k.is_safety_otc, k.is_special_drug, k.apply_start_date, k.apply_end_date
FROM gold.v_kpis_latest_codes k
LEFT JOIN gold.v_hira_dgamt_latest h ON k.edi_code = h.edi_code;

CREATE UNIQUE INDEX idx_gold_mv_drug_code_packages_pk
    ON gold.mv_drug_code_packages (kd_barcode);
CREATE INDEX idx_gold_mv_drug_code_packages_item
    ON gold.mv_drug_code_packages (item_seq, apply_start_date DESC NULLS LAST);
CREATE INDEX idx_gold_mv_drug_code_packages_edi
    ON gold.mv_drug_code_packages (edi_code) WHERE edi_code IS NOT NULL;

ANALYZE gold.mv_drug_code_packages;

CREATE VIEW gold.v_drug_code_packages AS
SELECT item_seq, kd_barcode, edi_code, std_name, pack_total_qty,
       kpis_max_price, kpis_pay_type_code,
       hira_pay_type, hira_max_price, hira_spec, hira_unit,
       subst_possible_type, sell_expect_date, low_price_ess_type,
       is_safety_otc, is_special_drug, apply_start_date, apply_end_date
FROM gold.mv_drug_code_packages;

-- [3-7] gold.v_drug_price_history : 보험코드별 약가 · 급여 · 변경전후 코드 이력
CREATE VIEW gold.v_drug_price_history AS
SELECT DISTINCT
       k.item_seq, h.edi_code, h.apply_start_date, h.pay_type, h.max_price,
       h.spec, h.unit, h.etc_otc, h.subst_possible_type,
       h.prev_edi_code, h.next_edi_code,
       h.item_name AS hira_item_name,
       h.sell_expect_date, h.low_price_ess_type, h.low_price_ess_add_price
FROM src.kpis_standard_codes k
JOIN src.hira_dgamt h ON k.edi_code = h.edi_code AND NOT h.is_deleted
WHERE NOT k.is_deleted;

-- [3-8] gold.v_drug_dur_details : 품목 단위 DUR 7종 상세 규칙 뷰
CREATE VIEW gold.v_drug_dur_details AS
SELECT rule_key, item_seq, dur_type, type_name,
       ingr_code, ingr_name, ingr_eng_name,
       mix_type, mix_ingr, main_ingr, effect_group_name, series_name,
       prohibit_content, remark, permit_date, notice_date, change_date
FROM gold.v_dur_rules_all;

-- [3-9] gold.v_drug_dur_combo : 품목별 DUR 병용금기 성분 목록 뷰
CREATE VIEW gold.v_drug_dur_combo AS
SELECT item_seq, item_name, combo_key,
       base_ingr_code, base_ingr_kor_name,
       target_ingr_code, target_ingr_kor_name, target_ingr_eng_name, target_class,
       prohibit_content, remark, notice_date
FROM gold.mv_drug_dur_combo;

-- [3-10] gold.v_drug_dur_combo_drugs : 병용금기 상대 의약품 역매핑 뷰
CREATE VIEW gold.v_drug_dur_combo_drugs AS
SELECT DISTINCT
       c.item_seq         AS source_item_seq,
       d.item_seq         AS target_item_seq,
       m.item_name        AS target_item_name,
       m.entp_name        AS target_entp_name,
       m.etc_otc_name     AS target_etc_otc_name,
       m.edi_code         AS target_edi_code,
       m.pay_type         AS target_pay_type,
       m.max_price        AS target_max_price,
       m.item_image       AS target_item_image,
       c.base_ingr_code, c.base_ingr_kor_name,
       c.target_ingr_code, c.target_ingr_kor_name, c.target_ingr_eng_name,
       c.target_class, c.prohibit_content, c.notice_date
FROM gold.mv_drug_dur_combo c
JOIN gold.mv_dur_ingr_drugs d
  ON d.dur_ingr_code = c.target_ingr_code
 AND d.item_seq <> c.item_seq
JOIN gold.mv_drug_master m
  ON m.item_seq = d.item_seq
 AND m.is_active_permit;

-- [3-11] gold.v_drug_alternatives : 대체가능 의약품 4단계 상호배타 뷰 (정상 허가 품목)
CREATE VIEW gold.v_drug_alternatives AS
-- ① 동일 성분·함량·제형 (심평원 주성분코드 9자리 일치)
SELECT base.item_seq           AS source_item_seq,
       'SAME_INGR_EXACT'::TEXT AS alt_type,
       base.ingr_code::VARCHAR AS match_key,
       alt.item_seq            AS alt_item_seq,
       alt.item_name           AS alt_item_name,
       alt.entp_name           AS alt_entp_name,
       alt.etc_otc_name        AS alt_etc_otc_name,
       alt.edi_code            AS alt_edi_code,
       alt.pay_type            AS alt_pay_type,
       alt.max_price           AS alt_max_price,
       alt.ingr_code           AS alt_ingr_code,
       alt.atc_code            AS alt_atc_code,
       alt.item_image          AS alt_item_image,
       alt.is_bioeq            AS alt_is_bioeq,
       alt.is_comp_drug        AS alt_is_comp_drug,
       base.max_price          AS source_max_price,
       CASE WHEN base.max_price > 0 AND alt.max_price > 0 THEN alt.max_price - base.max_price END AS price_diff,
       alt.hira_ingr_summary   AS alt_hira_ingr_summary,
       alt.latest_prod_year    AS alt_latest_prod_year,
       alt.latest_prod_amount  AS alt_latest_prod_amount,
       alt.prod_rank_score     AS alt_prod_rank_score
FROM gold.mv_drug_master base
JOIN gold.mv_drug_master alt
  ON base.ingr_code IS NOT NULL
 AND alt.ingr_code = base.ingr_code
 AND alt.item_seq <> base.item_seq
 AND alt.is_active_permit

UNION ALL

-- ② 동일 성분·다른 함량/제형 (심평원 주성분 앞 4자리 일치, ① 제외)
SELECT base.item_seq                AS source_item_seq,
       'SAME_INGR_BASE'::TEXT       AS alt_type,
       base.ingr_base_code::VARCHAR AS match_key,
       alt.item_seq                 AS alt_item_seq,
       alt.item_name                AS alt_item_name,
       alt.entp_name                AS alt_entp_name,
       alt.etc_otc_name             AS alt_etc_otc_name,
       alt.edi_code                 AS alt_edi_code,
       alt.pay_type                 AS alt_pay_type,
       alt.max_price                AS alt_max_price,
       alt.ingr_code                AS alt_ingr_code,
       alt.atc_code                 AS alt_atc_code,
       alt.item_image               AS alt_item_image,
       alt.is_bioeq                 AS alt_is_bioeq,
       alt.is_comp_drug             AS alt_is_comp_drug,
       base.max_price               AS source_max_price,
       CASE WHEN base.max_price > 0 AND alt.max_price > 0 THEN alt.max_price - base.max_price END AS price_diff,
       alt.hira_ingr_summary        AS alt_hira_ingr_summary,
       alt.latest_prod_year    AS alt_latest_prod_year,
       alt.latest_prod_amount  AS alt_latest_prod_amount,
       alt.prod_rank_score     AS alt_prod_rank_score
FROM gold.mv_drug_master base
JOIN gold.mv_drug_master alt
  ON base.ingr_base_code IS NOT NULL
 AND alt.ingr_base_code = base.ingr_base_code
 AND (base.ingr_code IS NULL OR alt.ingr_code IS NULL OR alt.ingr_code <> base.ingr_code)
 AND alt.item_seq <> base.item_seq
 AND alt.is_active_permit

UNION ALL

-- ③ 동일 화학물질군 (WHO ATC 7자리 일치, ①·② 제외)
SELECT base.item_seq          AS source_item_seq,
       'SAME_INGR_ATC7'::TEXT AS alt_type,
       base.atc_code::VARCHAR AS match_key,
       alt.item_seq           AS alt_item_seq,
       alt.item_name          AS alt_item_name,
       alt.entp_name          AS alt_entp_name,
       alt.etc_otc_name       AS alt_etc_otc_name,
       alt.edi_code           AS alt_edi_code,
       alt.pay_type           AS alt_pay_type,
       alt.max_price          AS alt_max_price,
       alt.ingr_code          AS alt_ingr_code,
       alt.atc_code           AS alt_atc_code,
       alt.item_image         AS alt_item_image,
       alt.is_bioeq           AS alt_is_bioeq,
       alt.is_comp_drug       AS alt_is_comp_drug,
       base.max_price         AS source_max_price,
       CASE WHEN base.max_price > 0 AND alt.max_price > 0 THEN alt.max_price - base.max_price END AS price_diff,
       alt.hira_ingr_summary  AS alt_hira_ingr_summary,
       alt.latest_prod_year    AS alt_latest_prod_year,
       alt.latest_prod_amount  AS alt_latest_prod_amount,
       alt.prod_rank_score     AS alt_prod_rank_score
FROM gold.mv_drug_master base
JOIN gold.mv_drug_master alt
  ON base.atc_code IS NOT NULL
 AND LENGTH(BTRIM(base.atc_code)) = 7
 AND alt.atc_code = base.atc_code
 AND (base.ingr_code IS NULL OR alt.ingr_code IS NULL OR alt.ingr_code <> base.ingr_code)
 AND (base.ingr_base_code IS NULL OR alt.ingr_base_code IS NULL OR alt.ingr_base_code <> base.ingr_base_code)
 AND alt.item_seq <> base.item_seq
 AND alt.is_active_permit

UNION ALL

-- ④ 동일 약효군·다른 성분 (WHO ATC 5자리 일치, ①·②·③ 제외)
SELECT base.item_seq              AS source_item_seq,
       'SAME_EFFICACY_ATC4'::TEXT AS alt_type,
       base.atc_lvl4::VARCHAR     AS match_key,
       alt.item_seq               AS alt_item_seq,
       alt.item_name              AS alt_item_name,
       alt.entp_name              AS alt_entp_name,
       alt.etc_otc_name           AS alt_etc_otc_name,
       alt.edi_code               AS alt_edi_code,
       alt.pay_type               AS alt_pay_type,
       alt.max_price              AS alt_max_price,
       alt.ingr_code              AS alt_ingr_code,
       alt.atc_code               AS alt_atc_code,
       alt.item_image             AS alt_item_image,
       alt.is_bioeq               AS alt_is_bioeq,
       alt.is_comp_drug           AS alt_is_comp_drug,
       base.max_price              AS source_max_price,
       CASE WHEN base.max_price > 0 AND alt.max_price > 0 THEN alt.max_price - base.max_price END AS price_diff,
       alt.hira_ingr_summary      AS alt_hira_ingr_summary,
       alt.latest_prod_year    AS alt_latest_prod_year,
       alt.latest_prod_amount  AS alt_latest_prod_amount,
       alt.prod_rank_score     AS alt_prod_rank_score
FROM gold.mv_drug_master base
JOIN gold.mv_drug_master alt
  ON base.atc_lvl4 IS NOT NULL
 AND LENGTH(base.atc_lvl4) = 5
 AND alt.atc_lvl4 = base.atc_lvl4
 AND NOT (
     base.atc_code IS NOT NULL
     AND LENGTH(BTRIM(base.atc_code)) = 7
     AND alt.atc_code = base.atc_code
 )
 AND (base.ingr_code IS NULL OR alt.ingr_code IS NULL OR alt.ingr_code <> base.ingr_code)
 AND (base.ingr_base_code IS NULL OR alt.ingr_base_code IS NULL OR alt.ingr_base_code <> base.ingr_base_code)
 AND alt.item_seq <> base.item_seq
 AND alt.is_active_permit;

-- [3-12] gold.v_drug_recalls : 회수·판매중지 이력 및 실시간 활성 회수 판정 뷰
CREATE VIEW gold.v_drug_recalls AS
SELECT recall_key, item_seq, item_name, entp_name, recall_reason, lot_no,
       manufacture_date_raw, shelf_life_raw, package_unit,
       command_date, open_end_date,
       COALESCE(
           (open_end_date IS NOT NULL AND open_end_date >= CURRENT_DATE)
           OR (open_end_date IS NULL AND command_date >= (CURRENT_DATE - INTERVAL '1 year')::DATE),
           FALSE
       ) AS is_active,
       remark
FROM src.mfds_drug_recalls
WHERE NOT is_deleted
  AND item_seq IS NOT NULL;

-- [3-13] gold.v_drug_sections : 허가사항 구조화 섹션 뷰
CREATE VIEW gold.v_drug_sections AS
SELECT item_seq, doc_type, section_seq, section_code, section_group, section_title, content,
       COALESCE(has_renal_info, FALSE)   AS has_renal_info,
       COALESCE(has_hepatic_info, FALSE) AS has_hepatic_info
FROM core.drug_sections;

-- [3-14] gold.v_drug_organ_dosing : 신장애·간장애 약용량 및 주의 발췌 전용 뷰
CREATE VIEW gold.v_drug_organ_dosing AS
SELECT item_seq, doc_type, section_seq, section_code, section_title,
       COALESCE(has_renal_info, FALSE)   AS has_renal_info,
       renal_snippet,
       COALESCE(has_hepatic_info, FALSE) AS has_hepatic_info,
       hepatic_snippet
FROM core.drug_sections
WHERE COALESCE(has_renal_info, FALSE)
   OR COALESCE(has_hepatic_info, FALSE);

-- [3-15] gold.v_drug_ingredients : 주성분·첨가제 정규화 파싱 뷰
CREATE VIEW gold.v_drug_ingredients AS
SELECT item_seq, role, raw_code, ingr_name, display_order
FROM core.drug_ingredients;

-- [3-16] gold.v_drug_materials : 원료약품 및 분량 표 뷰
CREATE VIEW gold.v_drug_materials AS
SELECT item_seq, seq_no, total_qty, ingr_name, amount, unit, standard, ingr_info
FROM core.drug_materials;

-- [3-17] gold.v_drug_diseases : 허가 효능효과 기반 연관 상병코드(KCD) 뷰
CREATE VIEW gold.v_drug_diseases AS
SELECT l.item_seq, l.disease_code, d.disease_cat3, d.disease_kor_name, d.disease_eng_name,
       l.matched_term, l.match_source, l.match_score,
       d.complete_flag, d.main_disease_flag, d.infect_type
FROM core.drug_disease_links l
JOIN src.hira_disease_master d
  ON d.disease_code = l.disease_code
 AND NOT d.is_deleted;

-- [3-18] gold.v_drug_monographs : 품목별 해외 FDA 모노그래프 + 국문 요약 뷰
CREATE VIEW gold.v_drug_monographs AS
SELECT l.item_seq, l.display_order, l.raw_ingr_norm,
       m.monograph_key, m.unii, m.rxcui, m.canonical_name, m.synonyms,
       m.pharm_class_epc, m.pharm_class_moa, m.pharm_class_cs,
       m.fda_set_id, m.fda_effective_date, m.fda_product_type,
       m.fda_brand_name, m.fda_generic_name, m.fda_route,
       m.is_single_ingredient_label, m.section_score,
       m.boxed_warning, m.description, m.indications_and_usage,
       m.dosage_and_administration, m.contraindications, m.warnings_and_cautions,
       m.adverse_reactions, m.drug_interactions, m.use_in_specific_populations,
       m.pregnancy, m.pediatric_use, m.geriatric_use, m.overdosage,
       m.clinical_pharmacology, m.mechanism_of_action, m.pharmacodynamics,
       m.pharmacokinetics, m.nonclinical_toxicology, m.clinical_studies,
       m.recent_major_changes,
       s.summary_kor,
       s.model_name AS summary_model_name
FROM core.drug_monograph_links l
JOIN src.ext_ingr_monographs m
  ON m.monograph_key = l.monograph_key
 AND NOT m.is_deleted
LEFT JOIN LATERAL (
    SELECT s0.summary_kor, s0.model_name
    FROM core.ingr_monograph_summaries s0
    WHERE s0.monograph_key = m.monograph_key
    ORDER BY (s0.summary_kor IS NOT NULL
              AND s0.summary_kor <> '{}'::jsonb
              AND s0.summary_kor <> 'null'::jsonb) DESC,
             s0.model_name DESC NULLS LAST
    LIMIT 1
) s ON TRUE;


-- [3-19] gold.v_drug_nedrug_docs : 의약품안전나라 살균 허가원문 HTML(표 보존) 뷰
CREATE VIEW gold.v_drug_nedrug_docs AS
SELECT item_seq,
       ee_html,
       ud_html,
       nb_html,
       COALESCE(has_html_table, FALSE) AS has_html_table,
       unit_weight_text,
       pack_detail_text,
       eguide_video_url,
       insert_pdf_url,
       source_url,
       last_checked_at
FROM src.nedrug_item_enrichment
WHERE NOT is_deleted
  AND status = 'OK';

-- [3-20] gold.v_drug_production : 연도별 완제의약품 생산실적 시계열 뷰 (단위: 천원)
CREATE VIEW gold.v_drug_production AS
SELECT item_seq,
       prod_year,
       prod_amount_thousand,
       source_channel
FROM src.nedrug_production_records
WHERE NOT is_deleted
  AND item_seq IS NOT NULL;

-- [3-21] gold.v_drug_change_history : 품목별·문서별 허가 변경이력 타임라인 뷰
CREATE VIEW gold.v_drug_change_history AS
SELECT change_key,
       item_seq,
       doc_scope,
       change_date,
       change_date_raw,
       change_type,
       change_summary,
       detail_url
FROM src.nedrug_change_history
WHERE NOT is_deleted
  AND item_seq IS NOT NULL;


-- [3-22] gold.v_atc_hierarchy : WHO ATC 1~5단계 통합 계층 조회 뷰 (1~4단계 RxClass + 5단계 HIRA 우선 / Wikidata 폴백)
CREATE OR REPLACE VIEW gold.v_atc_hierarchy AS
SELECT
    atc_code::VARCHAR(20) AS atc_code,
    atc_level,
    parent_code::VARCHAR(20) AS parent_code,
    atc_name_en,
    atc_name_ko,
    source_system
FROM src.ext_atc_classes
WHERE NOT is_deleted
  AND atc_level BETWEEN 1 AND 4

UNION ALL

SELECT
    lvl5.atc_code,
    5::SMALLINT AS atc_level,
    lvl5.parent_code,
    lvl5.atc_name_en,
    NULL::TEXT AS atc_name_ko,
    'HIRA_ATC'::VARCHAR(30) AS source_system
FROM (
    SELECT DISTINCT ON (atc_code)
        atc_code,
        atc_lvl4::VARCHAR(20) AS parent_code,
        atc_name AS atc_name_en
    FROM src.hira_atc_master
    WHERE NOT is_deleted
      AND LENGTH(atc_code) = 7
      AND atc_name IS NOT NULL
      AND BTRIM(atc_name) <> ''
    ORDER BY atc_code, edi_code
) AS lvl5

UNION ALL

SELECT
    e.atc_code::VARCHAR(20) AS atc_code,
    5::SMALLINT AS atc_level,
    e.parent_code::VARCHAR(20) AS parent_code,
    e.atc_name_en,
    e.atc_name_ko,
    e.source_system
FROM src.ext_atc_classes e
WHERE NOT e.is_deleted
  AND e.atc_level = 5
  AND NOT EXISTS (
      SELECT 1
      FROM src.hira_atc_master h
      WHERE NOT h.is_deleted
        AND LENGTH(h.atc_code) = 7
        AND h.atc_name IS NOT NULL
        AND BTRIM(h.atc_name) <> ''
        AND h.atc_code = e.atc_code
  );

COMMIT;
