-- 심평원 ATC코드 매핑 마스터 (공공데이터포털 15118958 CSV)

CREATE TABLE IF NOT EXISTS hira_atc_master (
    edi_code     VARCHAR(20) NOT NULL,  -- 제품코드 (9자리 보험코드)
    atc_code     VARCHAR(20) NOT NULL,  -- WHO ATC 코드 (5자리 또는 7자리)
    atc_name     TEXT,                  -- ATC 코드 명칭 (영문)
    ingr_code    VARCHAR(20),           -- 주성분코드 (9자리 일반명코드)
    meft_div_no  VARCHAR(20),           -- 식약분류/복지부분류 (3자리)
    item_name    TEXT,                  -- 제품명
    entp_name    TEXT,                  -- 업체명
    atc_lvl1     VARCHAR(1)  GENERATED ALWAYS AS (LEFT(atc_code, 1)) STORED,
    atc_lvl2     VARCHAR(3)  GENERATED ALWAYS AS (LEFT(atc_code, 3)) STORED,
    atc_lvl3     VARCHAR(4)  GENERATED ALWAYS AS (LEFT(atc_code, 4)) STORED,
    atc_lvl4     VARCHAR(5)  GENERATED ALWAYS AS (LEFT(atc_code, 5)) STORED,
    loaded_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (edi_code, atc_code)
);

CREATE INDEX IF NOT EXISTS idx_hira_atc_edi_code  ON hira_atc_master (edi_code);
CREATE INDEX IF NOT EXISTS idx_hira_atc_ingr_code ON hira_atc_master (ingr_code);
CREATE INDEX IF NOT EXISTS idx_hira_atc_code      ON hira_atc_master (atc_code);
CREATE INDEX IF NOT EXISTS idx_hira_atc_lvl4      ON hira_atc_master (atc_lvl4);
CREATE INDEX IF NOT EXISTS idx_hira_atc_meft_div  ON hira_atc_master (meft_div_no);