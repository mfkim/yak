-- 식약처 의약품 회수·판매중지 정보 (MdcinRtrvlSleStpgeInfoService05)

CREATE TABLE IF NOT EXISTS mfds_drug_recalls
(
    recall_key          VARCHAR(32) PRIMARY KEY, -- 중복 방지용 결정적 MD5 키
    item_seq            VARCHAR(20),             -- 품목기준코드 (mfds_drugs 조인 키)
    prduct              TEXT,                    -- 품목명
    entrps              TEXT,                    -- 업체명
    entrps_adres        TEXT,                    -- 업체주소
    bizrno              VARCHAR(30),             -- 사업자등록번호
    std_cd              TEXT,                    -- 표준코드
    rtrvl_resn          TEXT,                    -- 회수·판매중지 사유
    mnfctur_no          TEXT,                    -- 제조번호 (로트번호)
    mnfctur_dt          VARCHAR(50),             -- 제조일자
    usgpd               TEXT,                    -- 사용기한
    packng_unit         TEXT,                    -- 포장단위
    rtrvl_cmmnd_dt      VARCHAR(20),             -- 회수명령일자 (구 필드)
    recall_command_date VARCHAR(20),             -- 회수명령일자 (YYYYMMDD)
    open_end_date       VARCHAR(20),             -- 공개종료일자 (YYYYMMDD)
    rm                  TEXT,                    -- 비고
    loaded_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_mfds_recalls_item_seq ON mfds_drug_recalls (item_seq);
CREATE INDEX IF NOT EXISTS idx_mfds_recalls_command_date ON mfds_drug_recalls (recall_command_date DESC);
CREATE INDEX IF NOT EXISTS idx_mfds_recalls_open_end ON mfds_drug_recalls (open_end_date);
