-- 1단계: 의약품 마스터 DB 초기화 (PostgreSQL 18)
-- 추후 (효능·효과 텍스트 <-> KCD 상병코드 매핑)를 대비해 pgvector 활성화
CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================================================
-- 1. 식약처 의약품 제품 허가정보 마스터 (MFDS API v08)
-- ============================================================================
CREATE TABLE IF NOT EXISTS mfds_drugs (
    item_seq         VARCHAR(20) PRIMARY KEY,  -- 식약처 품목기준코드 (9자리)
    item_name        TEXT        NOT NULL,     -- 제품명
    item_eng_name    TEXT,                     -- 영문 제품명
    entp_name        TEXT,                     -- 업체명
    entp_eng_name    TEXT,                     -- 영문 업체명
    etc_otc_code     VARCHAR(20),              -- 전문/일반 구분
    cancel_name      VARCHAR(20),              -- 허가상태 (정상, 취하, 취소)
    item_permit_date DATE,                     -- 허가일자
    cancel_date      DATE,                     -- 취소일자
    change_date      DATE,                     -- 식약처 최종 변경일자
    atc_code         VARCHAR(20),              -- WHO ATC 분류코드 (상병 매핑 활용)
    rare_drug_yn     VARCHAR(10),              -- 희귀의약품 여부
    pack_unit        TEXT,                     -- 포장단위
    chart            TEXT,                     -- 성상
    material_name    TEXT,                     -- 원료약품 및 분량 원문
    main_item_ingr   TEXT,                     -- 주성분명
    main_ingr_eng    TEXT,                     -- 영문 주성분명
    ingr_name        TEXT,                     -- 첨가제명
    edi_code_raw     TEXT,                     -- 식약처 원문 보험코드 (쉼표 구분)
    bar_code_raw     TEXT,                     -- 식약처 원문 표준코드 (쉼표 구분)
    storage_method   TEXT,                     -- 저장방법
    valid_term       TEXT,                     -- 유효기간
    ee_doc_data      TEXT,                     -- 효능·효과 (XML 정제 텍스트)
    ud_doc_data      TEXT,                     -- 용법·용량 (XML 정제 텍스트)
    nb_doc_data      TEXT,                     -- 주의사항 (XML 정제 텍스트)
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_mfds_drugs_item_name   ON mfds_drugs (item_name);
CREATE INDEX IF NOT EXISTS idx_mfds_drugs_cancel_name ON mfds_drugs (cancel_name);
CREATE INDEX IF NOT EXISTS idx_mfds_drugs_change_date ON mfds_drugs (change_date);
CREATE INDEX IF NOT EXISTS idx_mfds_drugs_atc_code    ON mfds_drugs (atc_code);

-- ============================================================================
-- 2. 심평원 KPIS 의약품 표준코드 이력 & 브릿지 (StdCdList.csv)
--    - (kd_barcode, apply_start_date) 복합 PK로 SCD Type 2 이력 전체 보존
--    - edi_code는 13자리 표준코드의 가운데 9자리(4~12번째)에서 파생
-- ============================================================================
CREATE TABLE IF NOT EXISTS kpis_standard_codes
(
    kd_barcode              VARCHAR(13) NOT NULL, -- 표준코드 (880으로 시작 13자리)
    apply_start_date        DATE        NOT NULL, -- 적용개시일자
    apply_end_date          DATE        NOT NULL, -- 적용종료일자
    edi_code                VARCHAR(9)  NOT NULL, -- 파생 보험코드 (표준코드[3:12])
    item_seq                VARCHAR(20) NOT NULL, -- 식약처 품목기준코드 (9자리)
    std_name                TEXT        NOT NULL, -- 표준코드명칭
    transfer_start_date     DATE,                 -- 양도개시일자
    transfer_end_date       DATE,                 -- 양도종료일자
    pack_total_qty          INTEGER,              -- 포장내제품총수량
    max_price               BIGINT,               -- 상한가
    pay_type_code           VARCHAR(2),           -- 급여/비급여구분 (0: 급여, 9: 비급여)
    is_safety_otc           BOOLEAN,              -- 안전상비의약품여부 (Y/N)
    etc_otc_code            VARCHAR(2),           -- 일반/전문구분 (1: 일반, 2: 전문, 3: 기타)
    is_special_drug         BOOLEAN,              -- 퇴장방지/저가/방사선여부 (Y/N)
    mfds_cancel_date        DATE,                 -- 식약처취소일자
    serial_excl_code        VARCHAR(2),           -- 일련번호제외여부코드
    serial_excl_reason_code VARCHAR(4),           -- 일련번호제외사유코드
    reader_type_code        VARCHAR(2),           -- 의약품판독장비구분코드
    loaded_at               TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (kd_barcode, apply_start_date)
);

CREATE INDEX IF NOT EXISTS idx_kpis_std_edi_code ON kpis_standard_codes (edi_code);
CREATE INDEX IF NOT EXISTS idx_kpis_std_item_seq ON kpis_standard_codes (item_seq);
CREATE INDEX IF NOT EXISTS idx_kpis_std_period ON kpis_standard_codes (apply_start_date, apply_end_date);

-- 표준코드별 최신 유효 이력 1건씩만 바로 조회할 수 있는 뷰
CREATE OR REPLACE VIEW v_kpis_latest_codes AS
SELECT DISTINCT ON (kd_barcode) *
FROM kpis_standard_codes
ORDER BY kd_barcode, apply_start_date DESC;

-- ============================================================================
-- 3. 심평원 약제급여목록 및 급여상한금액표 (월별 고시 스냅샷)
-- ============================================================================
CREATE TABLE IF NOT EXISTS hira_drug_prices
(
    apply_date          DATE        NOT NULL, -- 고시 시행일자 (예: 2026-12-01)
    edi_code            VARCHAR(9)  NOT NULL, -- 제품코드 (9자리, 앞자리 0 보존)
    ingr_code           VARCHAR(20) NOT NULL, -- 주성분코드 (동일 성분·함량·제형 묶음 키)
    same_form_ingr_code VARCHAR(20),          -- 주성분코드_동일제형
    ingr_count          SMALLINT,             -- 주성분 개수
    ingr_name           TEXT,                 -- 주성분명
    item_name           TEXT        NOT NULL, -- 제품명
    entp_name           TEXT,                 -- 업체명
    route               VARCHAR(10),          -- 투여 (내복, 주사, 외용, 기타)
    class_no            VARCHAR(10),          -- 분류
    mfds_class_no       VARCHAR(10),          -- 식약분류
    spec                VARCHAR(30),          -- 규격
    unit                VARCHAR(30),          -- 단위
    pay_type            VARCHAR(20) NOT NULL, -- 급여구분 ('급여' / '산정불가')
    max_price           BIGINT,               -- 상한금액 ('산정불가'는 NULL)
    etc_otc             VARCHAR(10),          -- 전일 (전문, 일반)
    note                TEXT,                 -- 비고 (집행정지, 약가유연계약 등)
    loaded_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (apply_date, edi_code)
);

CREATE INDEX IF NOT EXISTS idx_hira_prices_edi_code ON hira_drug_prices (edi_code);
CREATE INDEX IF NOT EXISTS idx_hira_prices_ingr_code ON hira_drug_prices (ingr_code);