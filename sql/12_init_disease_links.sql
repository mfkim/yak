-- PostgreSQL 트라이그램 확장 (부분일치·오타 허용 고속 검색)
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- 허가 효능·효과(EE) 기반 연관 상병코드(KCD) 자동 매핑 테이블
-- (심평원 급여 인정 상병이 아닌 식약처 허가 효능효과 텍스트 매칭 결과)
CREATE TABLE IF NOT EXISTS drug_disease_links
(
    item_seq     VARCHAR(20) NOT NULL,
    sick_cd      VARCHAR(20) NOT NULL,
    matched_term TEXT        NOT NULL, -- 효능효과 본문에서 매칭된 상병명
    match_source VARCHAR(10) NOT NULL, -- 'PRIMARY'(대표명) | 'SYNONYM'(동의어)
    match_score  SMALLINT    NOT NULL, -- 매칭 가중치 (길이·대표명 우선순위)
    loaded_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, sick_cd)
);

CREATE INDEX IF NOT EXISTS idx_drug_disease_item ON drug_disease_links (item_seq, match_score DESC);
CREATE INDEX IF NOT EXISTS idx_drug_disease_sick ON drug_disease_links (sick_cd);
