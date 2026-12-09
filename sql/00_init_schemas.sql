-- =============================================================================
-- 00_init_schemas.sql : 확장 모듈 · 4-Schema 계층 · 공통 트리거 함수
-- -----------------------------------------------------------------------------
-- 요구 버전 : PostgreSQL 12+
-- 실행 방법 : psql -v ON_ERROR_STOP=1 -U yak -d yak -f sql/00_init_schemas.sql
-- =============================================================================

BEGIN;

SET LOCAL lock_timeout = '5s';

-- 1. 필수 확장 (트라이그램 유사 검색) 및 선택 확장 (pgvector)
CREATE EXTENSION IF NOT EXISTS pg_trgm;

DO $do$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_available_extensions WHERE name = 'vector') THEN
        CREATE EXTENSION IF NOT EXISTS vector;
    END IF;
END
$do$;

-- 2. Medallion 4-Schema 논리 계층 분리
CREATE SCHEMA IF NOT EXISTS ops;
CREATE SCHEMA IF NOT EXISTS src;
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS gold;

COMMENT ON SCHEMA ops  IS '파이프라인 실행 감사 로그 · 증분 워터마크 · WAP 품질 제어 계층';
COMMENT ON SCHEMA src  IS 'Silver 원천 계층 — 외부 API/파일 1:1 정형 테이블 (23종, 표준 영문 네이밍 + Soft Delete)';
COMMENT ON SCHEMA core IS '파생·정규화 계층 — 허가 원문 섹션 파싱 · KCD 상병 매핑 · FDA 모노그래프 브릿지·번역';
COMMENT ON SCHEMA gold IS '서빙 계층 — FastAPI 전용 Materialized View 및 표준 서빙 뷰 (앱 계정은 gold SELECT만 부여)';

-- 3. 공통 updated_at 자동 갱신 트리거 함수
--    트리거 WHEN (OLD.* IS DISTINCT FROM NEW.*) 와 함께 사용하여 실제 변경 행만 갱신
CREATE OR REPLACE FUNCTION ops.set_updated_at() RETURNS trigger AS $fn$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$fn$ LANGUAGE plpgsql;

COMMENT ON FUNCTION ops.set_updated_at() IS '실제 컬럼 값이 변경된 UPDATE에만 updated_at을 갱신하는 공통 트리거 함수';

COMMIT;
