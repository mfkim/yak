-- =============================================================================
-- 04b_src_nedrug.sql : 의약품안전나라(nedrug) 보강 원천 테이블 3종 (src 스키마)
-- -----------------------------------------------------------------------------
-- 원칙     : 기존 src.mfds_* OpenAPI 테이블과 완전 격리 (FK 미강제, Fail-Open)
-- 요구 버전 : PostgreSQL 12+
-- 실행 방법 : psql -v ON_ERROR_STOP=1 -U yak -d yak -f sql/04b_src_nedrug.sql
--   ※ 주의  : -v ON_ERROR_STOP=1 필수, psql -1 / --single-transaction 금지
-- =============================================================================

-- =============================================================================
-- PHASE 1 : 테이블 3종 · 주석 · NOT VALID 제약 · 트리거
-- =============================================================================
BEGIN;

SET LOCAL lock_timeout = '5s';

-- -----------------------------------------------------------------------------
-- [1] src.nedrug_item_enrichment : 품목 단위 안전나라 보강 메타 & Sanitized HTML
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.nedrug_item_enrichment (
    item_seq            VARCHAR(20) PRIMARY KEY,
    is_rmp_target       BOOLEAN,
    rmp_summary         TEXT,
    unit_weight_text    TEXT,
    pack_detail_text    TEXT,
    insert_pdf_url      TEXT,
    eguide_video_url    TEXT,
    ee_html             TEXT,
    ud_html             TEXT,
    nb_html             TEXT,
    has_html_table      BOOLEAN     NOT NULL DEFAULT FALSE,
    source_cache_ts     VARCHAR(64),
    source_url          TEXT,
    http_status         SMALLINT,
    status              VARCHAR(20) NOT NULL DEFAULT 'OK',
    error_message       TEXT,
    last_checked_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    row_hash            VARCHAR(64) NOT NULL,
    first_seen_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted          BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at          TIMESTAMPTZ
);

COMMENT ON TABLE  src.nedrug_item_enrichment IS '의약품안전나라 상세페이지 보강 메타 및 nh3 살균 허가원문 HTML';
COMMENT ON COLUMN src.nedrug_item_enrichment.is_rmp_target    IS 'RMP(위해성관리계획) 대상 여부';
COMMENT ON COLUMN src.nedrug_item_enrichment.unit_weight_text IS '원료약품 및 분량 기준 총중량 원문 (예: 1정(589.3 밀리그램) 중)';
COMMENT ON COLUMN src.nedrug_item_enrichment.has_html_table   IS 'ee/ud/nb Sanitized HTML 내 <table> 포함 여부';
COMMENT ON COLUMN src.nedrug_item_enrichment.source_cache_ts  IS '안전나라 getItemDetailCache updateTs 원문 (증분 스킵 비교용)';
COMMENT ON COLUMN src.nedrug_item_enrichment.status           IS 'OK | NOT_FOUND | PARSE_WARN | ERROR';

-- -----------------------------------------------------------------------------
-- [2] src.nedrug_production_records : 연도별 완제의약품 생산실적 (단위: 천원)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.nedrug_production_records (
    item_seq                VARCHAR(20) NOT NULL,
    prod_year               SMALLINT    NOT NULL,
    prod_amount_thousand    BIGINT      NOT NULL,
    source_channel          VARCHAR(20) NOT NULL DEFAULT 'nedrug_page',
    row_hash                VARCHAR(64) NOT NULL,
    first_seen_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted              BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at              TIMESTAMPTZ,
    PRIMARY KEY (item_seq, prod_year)
);

COMMENT ON TABLE  src.nedrug_production_records IS '의약품안전나라/식약처 연도별 품목 생산실적 (단위: 천원)';
COMMENT ON COLUMN src.nedrug_production_records.prod_amount_thousand IS '해당 연도 생산실적 금액 (단위: 천원)';
COMMENT ON COLUMN src.nedrug_production_records.source_channel       IS 'mfds_bulk | nedrug_page | nedrug_excel';

-- -----------------------------------------------------------------------------
-- [3] src.nedrug_change_history : 문서별·전체 허가 변경이력 타임라인
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.nedrug_change_history (
    change_key          VARCHAR(64) PRIMARY KEY,
    item_seq            VARCHAR(20) NOT NULL,
    doc_scope           VARCHAR(16) NOT NULL,
    change_date         DATE,
    change_date_raw     VARCHAR(40),
    change_type         TEXT,
    change_summary      TEXT,
    detail_url          TEXT,
    row_hash            VARCHAR(64) NOT NULL,
    first_seen_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted          BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at          TIMESTAMPTZ
);

COMMENT ON TABLE  src.nedrug_change_history IS '의약품안전나라 품목별·문서별 허가 변경이력 시계열';
COMMENT ON COLUMN src.nedrug_change_history.change_key IS 'SHA-256(item_seq|doc_scope|change_date_raw|change_type|change_summary)';
COMMENT ON COLUMN src.nedrug_change_history.doc_scope  IS 'ALL | EE | UD | NB';

-- -----------------------------------------------------------------------------
-- 공통 및 도메인 CHECK 제약조건 NOT VALID 등록 (11개: 공통 6 + 도메인 5)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t       TEXT;
    tbl_oid OID;
    r       RECORD;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'nedrug_item_enrichment',
        'nedrug_production_records',
        'nedrug_change_history'
    ]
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
            ('nedrug_item_enrichment',    'ck_nedrug_enrich_status',   $c$CHECK (status IN ('OK', 'NOT_FOUND', 'PARSE_WARN', 'ERROR'))$c$),
            ('nedrug_production_records', 'ck_nedrug_prod_year',       $c$CHECK (prod_year BETWEEN 1990 AND 2100)$c$),
            ('nedrug_production_records', 'ck_nedrug_prod_amount',     $c$CHECK (prod_amount_thousand >= 0)$c$),
            ('nedrug_production_records', 'ck_nedrug_prod_channel',    $c$CHECK (source_channel IN ('mfds_bulk', 'nedrug_page', 'nedrug_excel'))$c$),
            ('nedrug_change_history',     'ck_nedrug_change_scope',    $c$CHECK (doc_scope IN ('ALL', 'EE', 'UD', 'NB'))$c$)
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
-- 공통 updated_at 자동 갱신 트리거 (3종)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'nedrug_item_enrichment',
        'nedrug_production_records',
        'nedrug_change_history'
    ]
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
      'src.nedrug_item_enrichment'::regclass,
      'src.nedrug_production_records'::regclass,
      'src.nedrug_change_history'::regclass
  )
  AND NOT EXISTS (SELECT 1 FROM pg_stat_progress_create_index p WHERE p.relid = i.indrelid)
\gexec

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_nedrug_enrich_checked_at
    ON src.nedrug_item_enrichment (last_checked_at ASC)
    WHERE NOT is_deleted;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_nedrug_enrich_status
    ON src.nedrug_item_enrichment (status, last_checked_at ASC)
    WHERE NOT is_deleted;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_nedrug_enrich_rmp
    ON src.nedrug_item_enrichment (item_seq)
    WHERE is_rmp_target IS TRUE AND NOT is_deleted;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_nedrug_prod_item_year
    ON src.nedrug_production_records (item_seq, prod_year DESC)
    WHERE NOT is_deleted;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_nedrug_prod_year_amount
    ON src.nedrug_production_records (prod_year DESC, prod_amount_thousand DESC)
    WHERE NOT is_deleted;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_nedrug_change_item_date
    ON src.nedrug_change_history (item_seq, change_date DESC NULLS LAST, doc_scope)
    WHERE NOT is_deleted;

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

CALL pg_temp.validate_table_checks('src.nedrug_item_enrichment'::regclass);
CALL pg_temp.validate_table_checks('src.nedrug_production_records'::regclass);
CALL pg_temp.validate_table_checks('src.nedrug_change_history'::regclass);

RESET lock_timeout;
RESET statement_timeout;
