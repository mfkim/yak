-- =============================================================================
-- 05_derived_tables.sql : 원천 파싱 · 관계 링크 · 파이프라인 운영 메타 테이블 (6종)
-- -----------------------------------------------------------------------------
-- 요구 버전 : PostgreSQL 12+ (프로젝트 기준 PostgreSQL 18)
-- 실행 방법 : psql -v ON_ERROR_STOP=1 -U yak -d yak -f sql/05_derived_tables.sql
--             (또는 psql -v ON_ERROR_STOP=1 -U yak -d yak < sql/05_derived_tables.sql)
--   ※ 주의  : 1) -v ON_ERROR_STOP=1 필수 (Phase 1 실패 시 Phase 2 진입 차단)
--             2) psql -1 / --single-transaction 금지 (Phase 2 CONCURRENTLY · \gexec 사용)
--             3) Alembic·Flyway 등 트랜잭션 래핑 도구 사용 시 Phase 1/2 파일 분리 필요
--             4) pg_temp 프로시저 생성을 위해 실행 롤에 DB TEMP 권한 필요 (기본 PUBLIC 허용)
--
-- 락 / 동시성 설계 원칙
--   [Phase 1] 테이블 · 누락 컬럼 · NOT VALID 제약 · 누락 트리거만 단일 트랜잭션 처리
--             - SET LOCAL lock_timeout = '5s'로 락 대기 폭주 대신 안전 실패(재실행 가능)
--             - 기존재 컬럼(pg_attribute)·제약(pg_constraint)·트리거(pg_trigger)는
--               사전 검사로 건너뛰어 재실행 시 DML 차단 락(ACCESS/SHARE ROW EXCLUSIVE) 회피
--             - COMMENT ON TABLE은 SHARE UPDATE EXCLUSIVE만 사용하므로 일반 DML과 비충돌
--   [Phase 2] 트랜잭션 외부(autocommit)에서 온라인 인덱스 정리·생성 및 테이블별 제약 검증
--             - [10~11] CIC/DROP CONCURRENTLY는 장기 트랜잭션 대기를 위해 timeout 해제(0)
--             - [12] VALIDATE CONSTRAINT 직전에 lock_timeout = '5s' 복원,
--                    테이블별 개별 CALL로 커밋·락 즉시 해제 (일반 DML 비차단, 타 DDL만 대기)
-- =============================================================================

-- =============================================================================
-- PHASE 1 : 메타데이터 DDL (테이블 · 누락 컬럼 · NOT VALID 제약 · 누락 트리거)
-- =============================================================================
BEGIN;

SET LOCAL lock_timeout = '5s';

-- -----------------------------------------------------------------------------
-- [0] 공통 updated_at 자동 갱신 트리거 함수
--     실제 컬럼 값이 바뀐 UPDATE(OLD.* IS DISTINCT FROM NEW.*)에만 동작
--     ※ ETL UPSERT 시 loaded_at은 유지하고 WHERE target.row_hash IS DISTINCT FROM EXCLUDED.row_hash 권장
-- -----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $fn$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$fn$ LANGUAGE plpgsql;

-- -----------------------------------------------------------------------------
-- [1] mfds_drug_sections : 식약처 허가사항(EE/UD/NB/PN) 섹션 구조화 및 신·간장애 발췌
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS mfds_drug_sections (
    item_seq         VARCHAR(20) NOT NULL,
    doc_type         VARCHAR(10) NOT NULL, -- 'EE'(효능), 'UD'(용법), 'NB'(주의사항), 'PN'(전문가용)
    section_seq      SMALLINT    NOT NULL, -- 문서 내 순서 (1부터 시작)
    section_code     VARCHAR(30) NOT NULL, -- 표준 섹션 코드 (WARNING, CONTRAINDICATION 등)
    section_group    VARCHAR(10) NOT NULL, -- 'SUMMARY' | 'DETAIL'
    section_title    TEXT        NOT NULL, -- 원문 소제목
    content          TEXT        NOT NULL, -- 섹션 본문
    has_renal_info   BOOLEAN     NOT NULL DEFAULT FALSE,
    has_hepatic_info BOOLEAN     NOT NULL DEFAULT FALSE,
    renal_snippet    TEXT,                 -- 신장애·투석·CrCl 관련 발췌 문단 (없으면 NULL, '' 금지)
    hepatic_snippet  TEXT,                 -- 간장애·간경변 관련 발췌 문단 (없으면 NULL, '' 금지)
    row_hash         TEXT,                 -- 변경 감지용 해시 (선택, ETL 채움)
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, doc_type, section_seq)
);

COMMENT ON TABLE mfds_drug_sections IS '식약처 허가 원문(EE/UD/NB/PN) 섹션 구조화 및 신·간장애 스니펫 파생 테이블';

-- -----------------------------------------------------------------------------
-- [2] mfds_drug_ingredients : 주성분·첨가제(main_item_ingr / ingr_name) 정규화 파싱
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS mfds_drug_ingredients (
    item_seq      VARCHAR(20) NOT NULL,
    role          VARCHAR(10) NOT NULL, -- 'MAIN'(주성분) | 'ADDITIVE'(첨가제)
    raw_code      VARCHAR(20) NOT NULL, -- 원료코드 (예: M040353, 없으면 '')
    ingr_name     TEXT        NOT NULL, -- 성분명
    display_order SMALLINT    NOT NULL, -- 표시 순서 (1부터 시작)
    row_hash      TEXT,
    loaded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, role, raw_code, ingr_name)
);

COMMENT ON TABLE mfds_drug_ingredients IS '식약처 허가 주성분·첨가제 및 원료코드(Mxxxxxx) 분리 파생 테이블';

-- -----------------------------------------------------------------------------
-- [3] mfds_drug_materials : 원료약품 및 분량(material_name) 항목별 정형 파싱
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS mfds_drug_materials (
    item_seq   VARCHAR(20) NOT NULL,
    seq_no     SMALLINT    NOT NULL, -- 항목 순번 (1부터 시작)
    total_qty  TEXT,                 -- 총량 (예: 1정(590밀리그램)중)
    ingr_name  TEXT        NOT NULL, -- 성분명
    amount     VARCHAR(100),         -- 분량 (예: 500 — '적량' 등 비숫자 값 포함)
    unit       VARCHAR(100),         -- 단위 (예: 밀리그램)
    standard   VARCHAR(100),         -- 규격 (예: KP, USP)
    ingr_info  TEXT,                 -- 성분정보 (예: 콜린산으로서 11.3mg)
    row_hash   TEXT,
    loaded_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, seq_no)
);

COMMENT ON TABLE mfds_drug_materials IS '식약처 원료약품 및 분량 원문(material_name) 정형 파생 테이블';

-- -----------------------------------------------------------------------------
-- [4] drug_disease_links : 효능·효과(EE) 기반 연관 상병코드(KCD) 자동 매핑
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS drug_disease_links (
    item_seq     VARCHAR(20) NOT NULL,
    sick_cd      VARCHAR(20) NOT NULL,
    matched_term TEXT        NOT NULL, -- 효능효과 본문에서 매칭된 상병명
    match_source VARCHAR(10) NOT NULL, -- 'PRIMARY'(대표명) | 'SYNONYM'(동의어)
    match_score  SMALLINT    NOT NULL, -- 매칭 가중치 (길이·대표명 우선순위)
    row_hash     TEXT,
    loaded_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, sick_cd)
);

COMMENT ON TABLE drug_disease_links IS '식약처 허가 효능·효과 텍스트 기반 연관 KCD 상병코드 매핑 테이블';

-- -----------------------------------------------------------------------------
-- [5] drug_monograph_links : 국내 품목(item_seq) ↔ 해외 FDA 모노그래프 연결 브릿지
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS drug_monograph_links (
    item_seq      VARCHAR(20)  NOT NULL,
    monograph_key VARCHAR(255) NOT NULL,
    raw_ingr_norm VARCHAR(255) NOT NULL,
    display_order SMALLINT     NOT NULL DEFAULT 1,
    row_hash      TEXT,
    loaded_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, monograph_key)
);

COMMENT ON TABLE drug_monograph_links IS '국내 품목(item_seq)과 OpenFDA 성분 모노그래프(ext_ingr_monographs) N:M 브릿지';

-- -----------------------------------------------------------------------------
-- [6] etl_run_logs : 일간/주간/월간 증분 워터마크 · 변경 건수 · WAP 감사 로그
--     ※ 종료 시 status(SUCCESS/FAILED/ROLLED_BACK)와 finished_at을 같은 UPDATE에서 동시 기록
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS etl_run_logs (
    run_id          BIGINT       GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    source_name     VARCHAR(64)  NOT NULL, -- 테이블명 또는 파이프라인 잡 이름
    run_mode        VARCHAR(20)  NOT NULL DEFAULT 'full', -- 'full' | 'daily' | 'weekly' | 'monthly' | 'replay'
    started_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    finished_at     TIMESTAMPTZ,
    duration_sec    NUMERIC(10, 2),
    watermark_from  VARCHAR(32),           -- 증분 조회 시작 기준일 (YYYYMMDD)
    watermark_to    VARCHAR(32),           -- 증분 조회 종료 기준일 (YYYYMMDD)
    api_total_count INTEGER,               -- API 응답 totalCount (건수 급감 WAP 검증용)
    rows_fetched    INTEGER      NOT NULL DEFAULT 0,
    rows_inserted   INTEGER      NOT NULL DEFAULT 0,
    rows_updated    INTEGER      NOT NULL DEFAULT 0,
    rows_unchanged  INTEGER      NOT NULL DEFAULT 0,
    rows_deleted    INTEGER      NOT NULL DEFAULT 0,
    bronze_path     TEXT,                  -- 기록된 Bronze .jsonl.gz 경로
    status          VARCHAR(20)  NOT NULL DEFAULT 'RUNNING', -- 'RUNNING' | 'SUCCESS' | 'FAILED' | 'ROLLED_BACK'
    error_message   TEXT
);

COMMENT ON TABLE etl_run_logs IS 'ETL 수집·증분 워터마크·변경 건수·WAP 품질 검증 실행 이력 로그';

-- -----------------------------------------------------------------------------
-- [7] 기존 운영 DB 컬럼 보강 (pg_attribute 사전 검사 -> 이미 존재하면 ALTER TABLE 생략)
--     ※ 기존 행의 updated_at 초기값은 컬럼 추가 시각(마이그레이션 시각)으로 설정됨
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t       TEXT;
    tbl_oid OID;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'mfds_drug_sections',
        'mfds_drug_ingredients',
        'mfds_drug_materials',
        'drug_disease_links',
        'drug_monograph_links'
    ]
    LOOP
        tbl_oid := to_regclass(format('%I', t));
        IF NOT EXISTS (
            SELECT 1 FROM pg_attribute
            WHERE attrelid = tbl_oid AND attname = 'row_hash' AND NOT attisdropped
        ) THEN
            EXECUTE format('ALTER TABLE %I ADD COLUMN row_hash TEXT', t);
        END IF;
        IF NOT EXISTS (
            SELECT 1 FROM pg_attribute
            WHERE attrelid = tbl_oid AND attname = 'updated_at' AND NOT attisdropped
        ) THEN
            EXECUTE format('ALTER TABLE %I ADD COLUMN updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()', t);
        END IF;
    END LOOP;
END
$do$;

-- -----------------------------------------------------------------------------
-- [8] CHECK 제약조건 NOT VALID 등록 (테이블 스캔 없음 · 기존재 제약 건너뜀)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    r RECORD;
BEGIN
    FOR r IN
        SELECT * FROM (VALUES
            ('mfds_drug_sections',    'ck_sections_doc_type',     $c$CHECK (doc_type IN ('EE', 'UD', 'NB', 'PN'))$c$),
            ('mfds_drug_sections',    'ck_sections_group',        $c$CHECK (section_group IN ('SUMMARY', 'DETAIL'))$c$),
            ('mfds_drug_sections',    'ck_sections_seq',          $c$CHECK (section_seq >= 1)$c$),
            ('mfds_drug_sections',    'ck_sections_renal_flag',   $c$CHECK ((NOT has_renal_info AND renal_snippet IS NULL)
                                                                            OR (has_renal_info AND renal_snippet IS NOT NULL AND btrim(renal_snippet) <> ''))$c$),
            ('mfds_drug_sections',    'ck_sections_hepatic_flag', $c$CHECK ((NOT has_hepatic_info AND hepatic_snippet IS NULL)
                                                                            OR (has_hepatic_info AND hepatic_snippet IS NOT NULL AND btrim(hepatic_snippet) <> ''))$c$),
            ('mfds_drug_ingredients', 'ck_ingr_role',             $c$CHECK (role IN ('MAIN', 'ADDITIVE'))$c$),
            ('mfds_drug_ingredients', 'ck_ingr_order',            $c$CHECK (display_order >= 1)$c$),
            ('mfds_drug_materials',   'ck_materials_seq',         $c$CHECK (seq_no >= 1)$c$),
            ('drug_disease_links',    'ck_disease_source',        $c$CHECK (match_source IN ('PRIMARY', 'SYNONYM'))$c$),
            ('drug_disease_links',    'ck_disease_score',         $c$CHECK (match_score >= 0)$c$),
            ('drug_monograph_links',  'ck_mono_order',            $c$CHECK (display_order >= 1)$c$),
            ('etl_run_logs',          'ck_etl_mode',              $c$CHECK (run_mode IN ('full', 'daily', 'weekly', 'monthly', 'replay'))$c$),
            ('etl_run_logs',          'ck_etl_status',            $c$CHECK (status IN ('RUNNING', 'SUCCESS', 'FAILED', 'ROLLED_BACK'))$c$),
            ('etl_run_logs',          'ck_etl_counts',            $c$CHECK (rows_fetched >= 0 AND rows_inserted >= 0 AND rows_updated >= 0
                                                                            AND rows_unchanged >= 0 AND rows_deleted >= 0
                                                                            AND (api_total_count IS NULL OR api_total_count >= 0)
                                                                            AND (duration_sec IS NULL OR duration_sec >= 0))$c$),
            ('etl_run_logs',          'ck_etl_time',              $c$CHECK (finished_at IS NULL OR finished_at >= started_at)$c$),
            ('etl_run_logs',          'ck_etl_running',           $c$CHECK ((status = 'RUNNING') = (finished_at IS NULL))$c$)
        ) AS t(tbl, cname, def)
    LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_constraint
            WHERE conname = r.cname AND conrelid = to_regclass(format('%I', r.tbl))
        ) THEN
            EXECUTE format('ALTER TABLE %I ADD CONSTRAINT %I %s NOT VALID', r.tbl, r.cname, r.def);
        END IF;
    END LOOP;
END
$do$;

-- -----------------------------------------------------------------------------
-- [9] updated_at 자동 갱신 트리거 (pg_trigger 사전 검사 -> 미존재 시에만 CREATE TRIGGER)
--     재실행 시 불필요한 SHARE ROW EXCLUSIVE 락(DML 쓰기 충돌) 완전 회피
--     ※ 추후 트리거 정의 변경 시 별도 마이그레이션에서 CREATE OR REPLACE TRIGGER 실행
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'mfds_drug_sections',
        'mfds_drug_ingredients',
        'mfds_drug_materials',
        'drug_disease_links',
        'drug_monograph_links'
    ]
    LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_trigger
            WHERE tgrelid = to_regclass(format('%I', t))
              AND tgname  = 'trg_' || t || '_updated_at'
              AND NOT tgisinternal
        ) THEN
            EXECUTE format(
                'CREATE TRIGGER %I BEFORE UPDATE ON %I
                 FOR EACH ROW WHEN (OLD.* IS DISTINCT FROM NEW.*)
                 EXECUTE FUNCTION set_updated_at()',
                'trg_' || t || '_updated_at', t
            );
        END IF;
    END LOOP;
END
$do$;

COMMIT;

-- =============================================================================
-- PHASE 2 : 온라인 인덱스 정리/생성 및 테이블별 제약 검증 (트랜잭션 외부 · autocommit)
-- =============================================================================

DO $do$
BEGIN
    IF NOT pg_has_role(current_user, 'pg_read_all_stats', 'USAGE') THEN
        RAISE EXCEPTION 'Phase 2 사전조건 실패: % 롤에 pg_read_all_stats(또는 슈퍼유저) 권한이 필요합니다.', current_user;
    END IF;
END
$do$;

-- CIC / DROP INDEX CONCURRENTLY는 선행 트랜잭션 종료를 기다려야 하므로 타임아웃 해제
SET lock_timeout = 0;
SET statement_timeout = 0;

-- -----------------------------------------------------------------------------
-- [10-0] 직전 실행 중단으로 남은 INVALID 인덱스 사전 정리 (psql \gexec)
--        현재 인덱스 빌드가 진행 중인 테이블(pg_stat_progress_create_index)은 제외
-- -----------------------------------------------------------------------------
SELECT format('DROP INDEX CONCURRENTLY IF EXISTS %s', i.indexrelid::regclass)
FROM pg_index i
WHERE NOT i.indisvalid
  AND NOT i.indisprimary
  AND i.indrelid IN (
      'mfds_drug_sections'::regclass,
      'mfds_drug_ingredients'::regclass,
      'mfds_drug_materials'::regclass,
      'drug_disease_links'::regclass,
      'drug_monograph_links'::regclass,
      'etl_run_logs'::regclass
  )
  AND NOT EXISTS (
      SELECT 1
      FROM pg_stat_progress_create_index p
      WHERE p.relid = i.indrelid
  )
\gexec

-- -----------------------------------------------------------------------------
-- [10] 온라인 인덱스 생성 (CONCURRENTLY -> 일반 DML 쓰기/읽기 차단 없음)
-- -----------------------------------------------------------------------------
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_sections_item_group ON mfds_drug_sections (item_seq, section_group, doc_type);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_sections_code       ON mfds_drug_sections (section_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_sections_renal      ON mfds_drug_sections (item_seq) WHERE has_renal_info;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_sections_hepatic    ON mfds_drug_sections (item_seq) WHERE has_hepatic_info;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_ingr_item_role      ON mfds_drug_ingredients (item_seq, role, display_order);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_ingr_raw_code       ON mfds_drug_ingredients (raw_code) WHERE raw_code <> '';
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_ingr_role_name      ON mfds_drug_ingredients (role, ingr_name);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_materials_name      ON mfds_drug_materials (ingr_name);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_disease_item        ON drug_disease_links (item_seq, match_score DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_disease_sick        ON drug_disease_links (sick_cd);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_mono_links_item     ON drug_monograph_links (item_seq, display_order);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_drug_mono_links_key      ON drug_monograph_links (monograph_key);

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_etl_run_logs_source_started ON etl_run_logs (source_name, started_at DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_etl_run_logs_started        ON etl_run_logs (started_at DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_etl_run_logs_last_success   ON etl_run_logs (source_name, finished_at DESC) WHERE status = 'SUCCESS';

-- -----------------------------------------------------------------------------
-- [11] 구버전 중복·대체 인덱스 온라인 제거 (신규 DB에서는 no-op)
-- -----------------------------------------------------------------------------
DROP INDEX CONCURRENTLY IF EXISTS idx_drug_materials_item;        -- PK (item_seq, seq_no) 선두 컬럼 중복
DROP INDEX CONCURRENTLY IF EXISTS idx_etl_run_logs_source_status; -- idx_etl_run_logs_source_started + last_success 로 대체

-- -----------------------------------------------------------------------------
-- [12] 테이블별 개별 CHECK 제약 온라인 검증 (락 대기 5s 안전장치 복원)
--      세션 임시 프로시저(pg_temp)로 테이블별 즉시 커밋·락 해제
-- -----------------------------------------------------------------------------
SET lock_timeout = '5s';

CREATE OR REPLACE PROCEDURE pg_temp.validate_table_checks(p_tbl regclass)
LANGUAGE plpgsql AS $proc$
DECLARE
    r RECORD;
BEGIN
    FOR r IN
        SELECT conname
        FROM pg_constraint
        WHERE contype = 'c'
          AND NOT convalidated
          AND conrelid = p_tbl
        ORDER BY conname
    LOOP
        BEGIN
            EXECUTE format('ALTER TABLE %s VALIDATE CONSTRAINT %I', p_tbl, r.conname);
        EXCEPTION WHEN check_violation THEN
            RAISE WARNING '기존 데이터가 제약 %.% 를 위반합니다 (NOT VALID 유지). 데이터 정리 후 재검증하세요.',
                p_tbl, r.conname;
        END;
    END LOOP;
END;
$proc$;

CALL pg_temp.validate_table_checks('mfds_drug_sections'::regclass);
CALL pg_temp.validate_table_checks('mfds_drug_ingredients'::regclass);
CALL pg_temp.validate_table_checks('mfds_drug_materials'::regclass);
CALL pg_temp.validate_table_checks('drug_disease_links'::regclass);
CALL pg_temp.validate_table_checks('drug_monograph_links'::regclass);
CALL pg_temp.validate_table_checks('etl_run_logs'::regclass);

RESET lock_timeout;
RESET statement_timeout;
