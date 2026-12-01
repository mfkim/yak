-- 1. 테이블별 적재 건수 확인
SELECT 'hira_drug_prices'    AS table_name, COUNT(*) AS row_count FROM hira_drug_prices
UNION ALL
SELECT 'kpis_standard_codes' AS table_name, COUNT(*) AS row_count FROM kpis_standard_codes
UNION ALL
SELECT 'v_kpis_latest_codes' AS table_name, COUNT(*) AS row_count FROM v_kpis_latest_codes
UNION ALL
SELECT 'mfds_drugs'          AS table_name, COUNT(*) AS row_count FROM mfds_drugs;

-- 2. 급여상한금액표(2026-12-01) <-> KPIS 표준코드(최신 기준) 매핑률 검증
SELECT
    COUNT(*)                                       AS hira_total,
    COUNT(k.kd_barcode)                            AS matched_cnt,
    ROUND(COUNT(k.kd_barcode) * 100.0 / COUNT(*), 2) AS match_rate_pct
FROM hira_drug_prices h
LEFT JOIN v_kpis_latest_codes k
       ON h.edi_code = k.edi_code
WHERE h.apply_date = DATE '2026-12-01';

-- 3. 조인 샘플 조회 (앞자리 0 보존 코드 + 동일 주성분 확인)
SELECT
    h.edi_code,
    k.kd_barcode,
    k.item_seq,
    h.ingr_code,
    h.item_name,
    h.max_price,
    h.pay_type
FROM hira_drug_prices h
JOIN v_kpis_latest_codes k
  ON h.edi_code = k.edi_code
WHERE h.apply_date = DATE '2026-12-01'
  AND h.edi_code LIKE '0%'
ORDER BY h.edi_code
LIMIT 10;

-- 4. 3개 테이블 통합 매핑률 검증 (HIRA 약가 -> KPIS 표준코드 -> MFDS 허가정보)
SELECT
    COUNT(*)                                          AS hira_total,
    COUNT(k.kd_barcode)                               AS kpis_matched,
    COUNT(m.item_seq)                                 AS mfds_matched,
    ROUND(COUNT(m.item_seq) * 100.0 / COUNT(*), 2)    AS full_match_rate_pct
FROM hira_drug_prices h
LEFT JOIN v_kpis_latest_codes k
       ON h.edi_code = k.edi_code
LEFT JOIN mfds_drugs m
       ON k.item_seq = m.item_seq
WHERE h.apply_date = DATE '2026-12-01';

-- 5. 3개 테이블 통합 샘플 조회 (약가 + 바코드 + ATC코드 + 정제된 효능·효과)
SELECT
    h.edi_code,
    k.kd_barcode,
    m.item_seq,
    h.ingr_code,
    m.atc_code,
    m.item_name,
    h.max_price,
    LEFT(REPLACE(m.ee_doc_data, E'\n', ' '), 60) AS efficacy_preview
FROM hira_drug_prices h
JOIN v_kpis_latest_codes k ON h.edi_code = k.edi_code
JOIN mfds_drugs m          ON k.item_seq = m.item_seq
WHERE h.apply_date = DATE '2026-12-01'
  AND m.ee_doc_data IS NOT NULL
ORDER BY h.edi_code
LIMIT 10;