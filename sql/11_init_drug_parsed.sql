-- 식약처 허가 원문 파싱 테이블 3종 (섹션 구조화 / 주성분·첨가제 / 원료약품분량)

CREATE TABLE IF NOT EXISTS mfds_drug_sections
(
    item_seq         VARCHAR(20) NOT NULL,
    doc_type         VARCHAR(10) NOT NULL, -- 'EE'(효능), 'UD'(용법), 'NB'(주의사항)
    section_seq      SMALLINT    NOT NULL, -- 문서 내 순서 (1부터 시작)
    section_code     VARCHAR(30) NOT NULL, -- 표준 섹션 코드 (WARNING, CONTRAINDICATION 등)
    section_group    VARCHAR(10) NOT NULL, -- 'SUMMARY' | 'DETAIL'
    section_title    TEXT        NOT NULL, -- 원문 소제목
    content          TEXT        NOT NULL, -- 섹션 본문
    has_renal_info   BOOLEAN     NOT NULL DEFAULT FALSE,
    has_hepatic_info BOOLEAN     NOT NULL DEFAULT FALSE,
    renal_snippet    TEXT,                 -- 신장애·투석·CrCl 관련 발췌 문단
    hepatic_snippet  TEXT,                 -- 간장애·간경변 관련 발췌 문단
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, doc_type, section_seq)
);

CREATE INDEX IF NOT EXISTS idx_drug_sections_item_group ON mfds_drug_sections (item_seq, section_group, doc_type);
CREATE INDEX IF NOT EXISTS idx_drug_sections_code ON mfds_drug_sections (section_code);
CREATE INDEX IF NOT EXISTS idx_drug_sections_renal ON mfds_drug_sections (item_seq) WHERE has_renal_info;
CREATE INDEX IF NOT EXISTS idx_drug_sections_hepatic ON mfds_drug_sections (item_seq) WHERE has_hepatic_info;


CREATE TABLE IF NOT EXISTS mfds_drug_ingredients
(
    item_seq      VARCHAR(20) NOT NULL,
    role          VARCHAR(10) NOT NULL, -- 'MAIN'(주성분) | 'ADDITIVE'(첨가제)
    raw_code      VARCHAR(20) NOT NULL, -- 원료코드 (예: M040353, 없으면 '')
    ingr_name     TEXT        NOT NULL, -- 성분명
    display_order SMALLINT    NOT NULL,
    loaded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, role, raw_code, ingr_name)
);

CREATE INDEX IF NOT EXISTS idx_drug_ingr_item_role ON mfds_drug_ingredients (item_seq, role, display_order);
CREATE INDEX IF NOT EXISTS idx_drug_ingr_raw_code ON mfds_drug_ingredients (raw_code) WHERE raw_code <> '';
CREATE INDEX IF NOT EXISTS idx_drug_ingr_role_name ON mfds_drug_ingredients (role, ingr_name);


CREATE TABLE IF NOT EXISTS mfds_drug_materials
(
    item_seq  VARCHAR(20) NOT NULL,
    seq_no    SMALLINT    NOT NULL,
    total_qty TEXT,                 -- 총량 (예: 1정(590밀리그램)중)
    ingr_name TEXT        NOT NULL, -- 성분명
    amount    VARCHAR(100),         -- 분량 (예: 500)
    unit      VARCHAR(100),         -- 단위 (예: 밀리그램)
    standard  VARCHAR(100),         -- 규격 (예: KP, USP)
    ingr_info TEXT,                 -- 성분정보 (예: 콜린산으로서 11.3mg)
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, seq_no)
);

CREATE INDEX IF NOT EXISTS idx_drug_materials_item ON mfds_drug_materials (item_seq);
CREATE INDEX IF NOT EXISTS idx_drug_materials_name ON mfds_drug_materials (ingr_name);
