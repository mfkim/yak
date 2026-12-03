-- 식약처 확장 1순위: 낱알식별(사진·모양·각인) & e약은요(환자용 복약안내)

-- ============================================================================
-- 1. 식약처 의약품 낱알식별 정보 (API 15057639 / 25,530건)
-- ============================================================================
CREATE TABLE IF NOT EXISTS mfds_drug_idents (
    item_seq              VARCHAR(20) PRIMARY KEY,  -- 식약처 품목기준코드
    item_name             TEXT        NOT NULL,     -- 제품명
    item_eng_name         TEXT,                     -- 영문 제품명
    entp_seq              TEXT,                     -- 업체일련번호
    entp_name             TEXT,                     -- 업체명
    bizrno                TEXT,                     -- 사업자등록번호
    chart                 TEXT,                     -- 성상
    item_image            TEXT,                     -- 낱알 이미지 URL
    print_front           TEXT,                     -- 앞면 각인
    print_back            TEXT,                     -- 뒷면 각인
    drug_shape            TEXT,                     -- 의약품 모양 (원형, 타원형 등)
    color_class1          TEXT,                     -- 색상(앞)
    color_class2          TEXT,                     -- 색상(뒤)
    line_front            TEXT,                     -- 분할선(앞)
    line_back             TEXT,                     -- 분할선(뒤)
    leng_long             TEXT,                     -- 크기(장축)
    leng_short            TEXT,                     -- 크기(단축)
    thick                 TEXT,                     -- 크기(두께)
    form_code_name        TEXT,                     -- 제형코드명
    class_no              TEXT,                     -- 분류번호
    class_name            TEXT,                     -- 분류명
    etc_otc_name          TEXT,                     -- 전문/일반 구분
    mark_code_front_anal  TEXT,                     -- 앞면 마크내용
    mark_code_back_anal   TEXT,                     -- 뒷면 마크내용
    mark_code_front_img   TEXT,                     -- 앞면 마크 이미지 URL
    mark_code_back_img    TEXT,                     -- 뒷면 마크 이미지 URL
    mark_code_front       TEXT,                     -- 앞면 마크코드
    mark_code_back        TEXT,                     -- 뒷면 마크코드
    edi_code_raw          TEXT,                     -- 보험코드 원문
    std_cd_raw            TEXT,                     -- 표준코드 원문
    item_permit_date      DATE,                     -- 품목허가일자
    img_regist_date       DATE,                     -- 약학정보원 이미지 등록일
    change_date           DATE,                     -- 변경일자
    loaded_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_mfds_idents_shape  ON mfds_drug_idents (drug_shape);
CREATE INDEX IF NOT EXISTS idx_mfds_idents_color1 ON mfds_drug_idents (color_class1);
CREATE INDEX IF NOT EXISTS idx_mfds_idents_front  ON mfds_drug_idents (print_front);

-- ============================================================================
-- 2. 식약처 의약품개요정보 e약은요 (API 15075057 / 4,759건)
-- ============================================================================
CREATE TABLE IF NOT EXISTS mfds_drug_guides (
    item_seq              VARCHAR(20) PRIMARY KEY,  -- 식약처 품목기준코드
    item_name             TEXT        NOT NULL,     -- 제품명
    entp_name             TEXT,                     -- 업체명
    bizrno                TEXT,                     -- 사업자등록번호
    efcy_qesitm           TEXT,                     -- 문항1: 효능·효과
    use_method_qesitm     TEXT,                     -- 문항2: 사용법
    atpn_warn_qesitm      TEXT,                     -- 문항3: 사용 전 반드시 알아야 할 내용
    atpn_qesitm           TEXT,                     -- 문항4: 사용상 주의사항
    intrc_qesitm          TEXT,                     -- 문항5: 주의해야 할 약 또는 음식
    se_qesitm             TEXT,                     -- 문항6: 이상반응
    deposit_method_qesitm TEXT,                     -- 문항7: 보관법
    item_image            TEXT,                     -- 낱알 이미지 URL
    open_date             DATE,                     -- 공개일자
    update_date           DATE,                     -- 수정일자
    loaded_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);