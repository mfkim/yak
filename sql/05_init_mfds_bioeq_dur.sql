-- 식약처 확장 2순위: 생동성인정·대조약 배지 & DUR 7종 안전 규칙

-- ============================================================================
-- 1. 식약처 생동성인정(15058447) + 대조약(15058806) 통합 테이블
--    - bioeq_type: 'BIOEQ' (생동성인정) / 'COMP' (대조약)
-- ============================================================================
CREATE TABLE IF NOT EXISTS mfds_drug_bioeq (
    bioeq_type       VARCHAR(10) NOT NULL,  -- 'BIOEQ' 또는 'COMP'
    item_seq         VARCHAR(20) NOT NULL,  -- 식약처 품목기준코드
    item_name        TEXT        NOT NULL,  -- 제품명
    entp_name        TEXT,                  -- 업체명
    bizrno           TEXT,                  -- 사업자등록번호
    ingr_name        TEXT,                  -- 성분명 (INGR_KOR_NAME / INGR_NAME)
    ingr_qty         TEXT,                  -- 성분함량 (생동성 전용)
    comp_drug_gb     TEXT,                  -- 대조약 구분 (대조약 전용)
    shape_code_name  TEXT,                  -- 제형명
    notice_date      DATE,                  -- 공고일자
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (bioeq_type, item_seq)
);

CREATE INDEX IF NOT EXISTS idx_mfds_bioeq_item_seq ON mfds_drug_bioeq (item_seq);

-- ============================================================================
-- 2. 식약처 DUR 품목 안전 규칙 7종 통합 테이블 (API 15059486)
--    - dur_type: age, pregnancy, elderly, dosage, duration, efficacy_dup, split
-- ============================================================================
CREATE TABLE IF NOT EXISTS mfds_dur_rules (
    rule_key           VARCHAR(32) PRIMARY KEY,  -- 결정적 SHA-256 앞 32자리 (중복 방지)
    dur_type           VARCHAR(20) NOT NULL,     -- 규칙 유형 코드
    type_name          TEXT,                     -- API 유형명 (특정연령대금기, 임부금기 등)
    item_seq           VARCHAR(20) NOT NULL,     -- 식약처 품목기준코드
    item_name          TEXT,                     -- 제품명
    entp_name          TEXT,                     -- 업체명
    bizrno             TEXT,                     -- 사업자등록번호
    etc_otc_name       TEXT,                     -- 전문/일반 구분
    class_code         TEXT,                     -- 분류코드
    class_name         TEXT,                     -- 분류명
    form_name          TEXT,                     -- 제형명 (FORM_NAME / FORM_CODE_NAME)
    mix_type           TEXT,                     -- 단일/복합 구분 (MIX_TYPE / MIX)
    ingr_code          TEXT,                     -- DUR 성분코드
    ingr_name          TEXT,                     -- 성분 한글명
    ingr_eng_name      TEXT,                     -- 성분 영문명
    ingr_eng_name_full TEXT,                     -- 성분 영문 전체명
    mix_ingr           TEXT,                     -- 복합제 성분 목록
    main_ingr          TEXT,                     -- 주성분
    dur_seq            TEXT,                     -- DUR 일련번호 (효능중복 전용)
    effect_name        TEXT,                     -- 효능군명 (효능중복 전용)
    sers_name          TEXT,                     -- 계열명 (효능중복 전용)
    prohbt_content     TEXT,                     -- 금기/주의 내용
    remark             TEXT,                     -- 비고
    item_permit_date   DATE,                     -- 품목허가일자
    notification_date  DATE,                     -- 고시일자
    change_date        DATE,                     -- 변경일자
    loaded_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_mfds_dur_item_seq      ON mfds_dur_rules (item_seq);
CREATE INDEX IF NOT EXISTS idx_mfds_dur_type          ON mfds_dur_rules (dur_type);
CREATE INDEX IF NOT EXISTS idx_mfds_dur_item_and_type ON mfds_dur_rules (item_seq, dur_type);
CREATE INDEX IF NOT EXISTS idx_mfds_dur_ingr_code     ON mfds_dur_rules (ingr_code);