-- =============================================================================
-- 04c_src_ext_atc.sql : WHO ATC 계층 분류 사전
--                       Level 1~4 (NIH NLM RxClass) + Level 5 보강 (Wikidata CC0 1.0)
-- -----------------------------------------------------------------------------
-- 요구 버전 : PostgreSQL 12+
-- 실행 방법 : psql -v ON_ERROR_STOP=1 -U yak -d yak -f sql/04c_src_ext_atc.sql
--   ※ 주의  : -v ON_ERROR_STOP=1 필수, psql -1 / --single-transaction 금지
-- =============================================================================

-- =============================================================================
-- PHASE 1 : 테이블 · 주석 · NOT VALID 제약 · updated_at 트리거
-- =============================================================================
BEGIN;

SET LOCAL lock_timeout = '5s';

CREATE TABLE IF NOT EXISTS src.ext_atc_classes (
    atc_code        VARCHAR(10)  PRIMARY KEY,
    atc_level       SMALLINT     NOT NULL,
    parent_code     VARCHAR(10),
    atc_name_en     TEXT         NOT NULL,
    atc_name_ko     TEXT,
    source_system   VARCHAR(30)  NOT NULL DEFAULT 'NLM_RXCLASS',
    row_hash        VARCHAR(64)  NOT NULL,
    first_seen_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN      NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ
);

COMMENT ON TABLE  src.ext_atc_classes               IS 'WHO ATC 계층 분류 사전 (Level 1~4: NLM RxClass, Level 5 보강: Wikidata CC0 1.0)';
COMMENT ON COLUMN src.ext_atc_classes.atc_code      IS 'ATC 분류 코드 (1/3/4/5/7자리)';
COMMENT ON COLUMN src.ext_atc_classes.atc_level     IS 'ATC 계층 단계 (1: 해부학적 주군, 2: 치료학적 부군, 3: 약리학적 소군, 4: 화학적 소군, 5: 화학물질명)';
COMMENT ON COLUMN src.ext_atc_classes.parent_code   IS '직계 상위 ATC 코드 (Level 1은 NULL)';
COMMENT ON COLUMN src.ext_atc_classes.atc_name_en   IS '영문 분류명';
COMMENT ON COLUMN src.ext_atc_classes.atc_name_ko   IS '국문 분류명 (향후 확장용)';
COMMENT ON COLUMN src.ext_atc_classes.source_system IS '수집 원천 식별자 (NLM_RXCLASS | WIKIDATA)';

ALTER TABLE src.ext_atc_classes
    DROP CONSTRAINT IF EXISTS ck_ext_atc_classes_level;

ALTER TABLE src.ext_atc_classes
    ADD CONSTRAINT ck_ext_atc_classes_level
    CHECK (atc_level BETWEEN 1 AND 5) NOT VALID;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_ext_atc_classes_row_hash') THEN
        ALTER TABLE src.ext_atc_classes
            ADD CONSTRAINT ck_ext_atc_classes_row_hash
            CHECK (row_hash ~ '^[0-9a-f]{64}$') NOT VALID;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_ext_atc_classes_soft_del') THEN
        ALTER TABLE src.ext_atc_classes
            ADD CONSTRAINT ck_ext_atc_classes_soft_del
            CHECK (
                (NOT is_deleted AND deleted_at IS NULL)
                OR (is_deleted AND deleted_at IS NOT NULL)
            ) NOT VALID;
    END IF;
END
$$;

DROP TRIGGER IF EXISTS trg_ext_atc_classes_updated_at ON src.ext_atc_classes;
CREATE TRIGGER trg_ext_atc_classes_updated_at
    BEFORE UPDATE ON src.ext_atc_classes
    FOR EACH ROW
    WHEN (
        OLD.row_hash         IS DISTINCT FROM NEW.row_hash
        OR OLD.atc_code      IS DISTINCT FROM NEW.atc_code
        OR OLD.atc_level     IS DISTINCT FROM NEW.atc_level
        OR OLD.parent_code   IS DISTINCT FROM NEW.parent_code
        OR OLD.atc_name_en   IS DISTINCT FROM NEW.atc_name_en
        OR OLD.atc_name_ko   IS DISTINCT FROM NEW.atc_name_ko
        OR OLD.source_system IS DISTINCT FROM NEW.source_system
        OR OLD.first_seen_at IS DISTINCT FROM NEW.first_seen_at
        OR OLD.is_deleted    IS DISTINCT FROM NEW.is_deleted
        OR OLD.deleted_at    IS DISTINCT FROM NEW.deleted_at
    )
    EXECUTE FUNCTION ops.set_updated_at();

COMMIT;

-- =============================================================================
-- PHASE 2 : 인덱스 (CONCURRENTLY) 및 제약 VALIDATE
-- =============================================================================
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ext_atc_level
    ON src.ext_atc_classes (atc_level)
    WHERE NOT is_deleted;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_ext_atc_parent
    ON src.ext_atc_classes (parent_code)
    WHERE parent_code IS NOT NULL AND NOT is_deleted;

SET lock_timeout = '5s';

ALTER TABLE src.ext_atc_classes VALIDATE CONSTRAINT ck_ext_atc_classes_level;
ALTER TABLE src.ext_atc_classes VALIDATE CONSTRAINT ck_ext_atc_classes_row_hash;
ALTER TABLE src.ext_atc_classes VALIDATE CONSTRAINT ck_ext_atc_classes_soft_del;

RESET lock_timeout;
