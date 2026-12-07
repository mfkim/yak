-- 드러그인포 통합 조회 마트(Materialized View) & 고속 뷰 6종

-- 기존 객체 정리 (재실행 멱등성 보장)
DROP VIEW IF EXISTS v_drug_alternatives CASCADE;
DROP VIEW IF EXISTS v_drug_dur_combo CASCADE;
DROP VIEW IF EXISTS v_drug_dur_details CASCADE;
DROP VIEW IF EXISTS v_drug_price_history CASCADE;
DROP VIEW IF EXISTS v_drug_code_packages CASCADE;
DROP VIEW IF EXISTS v_drug_master CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mv_drug_dur_combo CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mv_drug_master CASCADE;
DROP VIEW IF EXISTS v_dur_combo_bidirectional CASCADE;

-- ============================================================================
-- 0. 기본 테이블 조회 성능 인덱스
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_kpis_item_seq ON kpis_standard_codes (item_seq);
CREATE INDEX IF NOT EXISTS idx_kpis_edi_code ON kpis_standard_codes (edi_code);
CREATE INDEX IF NOT EXISTS idx_mfds_drugs_atc ON mfds_drugs (atc_code);
CREATE INDEX IF NOT EXISTS idx_mfds_drugs_cancel ON mfds_drugs (cancel_name);

-- ============================================================================
-- 1. 품목 통합 마스터 마트 (1행 = 1품목 item_seq, 42,693행)
--    - 해시 조인으로 일괄 생성 후 인덱스 부여 (ETL 갱신 시 REFRESH만 수행)
-- ============================================================================
CREATE MATERIALIZED VIEW mv_drug_master AS
WITH kpis_edi_summary AS (SELECT item_seq,
                                 edi_code,
                                 BOOL_OR(COALESCE(apply_end_date >= CURRENT_DATE, FALSE)) AS is_active,
                                 MAX(apply_start_date)                                    AS latest_kpis_date
                          FROM kpis_standard_codes
                          WHERE item_seq IS NOT NULL
                            AND edi_code IS NOT NULL
                          GROUP BY item_seq, edi_code),
     rep_edi AS (SELECT DISTINCT ON (ke.item_seq) ke.item_seq,
                                                  ke.edi_code,
                                                  h.ingr_code,
                                                  h.meft_div_no,
                                                  h.route,
                                                  h.spec,
                                                  h.unit,
                                                  h.max_price,
                                                  h.pay_type,
                                                  h.sbst_psbl_type,
                                                  h.apply_start_date AS price_apply_date
                 FROM kpis_edi_summary ke
                          LEFT JOIN v_hira_dgamt_latest h ON ke.edi_code = h.edi_code
                 ORDER BY ke.item_seq,
                          ke.is_active DESC,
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
                          ke.edi_code),
     pkg_cnt AS (SELECT item_seq,
                        COUNT(DISTINCT edi_code)   AS edi_count,
                        COUNT(DISTINCT kd_barcode) AS barcode_count
                 FROM kpis_standard_codes
                 WHERE item_seq IS NOT NULL
                 GROUP BY item_seq),
     ingr_agg AS (SELECT ingr_code,
                         MIN(ingr_base_code) AS ingr_base_code,
                         MIN(div_name)       AS div_name,
                         MIN(route)          AS ingr_route,
                         MIN(form_name)      AS form_name,
                         STRING_AGG(
                                 TRIM(CONCAT_WS(' ', ingr_name, NULLIF(CONCAT(iqty_txt, unit), ''))),
                                 ' + '
                                 ORDER BY ingr_name
                         )                   AS hira_ingr_summary
                  FROM hira_ingr_master
                  GROUP BY ingr_code),
     atc_by_edi AS (SELECT DISTINCT ON (edi_code) edi_code,
                                                  atc_code,
                                                  atc_name
                    FROM hira_atc_master
                    ORDER BY edi_code, atc_code),
     atc_dict AS (SELECT DISTINCT ON (atc_code) atc_code,
                                                atc_name
                  FROM hira_atc_master
                  WHERE atc_name IS NOT NULL
                  ORDER BY atc_code),
     bioeq_agg AS (SELECT item_seq,
                          BOOL_OR(bioeq_type = 'BIOEQ')                   AS is_bioeq,
                          BOOL_OR(bioeq_type = 'COMP')                    AS is_comp_drug,
                          STRING_AGG(bioeq_type, ',' ORDER BY bioeq_type) AS bioeq_badges
                   FROM mfds_drug_bioeq
                   GROUP BY item_seq),
     dur_agg AS (SELECT item_seq,
                        COUNT(*)                                                AS dur_rule_count,
                        STRING_AGG(DISTINCT type_name, ', ' ORDER BY type_name) AS dur_types,
                        BOOL_OR(dur_type = 'pregnancy')                         AS has_dur_pregnancy,
                        BOOL_OR(dur_type = 'age')                               AS has_dur_age,
                        BOOL_OR(dur_type = 'elderly')                           AS has_dur_elderly,
                        BOOL_OR(dur_type = 'dosage')                            AS has_dur_dosage,
                        BOOL_OR(dur_type = 'duration')                          AS has_dur_duration,
                        BOOL_OR(dur_type = 'efficacy_dup')                      AS has_dur_efficacy_dup,
                        BOOL_OR(dur_type = 'split')                             AS has_dur_split
                 FROM mfds_dur_rules
                 GROUP BY item_seq)
SELECT m.item_seq,
       m.item_name,
       m.item_eng_name,
       m.entp_name,
       m.entp_eng_name,
       m.etc_otc_code,
       m.cancel_name,
       m.item_permit_date,
       m.cancel_date,
       m.change_date,
       m.rare_drug_yn,
       m.chart,
       m.pack_unit,
       m.storage_method,
       m.valid_term,
       m.main_item_ingr,
       m.main_ingr_eng,

       -- 대표 보험코드 & 심평원 최신 약가/급여
       rep.edi_code,
       rep.pay_type,
       rep.max_price,
       rep.price_apply_date,
       rep.spec                                        AS hira_spec,
       rep.unit                                        AS hira_unit,
       rep.sbst_psbl_type,
       COALESCE(pkg.edi_count, 0)                      AS edi_count,
       COALESCE(pkg.barcode_count, 0)                  AS barcode_count,

       -- 심평원 주성분·약효분류
       rep.ingr_code,
       ingr.ingr_base_code,
       COALESCE(rep.meft_div_no, ident.class_no)       AS class_no,
       COALESCE(ingr.div_name, ident.class_name)       AS class_name,
       COALESCE(rep.route, ingr.ingr_route)            AS route,
       COALESCE(ingr.form_name, ident.form_code_name)  AS form_name,
       ingr.hira_ingr_summary,

       -- WHO ATC 코드 (심평원 매핑 우선, 미매핑 일반약·신규약은 식약처 허가코드 보완)
       COALESCE(atc_edi.atc_code, m.atc_code)          AS atc_code,
       LEFT(COALESCE(atc_edi.atc_code, m.atc_code), 5) AS atc_lvl4,
       COALESCE(atc_edi.atc_name, atc_d.atc_name)      AS atc_name,

       -- 낱알식별 (낱알식별 이미지 우선, 연고·시럽 등은 e약은요 이미지 보완)
       COALESCE(ident.item_image, guide.item_image)    AS item_image,
       ident.drug_shape,
       ident.color_class1,
       ident.color_class2,
       ident.print_front,
       ident.print_back,
       ident.line_front,
       ident.line_back,
       ident.leng_long,
       ident.leng_short,
       ident.thick,

       -- e약은요 복약안내 보유 여부
       (guide.item_seq IS NOT NULL)                    AS has_easy_guide,

       -- 생동성인정 / 대조약 배지
       COALESCE(bioeq.is_bioeq, FALSE)                 AS is_bioeq,
       COALESCE(bioeq.is_comp_drug, FALSE)             AS is_comp_drug,
       bioeq.bioeq_badges,

       -- 품목 DUR 7종 요약
       COALESCE(dur.dur_rule_count, 0)                 AS dur_rule_count,
       dur.dur_types,
       COALESCE(dur.has_dur_pregnancy, FALSE)          AS has_dur_pregnancy,
       COALESCE(dur.has_dur_age, FALSE)                AS has_dur_age,
       COALESCE(dur.has_dur_elderly, FALSE)            AS has_dur_elderly,
       COALESCE(dur.has_dur_dosage, FALSE)             AS has_dur_dosage,
       COALESCE(dur.has_dur_duration, FALSE)           AS has_dur_duration,
       COALESCE(dur.has_dur_efficacy_dup, FALSE)       AS has_dur_efficacy_dup,
       COALESCE(dur.has_dur_split, FALSE)              AS has_dur_split
FROM mfds_drugs m
         LEFT JOIN rep_edi rep ON rep.item_seq = m.item_seq
         LEFT JOIN pkg_cnt pkg ON pkg.item_seq = m.item_seq
         LEFT JOIN ingr_agg ingr ON ingr.ingr_code = rep.ingr_code
         LEFT JOIN atc_by_edi atc_edi ON atc_edi.edi_code = rep.edi_code
         LEFT JOIN atc_dict atc_d ON atc_d.atc_code = COALESCE(atc_edi.atc_code, m.atc_code)
         LEFT JOIN mfds_drug_idents ident ON ident.item_seq = m.item_seq
         LEFT JOIN mfds_drug_guides guide ON guide.item_seq = m.item_seq
         LEFT JOIN bioeq_agg bioeq ON bioeq.item_seq = m.item_seq
         LEFT JOIN dur_agg dur ON dur.item_seq = m.item_seq;

CREATE UNIQUE INDEX idx_mv_drug_master_pk ON mv_drug_master (item_seq);
CREATE INDEX idx_mv_drug_master_edi ON mv_drug_master (edi_code);
CREATE INDEX idx_mv_drug_master_ingr ON mv_drug_master (ingr_code);
CREATE INDEX idx_mv_drug_master_atc ON mv_drug_master (atc_code);
CREATE INDEX idx_mv_drug_master_atc_lvl4 ON mv_drug_master (atc_lvl4);
CREATE INDEX idx_mv_drug_master_cancel ON mv_drug_master (cancel_name);

CREATE OR REPLACE VIEW v_drug_master AS
SELECT *
FROM mv_drug_master;

-- ============================================================================
-- 2. 코드정보 (포장별 표준코드 · 바코드 · 대표코드 목록)
-- ============================================================================
CREATE OR REPLACE VIEW v_drug_code_packages AS
SELECT k.item_seq,
       k.kd_barcode,
       k.edi_code,
       k.std_name,
       k.pack_total_qty,
       k.max_price     AS kpis_max_price,
       k.pay_type_code AS kpis_pay_type_code,
       h.pay_type      AS hira_pay_type,
       h.max_price     AS hira_max_price,
       h.spec          AS hira_spec,
       h.unit          AS hira_unit,
       h.sbst_psbl_type,
       k.is_safety_otc,
       k.is_special_drug,
       k.apply_start_date,
       k.apply_end_date
FROM v_kpis_latest_codes k
         LEFT JOIN v_hira_dgamt_latest h ON k.edi_code = h.edi_code;

-- ============================================================================
-- 3. 코드정보 (보험코드별 약가 · 급여 · 변경전후 코드 이력)
-- ============================================================================
CREATE OR REPLACE VIEW v_drug_price_history AS
SELECT DISTINCT k.item_seq,
                h.edi_code,
                h.apply_start_date,
                h.pay_type,
                h.max_price,
                h.spec,
                h.unit,
                h.etc_otc,
                h.sbst_psbl_type,
                h.prev_edi_code,
                h.next_edi_code,
                h.item_name AS hira_item_name
FROM kpis_standard_codes k
         JOIN hira_dgamt h ON k.edi_code = h.edi_code
WHERE k.item_seq IS NOT NULL
  AND k.edi_code IS NOT NULL;

-- ============================================================================
-- 4. DUR정보 (품목 단위 7종 상세 규칙)
-- ============================================================================
CREATE OR REPLACE VIEW v_drug_dur_details AS
SELECT item_seq,
       dur_type,
       type_name,
       ingr_code,
       ingr_name,
       ingr_eng_name,
       effect_name,
       sers_name,
       prohbt_content,
       remark,
       notification_date,
       change_date
FROM mfds_dur_rules;

-- ============================================================================
-- 5. DUR 병용금기 (양방향 성분 뷰 + 품목 직결 Materialized View)
--    - [Mxxxxxx] 원료코드를 추출해 정확 일치(=) 해시 조인으로 사전 매핑
-- ============================================================================
CREATE OR REPLACE VIEW v_dur_combo_bidirectional AS
SELECT combo_key,
       ingr_code             AS base_ingr_code,
       ingr_kor_name         AS base_ingr_kor_name,
       ingr_eng_name         AS base_ingr_eng_name,
       ori                   AS base_ori,
       ingr_class            AS base_class,
       mixture_ingr_code     AS target_ingr_code,
       mixture_ingr_kor_name AS target_ingr_kor_name,
       mixture_ingr_eng_name AS target_ingr_eng_name,
       mixture_ori           AS target_ori,
       mixture_class         AS target_class,
       prohbt_content,
       remark,
       notification_date
FROM mfds_dur_ingr_combo
WHERE del_yn = '정상'
UNION ALL
SELECT combo_key,
       mixture_ingr_code     AS base_ingr_code,
       mixture_ingr_kor_name AS base_ingr_kor_name,
       mixture_ingr_eng_name AS base_ingr_eng_name,
       mixture_ori           AS base_ori,
       mixture_class         AS base_class,
       ingr_code             AS target_ingr_code,
       ingr_kor_name         AS target_ingr_kor_name,
       ingr_eng_name         AS target_ingr_eng_name,
       ori                   AS target_ori,
       ingr_class            AS target_class,
       prohbt_content,
       remark,
       notification_date
FROM mfds_dur_ingr_combo
WHERE del_yn = '정상'
  AND ingr_code <> mixture_ingr_code;

CREATE MATERIALIZED VIEW mv_drug_dur_combo AS
WITH combo_mcodes AS (SELECT DISTINCT mat.m_code[1] AS base_m_code,
                                      c.base_ingr_code,
                                      c.base_ingr_kor_name,
                                      c.target_ingr_code,
                                      c.target_ingr_kor_name,
                                      c.target_ingr_eng_name,
                                      c.target_class,
                                      c.prohbt_content,
                                      c.remark,
                                      c.notification_date
                      FROM v_dur_combo_bidirectional c
                               CROSS JOIN LATERAL regexp_matches(COALESCE(c.base_ori, ''), '\[(M\d+)\]', 'g') AS mat(m_code)),
     drug_mcodes AS (SELECT DISTINCT m.item_seq,
                                     m.item_name,
                                     mat.m_code[1] AS m_code
                     FROM mfds_drugs m
                              CROSS JOIN LATERAL regexp_matches(COALESCE(m.main_item_ingr, ''), '\[(M\d+)\]', 'g') AS mat(m_code))
SELECT DISTINCT d.item_seq,
                d.item_name,
                c.base_ingr_code,
                c.base_ingr_kor_name,
                c.target_ingr_code,
                c.target_ingr_kor_name,
                c.target_ingr_eng_name,
                c.target_class,
                c.prohbt_content,
                c.remark,
                c.notification_date
FROM drug_mcodes d
         JOIN combo_mcodes c ON d.m_code = c.base_m_code;

CREATE INDEX idx_mv_drug_dur_combo_item ON mv_drug_dur_combo (item_seq, notification_date DESC);

CREATE OR REPLACE VIEW v_drug_dur_combo AS
SELECT *
FROM mv_drug_dur_combo;

-- ============================================================================
-- 6. 대체가능 의약품 뷰 (mv_drug_master 인덱스 자기조인 — 밀리초 단위 응답)
--    - alt_type:
--        'SAME_INGR_EXACT'    : 심평원 주성분코드 9자리 일치 (동일성분·함량·제형)
--        'SAME_INGR_ATC7'     : WHO ATC 7자리 일치 (비급여·일반약 포함 동일성분)
--        'SAME_EFFICACY_ATC4' : WHO ATC 4단계(5자리) 일치, 다른 성분 (동일약효군)
-- ============================================================================
CREATE OR REPLACE VIEW v_drug_alternatives AS
SELECT src.item_seq            AS source_item_seq,
       'SAME_INGR_EXACT'::TEXT AS alt_type,
       src.ingr_code           AS match_key,
       tgt.item_seq            AS alt_item_seq,
       tgt.item_name           AS alt_item_name,
       tgt.entp_name           AS alt_entp_name,
       tgt.etc_otc_code        AS alt_etc_otc,
       tgt.edi_code            AS alt_edi_code,
       tgt.pay_type            AS alt_pay_type,
       tgt.max_price           AS alt_max_price,
       tgt.ingr_code           AS alt_ingr_code,
       tgt.atc_code            AS alt_atc_code,
       tgt.item_image          AS alt_item_image,
       tgt.is_bioeq            AS alt_is_bioeq,
       tgt.is_comp_drug        AS alt_is_comp_drug,
       tgt.bioeq_badges        AS alt_bioeq_badges
FROM mv_drug_master src
         JOIN mv_drug_master tgt
              ON tgt.ingr_code = src.ingr_code
                  AND tgt.item_seq <> src.item_seq
WHERE src.ingr_code IS NOT NULL
  AND tgt.cancel_name = '정상'

UNION ALL

SELECT src.item_seq           AS source_item_seq,
       'SAME_INGR_ATC7'::TEXT AS alt_type,
       src.atc_code           AS match_key,
       tgt.item_seq           AS alt_item_seq,
       tgt.item_name          AS alt_item_name,
       tgt.entp_name          AS alt_entp_name,
       tgt.etc_otc_code       AS alt_etc_otc,
       tgt.edi_code           AS alt_edi_code,
       tgt.pay_type           AS alt_pay_type,
       tgt.max_price          AS alt_max_price,
       tgt.ingr_code          AS alt_ingr_code,
       tgt.atc_code           AS alt_atc_code,
       tgt.item_image         AS alt_item_image,
       tgt.is_bioeq           AS alt_is_bioeq,
       tgt.is_comp_drug       AS alt_is_comp_drug,
       tgt.bioeq_badges       AS alt_bioeq_badges
FROM mv_drug_master src
         JOIN mv_drug_master tgt
              ON tgt.atc_code = src.atc_code
                  AND tgt.item_seq <> src.item_seq
WHERE LENGTH(src.atc_code) = 7
  AND tgt.cancel_name = '정상'

UNION ALL

SELECT src.item_seq               AS source_item_seq,
       'SAME_EFFICACY_ATC4'::TEXT AS alt_type,
       src.atc_lvl4               AS match_key,
       tgt.item_seq               AS alt_item_seq,
       tgt.item_name              AS alt_item_name,
       tgt.entp_name              AS alt_entp_name,
       tgt.etc_otc_code           AS alt_etc_otc,
       tgt.edi_code               AS alt_edi_code,
       tgt.pay_type               AS alt_pay_type,
       tgt.max_price              AS alt_max_price,
       tgt.ingr_code              AS alt_ingr_code,
       tgt.atc_code               AS alt_atc_code,
       tgt.item_image             AS alt_item_image,
       tgt.is_bioeq               AS alt_is_bioeq,
       tgt.is_comp_drug           AS alt_is_comp_drug,
       tgt.bioeq_badges           AS alt_bioeq_badges
FROM mv_drug_master src
         JOIN mv_drug_master tgt
              ON tgt.atc_lvl4 = src.atc_lvl4
                  AND COALESCE(tgt.atc_code, '') <> COALESCE(src.atc_code, '')
                  AND tgt.item_seq <> src.item_seq
WHERE LENGTH(src.atc_lvl4) = 5
  AND tgt.cancel_name = '정상';

-- 통계 갱신 (쿼리 플래너가 인덱스를 즉시 선택하도록)
ANALYZE mv_drug_master;
ANALYZE mv_drug_dur_combo;
