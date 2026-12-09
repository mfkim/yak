-- 심평원 상병마스터 (KCD, API 15067467 / odcloud)
-- 동일 상병기호의 대표 표제어 1행 + 동의어/포함용어(synonyms_kor, synonyms_eng) 통합 저장

CREATE TABLE IF NOT EXISTS hira_disease_master
(
    sick_cd       VARCHAR(20) PRIMARY KEY,        -- 상병기호 (예: A00, J069)
    sick_cat3     VARCHAR(3) GENERATED ALWAYS AS (LEFT(sick_cd, 3)) STORED,
    sick_kor_name TEXT        NOT NULL,           -- 대표 한글명
    sick_eng_name TEXT,                           -- 대표 영문명
    synonyms_kor  TEXT,                           -- 한글 동의어·포함용어 (' | ' 구분)
    synonyms_eng  TEXT,                           -- 영문 동의어·포함용어 (' | ' 구분)
    alias_count   INTEGER     NOT NULL DEFAULT 0, -- 한글 동의어 건수
    complete_yn   VARCHAR(10),                    -- 완전코드구분 (N: 불완전코드)
    main_sick_yn  VARCHAR(20),                    -- 주상병사용구분
    sex_type      VARCHAR(20),                    -- 성별구분
    min_age       VARCHAR(20),                    -- 하한연령
    max_age       VARCHAR(20),                    -- 상한연령
    med_type      VARCHAR(30),                    -- 양한방구분
    infect_type   VARCHAR(30),                    -- 법정감염병구분
    loaded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_hira_disease_cat3 ON hira_disease_master (sick_cat3);
CREATE INDEX IF NOT EXISTS idx_hira_disease_complete ON hira_disease_master (complete_yn);
CREATE INDEX IF NOT EXISTS idx_hira_disease_med_type ON hira_disease_master (med_type);
