-- 심평원 Open API 2종 전용 테이블 (약가기준 + 성분약효)

-- ============================================================================
-- 1. 심평원 약가기준정보 API 마스터 (15054445 / getDgamtList)
--    - 급여·삭제·급여중지 및 변경전후 제품코드 이력 전체 수용
-- ============================================================================
CREATE TABLE IF NOT EXISTS hira_dgamt
(
    edi_code           VARCHAR(9)  NOT NULL, -- 제품코드 (mdsCd, 앞자리 0 보존)
    apply_start_date   DATE        NOT NULL, -- 적용시작일자 (adtStaDd)
    item_name          TEXT        NOT NULL, -- 품목명 (itmNm)
    entp_name          TEXT,                 -- 제조업체명 (mnfEntpNm)
    ingr_code          VARCHAR(20),          -- 일반명코드/주성분코드 (gnlNmCd)
    meft_div_no        VARCHAR(10),          -- 약효분류번호/복지부분류 (meftDivNo)
    route              VARCHAR(20),          -- 투여경로명 (injcPthNm)
    spec               VARCHAR(50),          -- 규격명 (nomNm)
    unit               VARCHAR(30),          -- 단위 (unit)
    max_price          BIGINT,               -- 상한가 (mxCprc, 산정불가/공란은 NULL)
    pay_type           VARCHAR(20),          -- 급여구분명 (payTpNm: 급여, 삭제 등)
    etc_otc            VARCHAR(20),          -- 전문일반구분명 (spcGnlTpNm)
    sbst_psbl_type     VARCHAR(30),          -- 대체가능구분명 (sbstPsblTpNm: 생동대조 등)
    lprc_ess_type      VARCHAR(30),          -- 저가필수구분명 (lprcEssTpNm: 원가보전 등)
    lprc_ess_add_price BIGINT,               -- 저가필수가산금액 (lprcEssAddcCuprc)
    opt_cpmd_type      VARCHAR(50),          -- 임의조제/향정구분 (optCpmdImplTpNm)
    prev_edi_code      VARCHAR(20),          -- 변경전 제품코드 (chgBfMdsCd)
    next_edi_code      VARCHAR(20),          -- 변경후 제품코드 (chgAfMdsCd)
    loaded_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (edi_code, apply_start_date)
);

CREATE INDEX IF NOT EXISTS idx_hira_dgamt_ingr_code ON hira_dgamt (ingr_code);
CREATE INDEX IF NOT EXISTS idx_hira_dgamt_pay_type ON hira_dgamt (pay_type);
CREATE INDEX IF NOT EXISTS idx_hira_dgamt_meft_div ON hira_dgamt (meft_div_no);
CREATE INDEX IF NOT EXISTS idx_hira_dgamt_prev_edi ON hira_dgamt (prev_edi_code);

-- 제품코드별 최신 적용일 기준 1건만 조회하는 뷰
CREATE OR REPLACE VIEW v_hira_dgamt_latest AS
SELECT DISTINCT ON (edi_code) *
FROM hira_dgamt
ORDER BY edi_code, apply_start_date DESC;

-- ============================================================================
-- 2. 심평원 의약품 성분·약효 마스터 API (15021027 / getMajorCmpnNmCdList)
--    - 복합제는 동일 ingr_code에 여러 성분 행이 존재하므로 4컬럼 복합 PK 사용
--    - 9자리 주성분코드를 4개 파생 컬럼으로 자동 분해 (동일성분 대체약 조회용)
-- ============================================================================
CREATE TABLE IF NOT EXISTS hira_ingr_master (
    ingr_code      VARCHAR(20) NOT NULL,  -- 주성분코드 (gnlNmCd, 예: 101305ATB)
    ingr_name      TEXT        NOT NULL,  -- 영문 일반명 (gnlNm, 복합제 구분 키)
    iqty_txt       TEXT        NOT NULL,  -- 함량 (iqtyTxt, 공란은 '')
    unit           TEXT        NOT NULL,  -- 단위 (unit, 공란은 '')
    meft_div_no    TEXT,                  -- 복지부 약효분류번호 (meftDivNo)
    div_name       TEXT,                  -- 약효분류명 (divNm, 예: 해열·진통·소염제)
    route          TEXT,                  -- 투여경로 (injcPthCdNm)
    form_name      TEXT,                  -- 제형명 (fomnTpCdNm)
    ingr_base_code VARCHAR(4)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 1 FOR 4)) STORED,
    strength_code  VARCHAR(2)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 5 FOR 2)) STORED,
    route_code     VARCHAR(1)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 7 FOR 1)) STORED,
    form_code      VARCHAR(2)  GENERATED ALWAYS AS (SUBSTRING(ingr_code FROM 8 FOR 2)) STORED,
    loaded_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (ingr_code, ingr_name, iqty_txt, unit)
);

CREATE INDEX IF NOT EXISTS idx_hira_ingr_base_code ON hira_ingr_master (ingr_base_code);
CREATE INDEX IF NOT EXISTS idx_hira_ingr_meft_div ON hira_ingr_master (meft_div_no);
CREATE INDEX IF NOT EXISTS idx_hira_ingr_name ON hira_ingr_master (ingr_name);