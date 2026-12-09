-- =====================================================================
-- mv_drug_flags & v_drug_master 모노그래프 배지 통합
-- =====================================================================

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
                     GROUP BY item_seq),
     monograph_agg AS (SELECT item_seq,
                              COUNT(*) AS monograph_count
                       FROM drug_monograph_links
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
       COALESCE(d.disease_link_count, 0)::INTEGER AS disease_link_count,
       COALESCE(mg.monograph_count, 0)::INTEGER   AS monograph_count,
       COALESCE(mg.monograph_count, 0) > 0        AS has_monograph
FROM mv_drug_master m
         LEFT JOIN recall_agg r ON r.item_seq = m.item_seq
         LEFT JOIN organ_agg o ON o.item_seq = m.item_seq
         LEFT JOIN ingr_agg i ON i.item_seq = m.item_seq
         LEFT JOIN combo_agg c ON c.item_seq = m.item_seq
         LEFT JOIN disease_agg d ON d.item_seq = m.item_seq
         LEFT JOIN monograph_agg mg ON mg.item_seq = m.item_seq;

CREATE UNIQUE INDEX idx_mv_drug_flags_pk ON mv_drug_flags (item_seq);
CREATE INDEX idx_mv_drug_flags_active_recall ON mv_drug_flags (item_seq) WHERE has_active_recall;
CREATE INDEX idx_mv_drug_flags_monograph ON mv_drug_flags (item_seq) WHERE has_monograph;
ANALYZE mv_drug_flags;

CREATE OR REPLACE VIEW v_drug_master AS
SELECT m.*,
       COALESCE(f.recall_count, 0)          AS recall_count,
       COALESCE(f.has_active_recall, FALSE) AS has_active_recall,
       f.latest_recall_date,
       COALESCE(f.has_renal_info, FALSE)    AS has_renal_info,
       COALESCE(f.has_hepatic_info, FALSE)  AS has_hepatic_info,
       COALESCE(f.main_ingr_count, 0)       AS main_ingr_count,
       COALESCE(f.additive_count, 0)        AS additive_count,
       COALESCE(f.dur_combo_count, 0)       AS dur_combo_count,
       COALESCE(f.disease_link_count, 0)    AS disease_link_count,
       COALESCE(f.monograph_count, 0)       AS monograph_count,
       COALESCE(f.has_monograph, FALSE)     AS has_monograph
FROM mv_drug_master m
         LEFT JOIN mv_drug_flags f ON f.item_seq = m.item_seq;
