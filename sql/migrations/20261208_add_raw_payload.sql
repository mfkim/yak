BEGIN;

-- mfds_drugs: 4번째 XML 본문(전문가용) + 원본 JSONB
ALTER TABLE mfds_drugs
    ADD COLUMN IF NOT EXISTS pn_doc_data TEXT,
    ADD COLUMN IF NOT EXISTS raw_payload JSONB;

-- 나머지 국내 원천 테이블: 추후 ETL 갱신 시 자동 보관되도록 JSONB 컬럼 일괄 확장
ALTER TABLE mfds_drug_idents    ADD COLUMN IF NOT EXISTS raw_payload JSONB;
ALTER TABLE mfds_drug_guides    ADD COLUMN IF NOT EXISTS raw_payload JSONB;
ALTER TABLE mfds_drug_bioeq     ADD COLUMN IF NOT EXISTS raw_payload JSONB;
ALTER TABLE mfds_dur_rules      ADD COLUMN IF NOT EXISTS raw_payload JSONB;
ALTER TABLE mfds_dur_ingr_combo ADD COLUMN IF NOT EXISTS raw_payload JSONB;
ALTER TABLE mfds_drug_recalls   ADD COLUMN IF NOT EXISTS raw_payload JSONB;
ALTER TABLE hira_dgamt          ADD COLUMN IF NOT EXISTS raw_payload JSONB;
ALTER TABLE hira_ingr_master    ADD COLUMN IF NOT EXISTS raw_payload JSONB;
ALTER TABLE hira_atc_master     ADD COLUMN IF NOT EXISTS raw_payload JSONB;
ALTER TABLE hira_disease_master ADD COLUMN IF NOT EXISTS raw_payload JSONB;
ALTER TABLE kpis_standard_codes ADD COLUMN IF NOT EXISTS raw_payload JSONB;

COMMIT;
