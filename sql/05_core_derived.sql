-- =============================================================================
-- 05_core_derived.sql : 파생 · 정규화 · 관계 브릿지 테이블 6종 (core 스키마, 안전성서한 브리지는 04b 포함 총 7종)
-- -----------------------------------------------------------------------------
-- 요구 버전 : PostgreSQL 12+
-- 실행 방법 : psql -v ON_ERROR_STOP=1 -U yak -d yak -f sql/05_core_derived.sql
--   ※ 주의  : -v ON_ERROR_STOP=1 필수, psql -1 / --single-transaction 금지
-- =============================================================================

-- =============================================================================
-- PHASE 1 : 테이블 6종 · 주석 · 누락 컬럼 · NOT VALID 제약 · 트리거
-- =============================================================================
BEGIN;

SET LOCAL lock_timeout = '5s';

-- -----------------------------------------------------------------------------
-- [1] core.drug_sections : 식약처 허가 원문(EE/UD/NB/PN) 섹션 구조화 및 신·간장애 발췌
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS core.drug_sections (
    item_seq         VARCHAR(20) NOT NULL,
    doc_type         VARCHAR(10) NOT NULL,
    section_seq      SMALLINT    NOT NULL,
    section_code     VARCHAR(30) NOT NULL,
    section_group    VARCHAR(10) NOT NULL,
    section_title    TEXT        NOT NULL,
    content          TEXT        NOT NULL,
    content_html     TEXT,
    has_renal_info   BOOLEAN     NOT NULL DEFAULT FALSE,
    has_hepatic_info BOOLEAN     NOT NULL DEFAULT FALSE,
    renal_snippet    TEXT,
    hepatic_snippet  TEXT,
    row_hash         VARCHAR(64),
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, doc_type, section_seq)
);

ALTER TABLE core.drug_sections ADD COLUMN IF NOT EXISTS content_html TEXT;

COMMENT ON TABLE core.drug_sections IS '식약처 허가 원문(EE/UD/NB/PN) 섹션 구조화 및 신·간장애 스니펫 파생 테이블';

-- -----------------------------------------------------------------------------
-- [2] core.drug_ingredients : 주성분·첨가제(main_ingr_kor / additives_raw) 정규화 파싱
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS core.drug_ingredients (
    item_seq      VARCHAR(20) NOT NULL,
    role          VARCHAR(10) NOT NULL,
    raw_code      VARCHAR(20) NOT NULL DEFAULT '',
    ingr_name     TEXT        NOT NULL,
    display_order SMALLINT    NOT NULL,
    row_hash      VARCHAR(64),
    loaded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, role, raw_code, ingr_name)
);

COMMENT ON TABLE core.drug_ingredients IS '식약처 허가 주성분·첨가제 및 원료코드(Mxxxxxx) 분리 파생 테이블';

-- -----------------------------------------------------------------------------
-- [3] core.drug_materials : 원료약품 및 분량(material_raw) 항목별 정형 파싱
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS core.drug_materials (
    item_seq   VARCHAR(20) NOT NULL,
    seq_no     SMALLINT    NOT NULL,
    total_qty  TEXT,
    ingr_name  TEXT        NOT NULL,
    amount     VARCHAR(100),
    unit       VARCHAR(100),
    standard   VARCHAR(100),
    ingr_info  TEXT,
    row_hash   VARCHAR(64),
    loaded_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, seq_no)
);

COMMENT ON TABLE core.drug_materials IS '식약처 원료약품 및 분량 원문(material_raw) 정형 파생 테이블';

-- -----------------------------------------------------------------------------
-- [4] core.drug_disease_links : 효능·효과(EE) 기반 연관 상병코드(KCD) 자동 매핑
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS core.drug_disease_links (
    item_seq     VARCHAR(20) NOT NULL,
    disease_code VARCHAR(20) NOT NULL,
    matched_term TEXT        NOT NULL,
    match_source VARCHAR(10) NOT NULL,
    match_score  SMALLINT    NOT NULL,
    row_hash     VARCHAR(64),
    loaded_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, disease_code)
);

COMMENT ON TABLE core.drug_disease_links IS '식약처 허가 효능·효과 텍스트 기반 연관 KCD 상병코드 매핑 테이블';

-- -----------------------------------------------------------------------------
-- [5] core.drug_monograph_links : 국내 품목(item_seq) ↔ 해외 FDA 모노그래프 연결 브릿지
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS core.drug_monograph_links (
    item_seq      VARCHAR(20)  NOT NULL,
    monograph_key VARCHAR(255) NOT NULL,
    raw_ingr_norm VARCHAR(255) NOT NULL,
    display_order SMALLINT     NOT NULL DEFAULT 1,
    row_hash      VARCHAR(64),
    loaded_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, monograph_key)
);

COMMENT ON TABLE core.drug_monograph_links IS '국내 품목(item_seq)과 OpenFDA 성분 모노그래프(src.ext_ingr_monographs) N:M 브릿지';

-- -----------------------------------------------------------------------------
-- [6] core.ingr_monograph_summaries : FDA 모노그래프 국문 임상약리 요약 캐시
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS core.ingr_monograph_summaries (
    monograph_key VARCHAR(255) PRIMARY KEY,
    summary_kor   JSONB        NOT NULL,
    model_name    VARCHAR(64),
    row_hash      VARCHAR(64),
    loaded_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE core.ingr_monograph_summaries IS 'OpenFDA 성분 모노그래프 국문 구조화 요약 저장 테이블 (src 원천 계층과 분리)';

-- -----------------------------------------------------------------------------
-- CHECK 제약조건 NOT VALID 등록 (17개)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    r       RECORD;
    tbl_oid OID;
BEGIN
    FOR r IN
        SELECT * FROM (VALUES
            ('drug_sections',            'ck_sections_doc_type',     $c$CHECK (doc_type IN ('EE', 'UD', 'NB', 'PN'))$c$),
            ('drug_sections',            'ck_sections_group',        $c$CHECK (section_group IN ('SUMMARY', 'DETAIL'))$c$),
            ('drug_sections',            'ck_sections_seq',          $c$CHECK (section_seq >= 1)$c$),
            ('drug_sections',            'ck_sections_renal_flag',   $c$CHECK ((NOT has_renal_info AND renal_snippet IS NULL)
                                                                               OR (has_renal_info AND renal_snippet IS NOT NULL AND btrim(renal_snippet) <> ''))$c$),
            ('drug_sections',            'ck_sections_hepatic_flag', $c$CHECK ((NOT has_hepatic_info AND hepatic_snippet IS NULL)
                                                                               OR (has_hepatic_info AND hepatic_snippet IS NOT NULL AND btrim(hepatic_snippet) <> ''))$c$),
            ('drug_sections',            'ck_sections_row_hash',     $c$CHECK (row_hash IS NULL OR row_hash ~ '^[0-9a-f]{64}$')$c$),
            ('drug_ingredients',         'ck_ingr_role',             $c$CHECK (role IN ('MAIN', 'ADDITIVE'))$c$),
            ('drug_ingredients',         'ck_ingr_order',            $c$CHECK (display_order >= 1)$c$),
            ('drug_ingredients',         'ck_ingr_row_hash',         $c$CHECK (row_hash IS NULL OR row_hash ~ '^[0-9a-f]{64}$')$c$),
            ('drug_materials',           'ck_materials_seq',         $c$CHECK (seq_no >= 1)$c$),
            ('drug_materials',           'ck_materials_row_hash',    $c$CHECK (row_hash IS NULL OR row_hash ~ '^[0-9a-f]{64}$')$c$),
            ('drug_disease_links',       'ck_disease_source',        $c$CHECK (match_source IN ('PRIMARY', 'SYNONYM'))$c$),
            ('drug_disease_links',       'ck_disease_score',         $c$CHECK (match_score >= 0)$c$),
            ('drug_disease_links',       'ck_disease_row_hash',      $c$CHECK (row_hash IS NULL OR row_hash ~ '^[0-9a-f]{64}$')$c$),
            ('drug_monograph_links',     'ck_mono_order',            $c$CHECK (display_order >= 1)$c$),
            ('drug_monograph_links',     'ck_mono_row_hash',         $c$CHECK (row_hash IS NULL OR row_hash ~ '^[0-9a-f]{64}$')$c$),
            ('ingr_monograph_summaries', 'ck_mono_sum_row_hash',     $c$CHECK (row_hash IS NULL OR row_hash ~ '^[0-9a-f]{64}$')$c$)
        ) AS t(tbl, cname, def)
    LOOP
        tbl_oid := to_regclass(format('%I.%I', 'core', r.tbl));
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conname = r.cname AND conrelid = tbl_oid
        ) THEN
            EXECUTE format('ALTER TABLE core.%I ADD CONSTRAINT %I %s NOT VALID', r.tbl, r.cname, r.def);
        END IF;
    END LOOP;
END
$do$;

-- -----------------------------------------------------------------------------
-- updated_at 자동 갱신 트리거 (6종, pg_trigger 사전 검사로 재실행 락 회피)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'drug_sections',
        'drug_ingredients',
        'drug_materials',
        'drug_disease_links',
        'drug_monograph_links',
        'ingr_monograph_summaries'
    ]
    LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_trigger
            WHERE tgrelid = to_regclass(format('%I.%I', 'core', t))
              AND tgname  = 'trg_' || t || '_updated_at'
              AND NOT tgisinternal
        ) THEN
            EXECUTE format(
                'CREATE TRIGGER %I BEFORE UPDATE ON core.%I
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
      'core.drug_sections'::regclass,
      'core.drug_ingredients'::regclass,
      'core.drug_materials'::regclass,
      'core.drug_disease_links'::regclass,
      'core.drug_monograph_links'::regclass,
      'core.ingr_monograph_summaries'::regclass
  )
  AND NOT EXISTS (SELECT 1 FROM pg_stat_progress_create_index p WHERE p.relid = i.indrelid)
\gexec

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_sections_item_group ON core.drug_sections (item_seq, section_group, doc_type);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_sections_code       ON core.drug_sections (section_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_sections_renal      ON core.drug_sections (item_seq) WHERE has_renal_info;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_sections_hepatic    ON core.drug_sections (item_seq) WHERE has_hepatic_info;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_ingr_item_role      ON core.drug_ingredients (item_seq, role, display_order);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_ingr_raw_code       ON core.drug_ingredients (raw_code) WHERE raw_code <> '';
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_ingr_role_name      ON core.drug_ingredients (role, ingr_name);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_ingr_name_trgm      ON core.drug_ingredients USING GIN (ingr_name gin_trgm_ops);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_materials_name      ON core.drug_materials (ingr_name);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_disease_item        ON core.drug_disease_links (item_seq, match_score DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_disease_code        ON core.drug_disease_links (disease_code);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_mono_links_item     ON core.drug_monograph_links (item_seq, display_order);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_core_mono_links_key      ON core.drug_monograph_links (monograph_key);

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

CALL pg_temp.validate_table_checks('core.drug_sections'::regclass);
CALL pg_temp.validate_table_checks('core.drug_ingredients'::regclass);
CALL pg_temp.validate_table_checks('core.drug_materials'::regclass);
CALL pg_temp.validate_table_checks('core.drug_disease_links'::regclass);
CALL pg_temp.validate_table_checks('core.drug_monograph_links'::regclass);
CALL pg_temp.validate_table_checks('core.ingr_monograph_summaries'::regclass);

RESET lock_timeout;
RESET statement_timeout;
