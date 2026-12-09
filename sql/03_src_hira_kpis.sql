-- =============================================================================
-- 03_src_hira_kpis.sql : 국내 심평원 Open API 4종 + KPIS CSV 1종 (src 스키마, 총 99컬럼)
-- -----------------------------------------------------------------------------
-- 요구 버전 : PostgreSQL 12+
-- 실행 방법 : psql -v ON_ERROR_STOP=1 -U yak -d yak -f sql/03_src_hira_kpis.sql
--   ※ 주의  : -v ON_ERROR_STOP=1 필수, psql -1 / --single-transaction 금지
-- =============================================================================

-- =============================================================================
-- PHASE 1 : 테이블 5종 · 주석 · NOT VALID 제약 · 트리거
-- =============================================================================
BEGIN;

SET LOCAL lock_timeout = '5s';

-- -----------------------------------------------------------------------------
-- [1] src.hira_dgamt : 심평원 약가기준정보 마스터 (15054445/getDgamtList)
--     XML 19키 + 증분메타 5 = 24컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.hira_dgamt (
    edi_code                VARCHAR(9)  NOT NULL,
    apply_start_date        DATE        NOT NULL,
    item_name               TEXT        NOT NULL,
    entp_name               TEXT,
    ingr_code               VARCHAR(20),
    meft_div_no             VARCHAR(10),
    route                   VARCHAR(20),
    spec                    VARCHAR(50),
    unit                    VARCHAR(30),
    max_price               BIGINT,
    pay_type                VARCHAR(20),
    etc_otc                 VARCHAR(20),
    subst_possible_type     VARCHAR(30),
    low_price_ess_type      VARCHAR(30),
    low_price_ess_add_price BIGINT,
    opt_compound_type       VARCHAR(50),
    prev_edi_code           VARCHAR(20),
    next_edi_code           VARCHAR(20),
    sell_expect_date        DATE,
    row_hash                VARCHAR(64) NOT NULL,
    first_seen_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted              BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at              TIMESTAMPTZ,
    PRIMARY KEY (edi_code, apply_start_date)
);

COMMENT ON TABLE  src.hira_dgamt IS '심평원 약가기준정보 마스터 (15054445/getDgamtList, SCD Type 2 이력)';
COMMENT ON COLUMN src.hira_dgamt.edi_code                IS '원천: mdsCd (9자리 제품코드, 앞자리 0 보존)';
COMMENT ON COLUMN src.hira_dgamt.apply_start_date        IS '원천: adtStaDd (적용시작일자)';
COMMENT ON COLUMN src.hira_dgamt.item_name               IS '원천: itmNm (품목명)';
COMMENT ON COLUMN src.hira_dgamt.entp_name               IS '원천: mnfEntpNm (제조업체명)';
COMMENT ON COLUMN src.hira_dgamt.ingr_code               IS '원천: gnlNmCd (9자리 주성분코드)';
COMMENT ON COLUMN src.hira_dgamt.meft_div_no             IS '원천: meftDivNo (3자리 약효분류번호)';
COMMENT ON COLUMN src.hira_dgamt.route                   IS '원천: injcPthNm (투여경로명)';
COMMENT ON COLUMN src.hira_dgamt.spec                    IS '원천: nomNm (규격명)';
COMMENT ON COLUMN src.hira_dgamt.max_price               IS '원천: mxCprc (상한가)';
COMMENT ON COLUMN src.hira_dgamt.pay_type                IS '원천: payTpNm (급여구분명)';
COMMENT ON COLUMN src.hira_dgamt.etc_otc                 IS '원천: spcGnlTpNm (전문일반구분명)';
COMMENT ON COLUMN src.hira_dgamt.subst_possible_type     IS '원천: sbstPsblTpNm (대체가능구분명)';
COMMENT ON COLUMN src.hira_dgamt.low_price_ess_type      IS '원천: lprcEssTpNm (저가필수구분명)';
COMMENT ON COLUMN src.hira_dgamt.low_price_ess_add_price IS '원천: lprcEssAddcCuprc (저가필수가산금액)';
COMMENT ON COLUMN src.hira_dgamt.opt_compound_type       IS '원천: optCpmdImplTpNm (임의조제구분)';
COMMENT ON COLUMN src.hira_dgamt.prev_edi_code           IS '원천: chgBfMdsCd (변경전 제품코드)';
COMMENT ON COLUMN src.hira_dgamt.next_edi_code           IS '원천: chgAfMdsCd (변경후 제품코드)';
COMMENT ON COLUMN src.hira_dgamt.sell_expect_date        IS '원천: sellEptDd (판매예정일자)';

-- -----------------------------------------------------------------------------
-- [2] src.hira_ingr_master : 심평원 의약품 성분·약효 마스터 (15021027)
--     XML 8키 + GENERATED 4 + 증분메타 5 = 17컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.hira_ingr_master (
    ingr_code      VARCHAR(20) NOT NULL,
    ingr_name      TEXT        NOT NULL,
    quantity_text  TEXT        NOT NULL DEFAULT '',
    unit_name      TEXT        NOT NULL DEFAULT '',
    meft_div_no    VARCHAR(10),
    div_name       TEXT,
    route          TEXT,
    form_name      TEXT,
    ingr_base_code VARCHAR(4)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 1 FOR 4)) STORED,
    strength_code  VARCHAR(2)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 5 FOR 2)) STORED,
    route_code     VARCHAR(1)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 7 FOR 1)) STORED,
    form_code      VARCHAR(2)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 8 FOR 2)) STORED,
    row_hash       VARCHAR(64) NOT NULL,
    first_seen_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted     BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at     TIMESTAMPTZ,
    PRIMARY KEY (ingr_code, ingr_name, quantity_text, unit_name)
);

COMMENT ON TABLE  src.hira_ingr_master IS '심평원 의약품 성분·약효 마스터 (15021027/getMajorCmpnNmCdList)';
COMMENT ON COLUMN src.hira_ingr_master.ingr_code     IS '원천: gnlNmCd (9자리 일반명코드)';
COMMENT ON COLUMN src.hira_ingr_master.ingr_name     IS '원천: gnlNm (영문 일반명)';
COMMENT ON COLUMN src.hira_ingr_master.quantity_text IS '원천: iqtyTxt (함량, 공란은 빈문자열)';
COMMENT ON COLUMN src.hira_ingr_master.unit_name     IS '원천: unit (단위, 공란은 빈문자열)';
COMMENT ON COLUMN src.hira_ingr_master.meft_div_no   IS '원천: meftDivNo (3자리 복지부 약효분류번호)';
COMMENT ON COLUMN src.hira_ingr_master.div_name      IS '원천: divNm (약효분류명)';
COMMENT ON COLUMN src.hira_ingr_master.route         IS '원천: injcPthCdNm (투여경로)';
COMMENT ON COLUMN src.hira_ingr_master.form_name     IS '원천: fomnTpCdNm (제형명)';

-- -----------------------------------------------------------------------------
-- [3] src.hira_atc_master : 심평원 WHO ATC 코드 매핑 (15118958 odcloud)
--     API 7키 + GENERATED 4 + 증분메타 5 = 16컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.hira_atc_master (
    edi_code      VARCHAR(20) NOT NULL,
    atc_code      VARCHAR(20) NOT NULL,
    atc_name      TEXT,
    ingr_code     VARCHAR(20),
    meft_div_no   VARCHAR(20),
    item_name     TEXT,
    entp_name     TEXT,
    atc_lvl1      VARCHAR(1)  GENERATED ALWAYS AS (LEFT(atc_code, 1)) STORED,
    atc_lvl2      VARCHAR(3)  GENERATED ALWAYS AS (LEFT(atc_code, 3)) STORED,
    atc_lvl3      VARCHAR(4)  GENERATED ALWAYS AS (LEFT(atc_code, 4)) STORED,
    atc_lvl4      VARCHAR(5)  GENERATED ALWAYS AS (LEFT(atc_code, 5)) STORED,
    row_hash      VARCHAR(64) NOT NULL,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted    BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at    TIMESTAMPTZ,
    PRIMARY KEY (edi_code, atc_code)
);

COMMENT ON TABLE  src.hira_atc_master IS '심평원 의약품 주성분별 WHO ATC 코드 매핑 (odcloud 15118958)';
COMMENT ON COLUMN src.hira_atc_master.edi_code    IS '원천: 제품코드 (9자리 zfill 복원)';
COMMENT ON COLUMN src.hira_atc_master.atc_code    IS '원천: ATC코드 (5자리 또는 7자리)';
COMMENT ON COLUMN src.hira_atc_master.meft_div_no IS '원천: 식약분류 (3자리)';

-- -----------------------------------------------------------------------------
-- [4] src.hira_disease_master : 심평원 KCD 상병마스터 (15067467 odcloud)
--     API 13키 + GENERATED 1 + 증분메타 5 = 19컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.hira_disease_master (
    disease_code      VARCHAR(20) PRIMARY KEY,
    disease_cat3      VARCHAR(3)  GENERATED ALWAYS AS (LEFT(disease_code, 3)) STORED,
    disease_kor_name  TEXT        NOT NULL,
    disease_eng_name  TEXT,
    synonyms_kor      TEXT,
    synonyms_eng      TEXT,
    alias_count       INTEGER     NOT NULL DEFAULT 0,
    complete_flag     VARCHAR(10),
    main_disease_flag VARCHAR(20),
    sex_type          VARCHAR(20),
    min_age           VARCHAR(20),
    max_age           VARCHAR(20),
    med_type          VARCHAR(30),
    infect_type       VARCHAR(30),
    row_hash          VARCHAR(64) NOT NULL,
    first_seen_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted        BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at        TIMESTAMPTZ
);

COMMENT ON TABLE  src.hira_disease_master IS '심평원 KCD 상병마스터 (odcloud 15067467, 동일 상병코드 동의어 병합)';
COMMENT ON COLUMN src.hira_disease_master.disease_code      IS '원천: 상병기호 (KCD 코드)';
COMMENT ON COLUMN src.hira_disease_master.disease_kor_name  IS '원천: 한글명 (대표명)';
COMMENT ON COLUMN src.hira_disease_master.disease_eng_name  IS '원천: 영문명 (대표명)';
COMMENT ON COLUMN src.hira_disease_master.synonyms_kor      IS '원천: 한글 동의어·포함용어 (| 구분 병합)';
COMMENT ON COLUMN src.hira_disease_master.synonyms_eng      IS '원천: 영문 동의어·포함용어 (| 구분 병합)';
COMMENT ON COLUMN src.hira_disease_master.complete_flag     IS '원천: 완전코드구분';
COMMENT ON COLUMN src.hira_disease_master.main_disease_flag IS '원천: 주상병사용구분';
COMMENT ON COLUMN src.hira_disease_master.med_type          IS '원천: 양한방구분';
COMMENT ON COLUMN src.hira_disease_master.infect_type       IS '원천: 법정감염병구분';

-- -----------------------------------------------------------------------------
-- [5] src.kpis_standard_codes : KPIS 의약품 표준코드 월간 목록 (유일 로컬 CSV 원천)
--     CSV/파생 18키 + 증분메타 5 = 23컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.kpis_standard_codes (
    kd_barcode              VARCHAR(13) NOT NULL,
    apply_start_date        DATE        NOT NULL,
    apply_end_date          DATE        NOT NULL,
    edi_code                VARCHAR(9)  NOT NULL,
    item_seq                VARCHAR(20) NOT NULL,
    std_name                TEXT        NOT NULL,
    transfer_start_date     DATE,
    transfer_end_date       DATE,
    pack_total_qty          INTEGER,
    max_price               BIGINT,
    pay_type_code           VARCHAR(2),
    is_safety_otc           BOOLEAN,
    etc_otc_code            VARCHAR(2),
    is_special_drug         BOOLEAN,
    mfds_cancel_date        DATE,
    serial_excl_code        VARCHAR(2),
    serial_excl_reason_code VARCHAR(4),
    reader_type_code        VARCHAR(2),
    row_hash                VARCHAR(64) NOT NULL,
    first_seen_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted              BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at              TIMESTAMPTZ,
    PRIMARY KEY (kd_barcode, apply_start_date)
);

COMMENT ON TABLE  src.kpis_standard_codes IS '심평원 KPIS 의약품 표준코드 월간 목록 CSV (SCD Type 2 이력 · item_seq↔edi_code 브릿지)';
COMMENT ON COLUMN src.kpis_standard_codes.kd_barcode       IS '원천 CSV: 표준코드 (13자리 바코드)';
COMMENT ON COLUMN src.kpis_standard_codes.edi_code         IS 'ETL 파생: 표준코드[3:12] (9자리 보험코드)';
COMMENT ON COLUMN src.kpis_standard_codes.item_seq         IS '원천 CSV: 품목기준코드';
COMMENT ON COLUMN src.kpis_standard_codes.pay_type_code    IS '원천 CSV: 급여/비급여구분 (0:급여, 9:비급여)';
COMMENT ON COLUMN src.kpis_standard_codes.etc_otc_code     IS '원천 CSV: 일반/전문구분 (1:일반, 2:전문, 3:기타)';

-- -----------------------------------------------------------------------------
-- 공통 및 도메인 CHECK 제약조건 NOT VALID 등록 (15개: 공통 10 + 도메인 5)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t       TEXT;
    tbl_oid OID;
    r       RECORD;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'hira_dgamt', 'hira_ingr_master', 'hira_atc_master',
        'hira_disease_master', 'kpis_standard_codes'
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
            ('hira_dgamt',          'ck_hira_dgamt_max_price',  $c$CHECK (max_price IS NULL OR max_price >= 0)$c$),
            ('hira_dgamt',          'ck_hira_dgamt_add_price',  $c$CHECK (low_price_ess_add_price IS NULL OR low_price_ess_add_price >= 0)$c$),
            ('hira_disease_master', 'ck_hira_disease_aliases',  $c$CHECK (alias_count >= 0)$c$),
            ('kpis_standard_codes', 'ck_kpis_pack_qty',         $c$CHECK (pack_total_qty IS NULL OR pack_total_qty >= 0)$c$),
            ('kpis_standard_codes', 'ck_kpis_max_price',        $c$CHECK (max_price IS NULL OR max_price >= 0)$c$)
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
-- 공통 updated_at 자동 갱신 트리거 (5종)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t         TEXT;
    tbl_oid   OID;
    when_cond TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'hira_dgamt', 'hira_ingr_master', 'hira_atc_master',
        'hira_disease_master', 'kpis_standard_codes'
    ]
    LOOP
        tbl_oid := to_regclass(format('%I.%I', 'src', t));
        IF NOT EXISTS (
            SELECT 1 FROM pg_trigger
            WHERE tgrelid = tbl_oid
              AND tgname  = 'trg_' || t || '_updated_at'
              AND NOT tgisinternal
        ) THEN
            -- GENERATED 컬럼(STORED/VIRTUAL)과 updated_at을 제외한 실제 데이터 컬럼만 비교
            SELECT string_agg(
                format('OLD.%I IS DISTINCT FROM NEW.%I', attname, attname),
                ' OR '
                ORDER BY CASE WHEN attname = 'row_hash' THEN 0 ELSE attnum END
            )
            INTO when_cond
            FROM pg_attribute
            WHERE attrelid = tbl_oid
              AND attnum > 0
              AND NOT attisdropped
              AND attgenerated = ''
              AND attname <> 'updated_at';

            EXECUTE format(
                'CREATE TRIGGER %I BEFORE UPDATE ON src.%I
                 FOR EACH ROW WHEN (%s)
                 EXECUTE FUNCTION ops.set_updated_at()',
                'trg_' || t || '_updated_at', t, when_cond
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
      'src.hira_dgamt'::regclass,
      'src.hira_ingr_master'::regclass,
      'src.hira_atc_master'::regclass,
      'src.hira_disease_master'::regclass,
      'src.kpis_standard_codes'::regclass
  )
  AND NOT EXISTS (SELECT 1 FROM pg_stat_progress_create_index p WHERE p.relid = i.indrelid)
\gexec

-- [1] hira_dgamt
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_dgamt_ingr         ON src.hira_dgamt (ingr_code) WHERE ingr_code IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_dgamt_pay_type     ON src.hira_dgamt (pay_type);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_dgamt_apply_date   ON src.hira_dgamt (apply_start_date DESC);

-- [2] hira_ingr_master
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_ingr_base_code     ON src.hira_ingr_master (ingr_base_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_ingr_meft_div      ON src.hira_ingr_master (meft_div_no);

-- [3] hira_atc_master
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_atc_code           ON src.hira_atc_master (atc_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_atc_lvl4           ON src.hira_atc_master (atc_lvl4);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_atc_ingr           ON src.hira_atc_master (ingr_code) WHERE ingr_code IS NOT NULL;

-- [4] hira_disease_master (검색용 트라이그램 인덱스 포함)
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_disease_cat3       ON src.hira_disease_master (disease_cat3);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_disease_kor_trgm   ON src.hira_disease_master USING GIN (disease_kor_name gin_trgm_ops);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_disease_eng_trgm   ON src.hira_disease_master USING GIN (disease_eng_name gin_trgm_ops);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_hira_disease_syn_trgm   ON src.hira_disease_master USING GIN (synonyms_kor gin_trgm_ops);

-- [5] kpis_standard_codes (item_seq ↔ edi_code 브릿지 고속 조인)
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_kpis_item_edi           ON src.kpis_standard_codes (item_seq, edi_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_kpis_edi_code           ON src.kpis_standard_codes (edi_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_kpis_apply_end          ON src.kpis_standard_codes (apply_end_date DESC);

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

CALL pg_temp.validate_table_checks('src.hira_dgamt'::regclass);
CALL pg_temp.validate_table_checks('src.hira_ingr_master'::regclass);
CALL pg_temp.validate_table_checks('src.hira_atc_master'::regclass);
CALL pg_temp.validate_table_checks('src.hira_disease_master'::regclass);
CALL pg_temp.validate_table_checks('src.kpis_standard_codes'::regclass);

RESET lock_timeout;
RESET statement_timeout;
