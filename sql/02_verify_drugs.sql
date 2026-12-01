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