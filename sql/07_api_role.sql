-- FastAPI 전용 읽기 전용 계정(yak_api) 생성 및 gold 스키마 한정 권한 부여
-- 실행 예: psql -U yak -d yak -v api_pw="$API_DB_PASSWORD" -f sql/07_api_role.sql

SELECT format('CREATE ROLE yak_api LOGIN PASSWORD %L', :'api_pw')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'yak_api') \gexec

SELECT format('ALTER ROLE yak_api WITH LOGIN PASSWORD %L', :'api_pw') \gexec

-- DB 접속 및 스키마 격리
REVOKE ALL ON DATABASE yak FROM yak_api;
GRANT CONNECT ON DATABASE yak TO yak_api;

REVOKE ALL ON SCHEMA ops, src, core, public FROM yak_api;
GRANT USAGE ON SCHEMA gold TO yak_api;
GRANT SELECT ON ALL TABLES IN SCHEMA gold TO yak_api;

-- 향후 gold 스키마에 뷰/마트가 추가되어도 자동 SELECT 권한 부여
ALTER DEFAULT PRIVILEGES FOR ROLE yak IN SCHEMA gold
    GRANT SELECT ON TABLES TO yak_api;

-- 계정 레벨 안전 가드: 읽기 전용 트랜잭션 기본값 + 쿼리 타임아웃 10초
ALTER ROLE yak_api SET search_path = gold, public;
ALTER ROLE yak_api SET default_transaction_read_only = on;
ALTER ROLE yak_api SET statement_timeout = '10s';
