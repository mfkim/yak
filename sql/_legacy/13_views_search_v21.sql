-- =====================================================================
-- yak v2.1: 검색 인덱스(pg_trgm) + 보조 마트 2종 + 서빙 뷰 통합 확장
-- =====================================================================

-- 1. 고속 검색 & 대체약/병용금기 역매핑 인덱스
CREATE INDEX IF NOT EXISTS idx_mv_drug_master_ingr_base ON mv_drug_master (ingr_base_code);
CREATE INDEX IF NOT EXISTS idx_mv_drug_master_item_name_trgm ON mv_drug_master USING GIN (item_name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_mv_drug_master_item_eng_trgm ON mv_drug_master USING GIN (item_eng_name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_mv_drug_master_entp_name_trgm ON mv_drug_master USING GIN (entp_name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_mv_drug_master_ingr_trgm ON mv_drug_master USING GIN (main_item_ingr gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_mv_drug_master_ingr_eng_trgm ON mv_drug_master USING GIN (main_ingr_eng gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_mv_drug_master_hira_ingr_trgm ON mv_drug_master USING GIN (hira_ingr_summary gin_trgm_ops);

-- 스마트 낱알 식별기 인덱스 (mv_drug_master 내 낱알 컬럼 직접 활용)
CREATE INDEX IF NOT EXISTS idx_mv_drug_master_print_front_trgm ON mv_drug_master USING GIN (print_front gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_mv_drug_master_print_back_trgm ON mv_drug_master USING GIN (print_back gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_mv_drug_master_pill_shape_color ON mv_drug_master (drug_shape, color_class1, color_class2);

-- 첨가제 알레르기/기피 역검색 & 상병 검색 트라이그램 인덱스
CREATE INDEX IF NOT EXISTS idx_drug_ingr_name_trgm ON mfds_drug_ingredients USING GIN (ingr_name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_disease_kor_trgm ON hira_disease_master USING GIN (sick_kor_name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_disease_eng_trgm ON hira_disease_master USING GIN (sick_eng_name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_disease_syn_trgm ON hira_disease_master USING GIN (synonyms_kor gin_trgm_ops);

-- 병용금기 마트 역조회 인덱스
CREATE INDEX IF NOT EXISTS idx_mv_drug_dur_combo_base ON mv_drug_dur_combo (base_ingr_code, item_seq);
CREATE INDEX IF NOT EXISTS idx_mv_drug_dur_combo_target ON mv_drug_dur_combo (target_ingr_code);


-- 2. 보조 마트 ①: DUR 성분코드 ↔ 품목코드 역매핑 (병용금기 의약품 조회 & 다제 체크 고속화)
DROP MATERIALIZED VIEW IF EXISTS mv_dur_ingr_drugs CASCADE;
CREATE MATERIALIZED VIEW mv_dur_ingr_drugs AS
SELECT DISTINCT base_ingr_code AS dur_ingr_code,
                item_seq
FROM mv_drug_dur_combo
WHERE base_ingr_code IS NOT NULL;

CREATE UNIQUE INDEX idx_mv_dur_ingr_drugs_pk ON mv_dur_ingr_drugs (dur_ingr_code, item_seq);
CREATE INDEX idx_mv_dur_ingr_drugs_item ON mv_dur_ingr_drugs (item_seq, dur_ingr_code);
ANALYZE mv_dur_ingr_drugs;


-- 3. 보조 마트 ②: 품목별 v2.1 요약 배지·카운트 (회수·신장애/간장애·첨가제·병용금기·상병)
DROP MATERIALIZED VIEW IF EXISTS mv_drug_flags CASCADE;
CREATE MATERIALIZED VIEW mv_drug_flags AS
WITH recall_agg AS (SELECT item_seq,
                           COUNT(*)                                           AS recall_count,
                           BOOL_OR(
                                   (open_end_date IS NOT NULL AND open_end_date >= TO_CHAR(CURRENT_DATE, 'YYYYMMDD'))
                                       OR (
                                       open_end_date IS NULL
                                           AND COALESCE(recall_command_date, rtrvl_cmmnd_dt)
                                           >= TO_CHAR(CURRENT_DATE - INTERVAL '1 year', 'YYYYMMDD')
                                       )
                           )                                                  AS has_active_recall,
                           MAX(COALESCE(recall_command_date, rtrvl_cmmnd_dt)) AS latest_recall_date
                    FROM mfds_drug_recalls
                    WHERE item_seq IS NOT NULL
                    GROUP BY item_seq),
     organ_agg AS (SELECT item_seq,
                          BOOL_OR(has_renal_info)   AS has_renal_info,
                          BOOL_OR(has_hepatic_info) AS has_hepatic_info
                   FROM mfds_drug_sections
                   GROUP BY item_seq),
     ingr_agg AS (SELECT item_seq,
                         COUNT(*) FILTER (WHERE role = 'MAIN')     AS main_ingr_count,
                         COUNT(*) FILTER (WHERE role = 'ADDITIVE') AS additive_count
                  FROM mfds_drug_ingredients
                  GROUP BY item_seq),
     combo_agg AS (SELECT item_seq,
                          COUNT(DISTINCT target_ingr_code) AS dur_combo_count
                   FROM mv_drug_dur_combo
                   GROUP BY item_seq),
     disease_agg AS (SELECT item_seq,
                            COUNT(*) AS disease_link_count
                     FROM drug_disease_links
                     GROUP BY item_seq)
SELECT m.item_seq,
       COALESCE(r.recall_count, 0)::INTEGER       AS recall_count,
       COALESCE(r.has_active_recall, FALSE)       AS has_active_recall,
       r.latest_recall_date,
       COALESCE(o.has_renal_info, FALSE)          AS has_renal_info,
       COALESCE(o.has_hepatic_info, FALSE)        AS has_hepatic_info,
       COALESCE(i.main_ingr_count, 0)::INTEGER    AS main_ingr_count,
       COALESCE(i.additive_count, 0)::INTEGER     AS additive_count,
       COALESCE(c.dur_combo_count, 0)::INTEGER    AS dur_combo_count,
       COALESCE(d.disease_link_count, 0)::INTEGER AS disease_link_count
FROM mv_drug_master m
         LEFT JOIN recall_agg r ON r.item_seq = m.item_seq
         LEFT JOIN organ_agg o ON o.item_seq = m.item_seq
         LEFT JOIN ingr_agg i ON i.item_seq = m.item_seq
         LEFT JOIN combo_agg c ON c.item_seq = m.item_seq
         LEFT JOIN disease_agg d ON d.item_seq = m.item_seq;

CREATE UNIQUE INDEX idx_mv_drug_flags_pk ON mv_drug_flags (item_seq);
CREATE INDEX idx_mv_drug_flags_active_recall ON mv_drug_flags (item_seq) WHERE has_active_recall;
ANALYZE mv_drug_flags;


-- 4. 기존 서빙 뷰 업그레이드 ①: v_drug_master (v2.1 배지·카운트 9개 컬럼 부착)
DROP VIEW IF EXISTS v_drug_master;
CREATE VIEW v_drug_master AS
SELECT m.*,
       COALESCE(f.recall_count, 0)          AS recall_count,
       COALESCE(f.has_active_recall, FALSE) AS has_active_recall,
       f.latest_recall_date,
       COALESCE(f.has_renal_info, FALSE)    AS has_renal_info,
       COALESCE(f.has_hepatic_info, FALSE)  AS has_hepatic_info,
       COALESCE(f.main_ingr_count, 0)       AS main_ingr_count,
       COALESCE(f.additive_count, 0)        AS additive_count,
       COALESCE(f.dur_combo_count, 0)       AS dur_combo_count,
       COALESCE(f.disease_link_count, 0)    AS disease_link_count
FROM mv_drug_master m
         LEFT JOIN mv_drug_flags f ON f.item_seq = m.item_seq;


-- 5. 기존 서빙 뷰 업그레이드 ②: v_drug_alternatives
--    (SAME_INGR_BASE 추가 + 정상 품목 필터 + 약가 차액 price_diff 계산)
DROP VIEW IF EXISTS v_drug_alternatives;
CREATE VIEW v_drug_alternatives AS
-- ① 동일 성분·함량·제형 (주성분코드 9자리 완전 일치)
SELECT src.item_seq            AS source_item_seq,
       'SAME_INGR_EXACT'::TEXT AS alt_type,
       src.ingr_code::VARCHAR  AS match_key,
       alt.item_seq            AS alt_item_seq,
       alt.item_name           AS alt_item_name,
       alt.entp_name           AS alt_entp_name,
       alt.etc_otc_code        AS alt_etc_otc,
       alt.edi_code            AS alt_edi_code,
       alt.pay_type            AS alt_pay_type,
       alt.max_price           AS alt_max_price,
       alt.ingr_code           AS alt_ingr_code,
       alt.atc_code            AS alt_atc_code,
       alt.item_image          AS alt_item_image,
       alt.is_bioeq            AS alt_is_bioeq,
       alt.is_comp_drug        AS alt_is_comp_drug,
       alt.bioeq_badges        AS alt_bioeq_badges,
       src.max_price           AS source_max_price,
       CASE
           WHEN src.max_price > 0 AND alt.max_price > 0
               THEN alt.max_price - src.max_price
           END                 AS price_diff,
       alt.hira_ingr_summary   AS alt_hira_ingr_summary
FROM mv_drug_master src
         JOIN mv_drug_master alt
              ON src.ingr_code IS NOT NULL
                  AND alt.ingr_code = src.ingr_code
                  AND alt.item_seq <> src.item_seq
                  AND alt.cancel_name = '정상'

UNION ALL

-- ② 동일 성분·다른 함량/제형 (심평원 주성분 앞 4자리 일치)
SELECT src.item_seq                AS source_item_seq,
       'SAME_INGR_BASE'::TEXT      AS alt_type,
       src.ingr_base_code::VARCHAR AS match_key,
       alt.item_seq                AS alt_item_seq,
       alt.item_name               AS alt_item_name,
       alt.entp_name               AS alt_entp_name,
       alt.etc_otc_code            AS alt_etc_otc,
       alt.edi_code                AS alt_edi_code,
       alt.pay_type                AS alt_pay_type,
       alt.max_price               AS alt_max_price,
       alt.ingr_code               AS alt_ingr_code,
       alt.atc_code                AS alt_atc_code,
       alt.item_image              AS alt_item_image,
       alt.is_bioeq                AS alt_is_bioeq,
       alt.is_comp_drug            AS alt_is_comp_drug,
       alt.bioeq_badges            AS alt_bioeq_badges,
       src.max_price               AS source_max_price,
       CASE
           WHEN src.max_price > 0 AND alt.max_price > 0
               THEN alt.max_price - src.max_price
           END                     AS price_diff,
       alt.hira_ingr_summary       AS alt_hira_ingr_summary
FROM mv_drug_master src
         JOIN mv_drug_master alt
              ON src.ingr_base_code IS NOT NULL
                  AND alt.ingr_base_code = src.ingr_base_code
                  AND (src.ingr_code IS NULL OR alt.ingr_code IS NULL OR alt.ingr_code <> src.ingr_code)
                  AND alt.item_seq <> src.item_seq
                  AND alt.cancel_name = '정상'

UNION ALL

-- ③ 동일 성분·비급여/일반약 포함 (WHO ATC 7자리 일치)
SELECT src.item_seq           AS source_item_seq,
       'SAME_INGR_ATC7'::TEXT AS alt_type,
       src.atc_code::VARCHAR  AS match_key,
       alt.item_seq           AS alt_item_seq,
       alt.item_name          AS alt_item_name,
       alt.entp_name          AS alt_entp_name,
       alt.etc_otc_code       AS alt_etc_otc,
       alt.edi_code           AS alt_edi_code,
       alt.pay_type           AS alt_pay_type,
       alt.max_price          AS alt_max_price,
       alt.ingr_code          AS alt_ingr_code,
       alt.atc_code           AS alt_atc_code,
       alt.item_image         AS alt_item_image,
       alt.is_bioeq           AS alt_is_bioeq,
       alt.is_comp_drug       AS alt_is_comp_drug,
       alt.bioeq_badges       AS alt_bioeq_badges,
       src.max_price          AS source_max_price,
       CASE
           WHEN src.max_price > 0 AND alt.max_price > 0
               THEN alt.max_price - src.max_price
           END                AS price_diff,
       alt.hira_ingr_summary  AS alt_hira_ingr_summary
FROM mv_drug_master src
         JOIN mv_drug_master alt
              ON src.atc_code IS NOT NULL
                  AND LENGTH(src.atc_code) = 7
                  AND alt.atc_code = src.atc_code
                  AND (src.ingr_code IS NULL OR alt.ingr_code IS NULL OR alt.ingr_code <> src.ingr_code)
                  AND
                 (src.ingr_base_code IS NULL OR alt.ingr_base_code IS NULL OR alt.ingr_base_code <> src.ingr_base_code)
                  AND alt.item_seq <> src.item_seq
                  AND alt.cancel_name = '정상'

UNION ALL

-- ④ 동일 약효군·다른 성분 (WHO ATC 4단계 5자리 일치, BIT약효분류 대체)
SELECT src.item_seq               AS source_item_seq,
       'SAME_EFFICACY_ATC4'::TEXT AS alt_type,
       src.atc_lvl4::VARCHAR      AS match_key,
       alt.item_seq               AS alt_item_seq,
       alt.item_name              AS alt_item_name,
       alt.entp_name              AS alt_entp_name,
       alt.etc_otc_code           AS alt_etc_otc,
       alt.edi_code               AS alt_edi_code,
       alt.pay_type               AS alt_pay_type,
       alt.max_price              AS alt_max_price,
       alt.ingr_code              AS alt_ingr_code,
       alt.atc_code               AS alt_atc_code,
       alt.item_image             AS alt_item_image,
       alt.is_bioeq               AS alt_is_bioeq,
       alt.is_comp_drug           AS alt_is_comp_drug,
       alt.bioeq_badges           AS alt_bioeq_badges,
       src.max_price              AS source_max_price,
       CASE
           WHEN src.max_price > 0 AND alt.max_price > 0
               THEN alt.max_price - src.max_price
           END                    AS price_diff,
       alt.hira_ingr_summary      AS alt_hira_ingr_summary
FROM mv_drug_master src
         JOIN mv_drug_master alt
              ON src.atc_lvl4 IS NOT NULL
                  AND alt.atc_lvl4 = src.atc_lvl4
                  AND (src.atc_code IS NULL OR alt.atc_code IS NULL OR alt.atc_code <> src.atc_code)
                  AND
                 (src.ingr_base_code IS NULL OR alt.ingr_base_code IS NULL OR alt.ingr_base_code <> src.ingr_base_code)
                  AND alt.item_seq <> src.item_seq
                  AND alt.cancel_name = '정상';


-- 6. 신규 서빙 뷰 7종

-- ① 회수·판매중지 이력
CREATE OR REPLACE VIEW v_drug_recalls AS
SELECT recall_key,
       item_seq,
       prduct,
       entrps,
       rtrvl_resn,
       mnfctur_no,
       mnfctur_dt,
       usgpd,
       packng_unit,
       COALESCE(recall_command_date, rtrvl_cmmnd_dt) AS command_date,
       open_end_date,
       (
           (open_end_date IS NOT NULL AND open_end_date >= TO_CHAR(CURRENT_DATE, 'YYYYMMDD'))
               OR (
               open_end_date IS NULL
                   AND COALESCE(recall_command_date, rtrvl_cmmnd_dt)
                   >= TO_CHAR(CURRENT_DATE - INTERVAL '1 year', 'YYYYMMDD')
               )
           )                                         AS is_active,
       rm
FROM mfds_drug_recalls
WHERE item_seq IS NOT NULL;

-- ② 허가사항 구조화 섹션 (요약/상세 아코디언)
CREATE OR REPLACE VIEW v_drug_sections AS
SELECT item_seq,
       doc_type,
       section_seq,
       section_code,
       section_group,
       section_title,
       content,
       has_renal_info,
       has_hepatic_info
FROM mfds_drug_sections;

-- ③ 신장애·간장애 약용량 및 주의 발췌 (전용 탭)
CREATE OR REPLACE VIEW v_drug_organ_dosing AS
SELECT item_seq,
       doc_type,
       section_seq,
       section_code,
       section_title,
       has_renal_info,
       renal_snippet,
       has_hepatic_info,
       hepatic_snippet
FROM mfds_drug_sections
WHERE has_renal_info
   OR has_hepatic_info;

-- ④ 주성분·첨가제 정규화 뷰
CREATE OR REPLACE VIEW v_drug_ingredients AS
SELECT item_seq,
       role,
       raw_code,
       ingr_name,
       display_order
FROM mfds_drug_ingredients;

-- ⑤ 원료약품 및 분량 표 뷰
CREATE OR REPLACE VIEW v_drug_materials AS
SELECT item_seq,
       seq_no,
       total_qty,
       ingr_name,
       amount,
       unit,
       standard,
       ingr_info
FROM mfds_drug_materials;

-- ⑥ 허가 효능효과 기반 연관 상병코드(KCD) 뷰
CREATE OR REPLACE VIEW v_drug_diseases AS
SELECT l.item_seq,
       l.sick_cd,
       d.sick_cat3,
       d.sick_kor_name,
       d.sick_eng_name,
       l.matched_term,
       l.match_source,
       l.match_score,
       d.complete_yn,
       d.main_sick_yn,
       d.infect_type
FROM drug_disease_links l
         JOIN hira_disease_master d ON d.sick_cd = l.sick_cd;

-- ⑦ 병용금기 상대 의약품 역매핑 뷰 (상호작용 '의약품' 탭 & 다제 안전성 체크용)
CREATE OR REPLACE VIEW v_drug_dur_combo_drugs AS
SELECT DISTINCT c.item_seq     AS source_item_seq,
                d.item_seq     AS target_item_seq,
                m.item_name    AS target_item_name,
                m.entp_name    AS target_entp_name,
                m.etc_otc_code AS target_etc_otc,
                m.edi_code     AS target_edi_code,
                m.pay_type     AS target_pay_type,
                m.max_price    AS target_max_price,
                m.item_image   AS target_item_image,
                c.base_ingr_code,
                c.base_ingr_kor_name,
                c.target_ingr_code,
                c.target_ingr_kor_name,
                c.target_ingr_eng_name,
                c.target_class,
                c.prohbt_content,
                c.notification_date
FROM mv_drug_dur_combo c
         JOIN mv_dur_ingr_drugs d
              ON d.dur_ingr_code = c.target_ingr_code
                  AND d.item_seq <> c.item_seq
         JOIN mv_drug_master m
              ON m.item_seq = d.item_seq
                  AND m.cancel_name = '정상';
