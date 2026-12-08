-- =============================================================================
-- Layer 1 (HIRA & KPIS): 심평원 Open API 4종 + KPIS 표준코드 CSV 1종 (총 79컬럼)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- [15] hira_dgamt : 심평원 약가기준정보 (15054445, XML 19키 + loaded_at = 20)
-- -----------------------------------------------------------------------------
CREATE TABLE hira_dgamt (
    edi_code           VARCHAR(9)  NOT NULL,
    apply_start_date   DATE        NOT NULL,
    item_name          TEXT        NOT NULL,
    entp_name          TEXT,
    ingr_code          VARCHAR(20),
    meft_div_no        VARCHAR(10),
    route              VARCHAR(20),
    spec               VARCHAR(50),
    unit               VARCHAR(30),
    max_price          BIGINT,
    pay_type           VARCHAR(20),
    etc_otc            VARCHAR(20),
    sbst_psbl_type     VARCHAR(30),
    lprc_ess_type      VARCHAR(30),
    lprc_ess_add_price BIGINT,
    opt_cpmd_type      VARCHAR(50),
    prev_edi_code      VARCHAR(20),
    next_edi_code      VARCHAR(20),
    sell_expect_date   DATE,
    loaded_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (edi_code, apply_start_date)
);

CREATE INDEX idx_hira_dgamt_ingr_code     ON hira_dgamt (ingr_code);
CREATE INDEX idx_hira_dgamt_meft_div_no   ON hira_dgamt (meft_div_no);
CREATE INDEX idx_hira_dgamt_pay_type      ON hira_dgamt (pay_type);
CREATE INDEX idx_hira_dgamt_prev_edi_code ON hira_dgamt (prev_edi_code);

COMMENT ON TABLE  hira_dgamt IS '심평원 약가기준정보조회서비스 (15054445, dgamtCrtrInfoService1.2)';
COMMENT ON COLUMN hira_dgamt.edi_code           IS '원천: mdsCd (제품 보험코드)';
COMMENT ON COLUMN hira_dgamt.apply_start_date   IS '원천: adtStaDd (적용시작일자)';
COMMENT ON COLUMN hira_dgamt.item_name          IS '원천: itmNm (품목명)';
COMMENT ON COLUMN hira_dgamt.entp_name          IS '원천: mnfEntpNm (제조업체명)';
COMMENT ON COLUMN hira_dgamt.ingr_code          IS '원천: gnlNmCd (주성분코드)';
COMMENT ON COLUMN hira_dgamt.meft_div_no        IS '원천: meftDivNo (약효분류번호)';
COMMENT ON COLUMN hira_dgamt.route              IS '원천: injcPthNm (투여경로명)';
COMMENT ON COLUMN hira_dgamt.spec               IS '원천: nomNm (규격)';
COMMENT ON COLUMN hira_dgamt.unit               IS '원천: unit (단위)';
COMMENT ON COLUMN hira_dgamt.max_price          IS '원천: mxCprc (상한금액)';
COMMENT ON COLUMN hira_dgamt.pay_type           IS '원천: payTpNm (급여구분명)';
COMMENT ON COLUMN hira_dgamt.etc_otc            IS '원천: spcGnlTpNm (전문/일반구분명)';
COMMENT ON COLUMN hira_dgamt.sbst_psbl_type     IS '원천: sbstPsblTpNm (대체가능구분명)';
COMMENT ON COLUMN hira_dgamt.lprc_ess_type      IS '원천: lprcEssTpNm (저가필수구분명)';
COMMENT ON COLUMN hira_dgamt.lprc_ess_add_price IS '원천: lprcEssAddcCuprc (저가필수가산금액)';
COMMENT ON COLUMN hira_dgamt.opt_cpmd_type      IS '원천: optCpmdImplTpNm (임의조제/향정구분)';
COMMENT ON COLUMN hira_dgamt.prev_edi_code      IS '원천: chgBfMdsCd (변경전 제품코드)';
COMMENT ON COLUMN hira_dgamt.next_edi_code      IS '원천: chgAfMdsCd (변경후 제품코드)';
COMMENT ON COLUMN hira_dgamt.sell_expect_date   IS '원천: sellEptDd (판매예정일자)';

-- -----------------------------------------------------------------------------
-- [16] hira_ingr_master : 심평원 의약품 성분·약효 (15021027, XML 8키 + 4파생 + loaded_at = 13)
-- -----------------------------------------------------------------------------
CREATE TABLE hira_ingr_master (
    ingr_code      VARCHAR(20) NOT NULL,
    ingr_name      TEXT        NOT NULL,
    iqty_txt       TEXT        NOT NULL,
    unit           TEXT        NOT NULL,
    meft_div_no    TEXT,
    div_name       TEXT,
    route          TEXT,
    form_name      TEXT,
    ingr_base_code VARCHAR(4)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 1 FOR 4)) STORED,
    strength_code  VARCHAR(2)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 5 FOR 2)) STORED,
    route_code     VARCHAR(1)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 7 FOR 1)) STORED,
    form_code      VARCHAR(2)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 8 FOR 2)) STORED,
    loaded_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (ingr_code, ingr_name, iqty_txt, unit)
);

CREATE INDEX idx_hira_ingr_master_name      ON hira_ingr_master (ingr_name);
CREATE INDEX idx_hira_ingr_master_meft_div  ON hira_ingr_master (meft_div_no);
CREATE INDEX idx_hira_ingr_master_base_code ON hira_ingr_master (ingr_base_code);

COMMENT ON TABLE  hira_ingr_master IS '심평원 의약품성분약효정보조회서비스 (15021027, msupCmpnMeftInfoService)';
COMMENT ON COLUMN hira_ingr_master.ingr_code   IS '원천: gnlNmCd (일반명코드 9자리)';
COMMENT ON COLUMN hira_ingr_master.ingr_name   IS '원천: gnlNm (일반명)';
COMMENT ON COLUMN hira_ingr_master.iqty_txt    IS '원천: iqtyTxt (함량)';
COMMENT ON COLUMN hira_ingr_master.unit        IS '원천: unit (단위)';
COMMENT ON COLUMN hira_ingr_master.meft_div_no IS '원천: meftDivNo (약효분류번호)';
COMMENT ON COLUMN hira_ingr_master.div_name    IS '원천: divNm (약효분류명)';
COMMENT ON COLUMN hira_ingr_master.route       IS '원천: injcPthCdNm (투여경로명)';
COMMENT ON COLUMN hira_ingr_master.form_name   IS '원천: fomnTpCdNm (제형구분명)';

-- -----------------------------------------------------------------------------
-- [17] hira_atc_master : 심평원 WHO ATC 매핑 (15118958 odcloud, 7키 + 4파생 + loaded_at = 12)
-- -----------------------------------------------------------------------------
CREATE TABLE hira_atc_master (
    edi_code    VARCHAR(20) NOT NULL,
    atc_code    VARCHAR(20) NOT NULL,
    atc_name    TEXT,
    ingr_code   VARCHAR(20),
    meft_div_no VARCHAR(20),
    item_name   TEXT,
    entp_name   TEXT,
    atc_lvl1    VARCHAR(1)  GENERATED ALWAYS AS (LEFT(atc_code, 1)) STORED,
    atc_lvl2    VARCHAR(3)  GENERATED ALWAYS AS (LEFT(atc_code, 3)) STORED,
    atc_lvl3    VARCHAR(4)  GENERATED ALWAYS AS (LEFT(atc_code, 4)) STORED,
    atc_lvl4    VARCHAR(5)  GENERATED ALWAYS AS (LEFT(atc_code, 5)) STORED,
    loaded_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (edi_code, atc_code)
);

CREATE INDEX idx_hira_atc_master_edi      ON hira_atc_master (edi_code);
CREATE INDEX idx_hira_atc_master_atc      ON hira_atc_master (atc_code);
CREATE INDEX idx_hira_atc_master_ingr     ON hira_atc_master (ingr_code);
CREATE INDEX idx_hira_atc_master_meft_div ON hira_atc_master (meft_div_no);
CREATE INDEX idx_hira_atc_master_lvl4     ON hira_atc_master (atc_lvl4);

COMMENT ON TABLE  hira_atc_master IS '심평원 의약품 주성분별 ATC코드 매핑목록 (15118958, odcloud)';
COMMENT ON COLUMN hira_atc_master.edi_code    IS '원천: 제품코드 (zfill 9자리 복원)';
COMMENT ON COLUMN hira_atc_master.atc_code    IS '원천: ATC코드';
COMMENT ON COLUMN hira_atc_master.atc_name    IS '원천: ATC코드 명칭';
COMMENT ON COLUMN hira_atc_master.ingr_code   IS '원천: 주성분코드';
COMMENT ON COLUMN hira_atc_master.meft_div_no IS '원천: 식약분류';
COMMENT ON COLUMN hira_atc_master.item_name   IS '원천: 제품명';
COMMENT ON COLUMN hira_atc_master.entp_name   IS '원천: 업체명';

-- -----------------------------------------------------------------------------
-- [18] hira_disease_master : 심평원 상병마스터 KCD (15067467 odcloud, 10키 + 4파생 + loaded_at = 15)
-- -----------------------------------------------------------------------------
CREATE TABLE hira_disease_master (
    sick_cd       VARCHAR(20) PRIMARY KEY,
    sick_cat3     VARCHAR(3)  GENERATED ALWAYS AS (LEFT(sick_cd, 3)) STORED,
    sick_kor_name TEXT        NOT NULL,
    sick_eng_name TEXT,
    synonyms_kor  TEXT,
    synonyms_eng  TEXT,
    alias_count   INTEGER     NOT NULL DEFAULT 0,
    complete_yn   VARCHAR(10),
    main_sick_yn  VARCHAR(20),
    sex_type      VARCHAR(20),
    min_age       VARCHAR(20),
    max_age       VARCHAR(20),
    med_type      VARCHAR(30),
    infect_type   VARCHAR(30),
    loaded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_hira_disease_cat3         ON hira_disease_master (sick_cat3);
CREATE INDEX idx_hira_disease_complete_yn  ON hira_disease_master (complete_yn);
CREATE INDEX idx_hira_disease_med_type     ON hira_disease_master (med_type);
CREATE INDEX idx_hira_disease_kor_trgm     ON hira_disease_master USING GIN (sick_kor_name gin_trgm_ops);
CREATE INDEX idx_hira_disease_eng_trgm     ON hira_disease_master USING GIN (sick_eng_name gin_trgm_ops);
CREATE INDEX idx_hira_disease_syn_kor_trgm ON hira_disease_master USING GIN (synonyms_kor gin_trgm_ops);

COMMENT ON TABLE  hira_disease_master IS '심평원 상병마스터 KCD (15067467, odcloud)';
COMMENT ON COLUMN hira_disease_master.sick_cd       IS '원천: 상병기호';
COMMENT ON COLUMN hira_disease_master.sick_kor_name IS '원천: 한글명 (대표명)';
COMMENT ON COLUMN hira_disease_master.sick_eng_name IS '원천: 영문명 (대표명)';
COMMENT ON COLUMN hira_disease_master.synonyms_kor  IS '원천: 한글명 (동일 코드 중복행 | 병합)';
COMMENT ON COLUMN hira_disease_master.synonyms_eng  IS '원천: 영문명 (동일 코드 중복행 | 병합)';
COMMENT ON COLUMN hira_disease_master.complete_yn   IS '원천: 완전코드구분';
COMMENT ON COLUMN hira_disease_master.main_sick_yn  IS '원천: 주상병사용구분';
COMMENT ON COLUMN hira_disease_master.sex_type      IS '원천: 성별구분';
COMMENT ON COLUMN hira_disease_master.min_age       IS '원천: 하한연령';
COMMENT ON COLUMN hira_disease_master.max_age       IS '원천: 상한연령';
COMMENT ON COLUMN hira_disease_master.med_type      IS '원천: 양한방구분';
COMMENT ON COLUMN hira_disease_master.infect_type   IS '원천: 법정감염병구분';

-- -----------------------------------------------------------------------------
-- [19] kpis_standard_codes : KPIS 의약품 표준코드 월간 CSV (17키 + edi_code + loaded_at = 19)
-- -----------------------------------------------------------------------------
CREATE TABLE kpis_standard_codes (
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
    loaded_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (kd_barcode, apply_start_date)
);

CREATE INDEX idx_kpis_apply_start ON kpis_standard_codes (apply_start_date);
CREATE INDEX idx_kpis_apply_end   ON kpis_standard_codes (apply_end_date);
CREATE INDEX idx_kpis_edi_code    ON kpis_standard_codes (edi_code);
CREATE INDEX idx_kpis_item_seq    ON kpis_standard_codes (item_seq);

COMMENT ON TABLE  kpis_standard_codes IS '심평원 KPIS 의약품 표준코드 월간 목록 CSV (SCD Type 2 · item_seq↔edi_code 핵심 브릿지)';
COMMENT ON COLUMN kpis_standard_codes.kd_barcode       IS '원천 CSV: 표준코드 (13자리)';
COMMENT ON COLUMN kpis_standard_codes.edi_code         IS 'ETL 파생: 표준코드[3:12] (보험코드 9자리)';
COMMENT ON COLUMN kpis_standard_codes.item_seq         IS '원천 CSV: 품목기준코드';
COMMENT ON COLUMN kpis_standard_codes.is_safety_otc    IS '원천 CSV: 안전상비의약품여부';
COMMENT ON COLUMN kpis_standard_codes.is_special_drug  IS '원천 CSV: 퇴장방지/저가/방사선여부';
