-- =============================================================================
-- 04_src_external.sql : 해외 Open API 원천 테이블 2종 (src 스키마, 총 58컬럼)
--                       NIH NLM RxNorm + FDA OpenFDA Drug Label (SPL)
-- -----------------------------------------------------------------------------
-- 요구 버전 : PostgreSQL 12+
-- 실행 방법 : psql -v ON_ERROR_STOP=1 -U yak -d yak -f sql/04_src_external.sql
--   ※ 주의  : -v ON_ERROR_STOP=1 필수, psql -1 / --single-transaction 금지
-- =============================================================================

-- =============================================================================
-- PHASE 1 : 테이블 2종 · 주석 · NOT VALID 제약 · 트리거
-- =============================================================================
BEGIN;

SET LOCAL lock_timeout = '5s';

-- -----------------------------------------------------------------------------
-- [1] src.ext_ingr_global_map : 국내 영문 성분 ↔ NIH RxNorm / FDA UNII 정규화 브릿지
--     비즈니스 11키 + 증분메타 5 = 16컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.ext_ingr_global_map (
    raw_ingr_norm   VARCHAR(255) PRIMARY KEY,
    raw_ingr_sample TEXT         NOT NULL,
    drug_count      INTEGER      NOT NULL DEFAULT 0,
    base_name_clean TEXT,
    rxcui           VARCHAR(20),
    rx_ingr_name    TEXT,
    unii            VARCHAR(20),
    monograph_key   VARCHAR(255),
    match_method    VARCHAR(30),
    status          VARCHAR(20)  NOT NULL DEFAULT 'PENDING',
    error_message   TEXT,
    row_hash        VARCHAR(64)  NOT NULL,
    first_seen_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN      NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ
);

COMMENT ON TABLE  src.ext_ingr_global_map IS '국내 영문 성분 토큰 ↔ 미국 NIH RxNorm / FDA UNII 정규화 매핑 브릿지';
COMMENT ON COLUMN src.ext_ingr_global_map.raw_ingr_norm IS '소문자·공백 정규화 원문 영문 성분 토큰';
COMMENT ON COLUMN src.ext_ingr_global_map.match_method  IS 'RXNORM_IN | RXNORM_EXACT | SALT_STRIPPED | DIRECT';
COMMENT ON COLUMN src.ext_ingr_global_map.status        IS 'PENDING | MATCHED | NO_FDA_LABEL | NOT_FOUND | ERROR';

-- -----------------------------------------------------------------------------
-- [2] src.ext_ingr_monographs : FDA OpenFDA SPL 단일 주성분 임상약리 모노그래프
--     FDA 37키 + 증분메타 5 = 42컬럼 (국문 요약은 core 스키마로 분리)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.ext_ingr_monographs (
    monograph_key               VARCHAR(255) PRIMARY KEY,
    unii                        VARCHAR(20),
    rxcui                       VARCHAR(20),
    canonical_name              TEXT         NOT NULL,
    synonyms                    JSONB,
    pharm_class_epc             JSONB,
    pharm_class_moa             JSONB,
    pharm_class_cs              JSONB,
    fda_set_id                  VARCHAR(64),
    fda_spl_id                  VARCHAR(64),
    fda_effective_date          DATE,
    fda_product_type            VARCHAR(60),
    fda_brand_name              TEXT,
    fda_generic_name            TEXT,
    fda_route                   JSONB,
    is_single_ingredient_label  BOOLEAN      NOT NULL DEFAULT FALSE,
    section_score               SMALLINT     NOT NULL DEFAULT 0,
    boxed_warning               TEXT,
    description                 TEXT,
    indications_and_usage       TEXT,
    dosage_and_administration   TEXT,
    contraindications           TEXT,
    warnings_and_cautions       TEXT,
    adverse_reactions           TEXT,
    drug_interactions           TEXT,
    use_in_specific_populations TEXT,
    pregnancy                   TEXT,
    pediatric_use               TEXT,
    geriatric_use               TEXT,
    overdosage                  TEXT,
    clinical_pharmacology       TEXT,
    mechanism_of_action         TEXT,
    pharmacodynamics            TEXT,
    pharmacokinetics            TEXT,
    nonclinical_toxicology      TEXT,
    clinical_studies            TEXT,
    recent_major_changes        TEXT,
    row_hash                    VARCHAR(64)  NOT NULL,
    first_seen_at               TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    is_deleted                  BOOLEAN      NOT NULL DEFAULT FALSE,
    deleted_at                  TIMESTAMPTZ
);

COMMENT ON TABLE  src.ext_ingr_monographs IS '미국 FDA OpenFDA Drug Label (SPL) 단일 주성분 임상약리 모노그래프 원천';
COMMENT ON COLUMN src.ext_ingr_monographs.monograph_key      IS 'UNII 우선, 없으면 소문자 canonical_name';
COMMENT ON COLUMN src.ext_ingr_monographs.fda_effective_date IS '원천: effective_time (YYYYMMDD -> DATE 정형화)';
COMMENT ON COLUMN src.ext_ingr_monographs.section_score      IS '대표 라벨 섹션 충실도 점수';

-- -----------------------------------------------------------------------------
-- 공통 및 도메인 CHECK 제약조건 NOT VALID 등록 (8개: 공통 4 + 도메인 4)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t       TEXT;
    tbl_oid OID;
    r       RECORD;
BEGIN
    FOREACH t IN ARRAY ARRAY['ext_ingr_global_map', 'ext_ingr_monographs']
    LOOP
        tbl_oid := to_regclass(format('%I.%I', 'src', t));

        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = tbl_oid AND conname = 'ck_' || t || '_row_hash') THEN
            EXECUTE format(
                'ALTER TABLE src.%I ADD CONSTRAINT %I CHECK (row_hash ~ ''^[0-9a-f]{64}$'') NOT VALID',
                t, 'ck_' || t || '_row_hash'
            );
        END IF;

        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = tbl_oid AND conname = 'ck_' || t || '_soft_del') THEN
            EXECUTE format(
                'ALTER TABLE src.%I ADD CONSTRAINT %I CHECK ((NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)) NOT VALID',
                t, 'ck_' || t || '_soft_del'
            );
        END IF;
    END LOOP;

    FOR r IN
        SELECT * FROM (VALUES
            ('ext_ingr_global_map', 'ck_ext_map_drug_count',   $c$CHECK (drug_count >= 0)$c$),
            ('ext_ingr_global_map', 'ck_ext_map_status',       $c$CHECK (status IN ('PENDING', 'MATCHED', 'NO_FDA_LABEL', 'NOT_FOUND', 'ERROR'))$c$),
            ('ext_ingr_global_map', 'ck_ext_map_method',       $c$CHECK (match_method IS NULL OR match_method IN ('RXNORM_IN', 'RXNORM_EXACT', 'SALT_STRIPPED', 'DIRECT'))$c$),
            ('ext_ingr_monographs', 'ck_ext_mono_score',       $c$CHECK (section_score >= 0)$c$)
        ) AS x(tbl, cname, def)
    LOOP
        tbl_oid := to_regclass(format('%I.%I', 'src', r.tbl));
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = tbl_oid AND conname = r.cname) THEN
            EXECUTE format('ALTER TABLE src.%I ADD CONSTRAINT %I %s NOT VALID', r.tbl, r.cname, r.def);
        END IF;
    END LOOP;
END
$do$;

-- -----------------------------------------------------------------------------
-- 공통 updated_at 자동 갱신 트리거 (2종)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY['ext_ingr_global_map', 'ext_ingr_monographs']
    LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_trigger
            WHERE tgrelid = to_regclass(format('%I.%I', 'src', t))
              AND tgname  = 'trg_' || t || '_updated_at'
              AND NOT tgisinternal
        ) THEN
            EXECUTE format(
                'CREATE TRIGGER %I BEFORE UPDATE ON src.%I
                 FOR EACH ROW WHEN (OLD.* IS DISTINCT FROM NEW.*)
                 EXECUTE FUNCTION ops.set_updated_at()',
                'trg_' || t || '_updated_at', t
            );
        END IF;
    END LOOP;
END
$do$;

COMMIT;

-- =============================================================================
-- PHASE 2 : 온라인 인덱스 생성(CONCURRENTLY) 및 테이블별 제약 검증 (autocommit)
-- =============================================================================
SET lock_timeout = 0;
SET statement_timeout = 0;

SELECT format('DROP INDEX CONCURRENTLY IF EXISTS %s', i.indexrelid::regclass)
FROM pg_index i
WHERE NOT i.indisvalid
  AND NOT i.indisprimary
  AND i.indrelid IN (
      'src.ext_ingr_global_map'::regclass,
      'src.ext_ingr_monographs'::regclass
  )
  AND NOT EXISTS (SELECT 1 FROM pg_stat_progress_create_index p WHERE p.relid = i.indrelid)
\gexec

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ext_map_status       ON src.ext_ingr_global_map (status, drug_count DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ext_map_mono_key     ON src.ext_ingr_global_map (monograph_key) WHERE monograph_key IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ext_map_unii         ON src.ext_ingr_global_map (unii) WHERE unii IS NOT NULL;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ext_mono_unii        ON src.ext_ingr_monographs (unii) WHERE unii IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ext_mono_rxcui       ON src.ext_ingr_monographs (rxcui) WHERE rxcui IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ext_mono_name_trgm   ON src.ext_ingr_monographs USING GIN (canonical_name gin_trgm_ops);

SET lock_timeout = '5s';

CREATE OR REPLACE PROCEDURE pg_temp.validate_table_checks(p_tbl regclass)
LANGUAGE plpgsql AS $proc$
DECLARE
    r RECORD;
BEGIN
    FOR r IN
        SELECT conname
        FROM pg_constraint
        WHERE contype = 'c' AND NOT convalidated AND conrelid = p_tbl
        ORDER BY conname
    LOOP
        BEGIN
            EXECUTE format('ALTER TABLE %s VALIDATE CONSTRAINT %I', p_tbl, r.conname);
        EXCEPTION WHEN check_violation THEN
            RAISE WARNING '기존 데이터가 제약 %.% 를 위반합니다 (NOT VALID 유지).', p_tbl, r.conname;
        END;
    END LOOP;
END;
$proc$;

CALL pg_temp.validate_table_checks('src.ext_ingr_global_map'::regclass);
CALL pg_temp.validate_table_checks('src.ext_ingr_monographs'::regclass);

RESET lock_timeout;
RESET statement_timeout;
