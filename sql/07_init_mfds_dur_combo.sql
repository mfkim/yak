-- 식약처 DUR 성분 단위 병용금기 (API 15056780 / DURIrdntInfoService03)

CREATE TABLE IF NOT EXISTS mfds_dur_ingr_combo (
    combo_key              VARCHAR(32) PRIMARY KEY,  -- 결정적 SHA-256 앞 32자리
    type_name              TEXT,                     -- 유형명 (병용금기)
    ingr_code              VARCHAR(20) NOT NULL,     -- 주성분 DUR 코드 (예: D000762)
    ingr_kor_name          TEXT,                     -- 주성분 한글명
    ingr_eng_name          TEXT,                     -- 주성분 영문명
    mix_type               TEXT,                     -- 단일/복합 구분
    mix                    TEXT,                     -- 복합제 성분 목록
    ori                    TEXT,                     -- 원료코드 목록 ([Mxxxxxx]...)
    ingr_class             TEXT,                     -- 약효분류 ([06290]...)
    mixture_ingr_code      VARCHAR(20) NOT NULL,     -- 병용금기 상대 성분 DUR 코드 (예: D000027)
    mixture_ingr_kor_name  TEXT,                     -- 상대 성분 한글명
    mixture_ingr_eng_name  TEXT,                     -- 상대 성분 영문명
    mixture_mix_type       TEXT,                     -- 상대 단일/복합 구분
    mixture_mix            TEXT,                     -- 상대 복합제 성분 목록
    mixture_ori            TEXT,                     -- 상대 원료코드 목록 ([Mxxxxxx]...)
    mixture_class          TEXT,                     -- 상대 약효분류
    prohbt_content         TEXT,                     -- 금기 사유 (예: 횡문근융해증)
    remark                 TEXT,                     -- 비고
    del_yn                 VARCHAR(20),              -- 상태 (정상 / 삭제 등)
    notification_date      DATE,                     -- 고시일자
    loaded_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_dur_combo_ingr         ON mfds_dur_ingr_combo (ingr_code);
CREATE INDEX IF NOT EXISTS idx_dur_combo_mixture_ingr ON mfds_dur_ingr_combo (mixture_ingr_code);
CREATE INDEX IF NOT EXISTS idx_dur_combo_del_yn       ON mfds_dur_ingr_combo (del_yn);