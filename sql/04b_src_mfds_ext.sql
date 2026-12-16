-- =============================================================================
-- 04b_src_mfds_ext.sql : 식약처 확장 공공데이터 5종 + 안전성서한 매핑 브리지 1종
--   1) src.mfds_safety_letters        (의약품 안전성 서한·속보)
--   2) src.mfds_drug_bundles          (묶음의약품 위수탁·동일제조소 정보)
--   3) src.mfds_drug_patents          (의약품 특허정보 — 만료일·발명명칭·특허구분)
--   4) src.mfds_drug_domestic_patents (의약품 국내 특허현황 — 특허등록일·번호)
--   5) src.mfds_drug_revaluations     (의약품 재평가 정보)
--   6) core.drug_safety_letter_links  (품목 ↔ 안전성 서한 매핑 브리지)
-- =============================================================================
BEGIN;

SET LOCAL lock_timeout = '5s';

CREATE TABLE IF NOT EXISTS src.mfds_safety_letters (
    letter_no       VARCHAR(30)  PRIMARY KEY,
    title           TEXT         NOT NULL,
    notice_no       VARCHAR(60),
    div_code        VARCHAR(20),
    div_name        VARCHAR(50),
    notice_date     DATE,
    open_start_date DATE,
    summary         TEXT,
    content         TEXT,
    action_detail   TEXT,
    dept_name       VARCHAR(100),
    attach_file_url TEXT,
    row_hash        VARCHAR(64)  NOT NULL,
    first_seen_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN      NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ,
    CONSTRAINT ck_mfds_safety_letters_row_hash CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT ck_mfds_safety_letters_soft_del CHECK (
        (NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)
    )
);
COMMENT ON TABLE src.mfds_safety_letters IS '식약처 의약품 안전성 서한·속보 원문 및 첨부파일 URL';

CREATE INDEX IF NOT EXISTS idx_mfds_safety_letters_date
    ON src.mfds_safety_letters (notice_date DESC NULLS LAST, letter_no DESC)
    WHERE NOT is_deleted;

CREATE TABLE IF NOT EXISTS src.mfds_drug_bundles (
    bundle_key          VARCHAR(32) PRIMARY KEY,
    trust_item_seq      VARCHAR(20) NOT NULL,
    trust_item_name     TEXT,
    trust_main_ingr     TEXT,
    trust_qnt_list      TEXT,
    trust_entp_name     TEXT,
    trust_manuf         TEXT,
    trust_permit_date   DATE,
    trust_ingr_code     VARCHAR(20),
    trust_edi_code      VARCHAR(20),
    trust_atc_code      TEXT,
    trust_cancel_status VARCHAR(30),
    cnsgn_item_seq      VARCHAR(20) NOT NULL,
    cnsgn_item_name     TEXT,
    cnsgn_entp_name     TEXT,
    cnsgn_manuf         TEXT,
    cnsgn_permit_date   DATE,
    cnsgn_edi_code      VARCHAR(20),
    cnsgn_cancel_status VARCHAR(30),
    row_hash            VARCHAR(64) NOT NULL,
    first_seen_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted          BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at          TIMESTAMPTZ,
    CONSTRAINT ck_mfds_bundles_key_hex CHECK (bundle_key ~ '^[0-9a-f]{32}$'),
    CONSTRAINT ck_mfds_bundles_row_hash CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT ck_mfds_bundles_soft_del CHECK (
        (NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)
    )
);
COMMENT ON TABLE src.mfds_drug_bundles IS '식약처 묶음의약품(위수탁·공동생동 동일 제조소 대표품목 ↔ 위탁품목 매핑)';

CREATE INDEX IF NOT EXISTS idx_mfds_bundles_trust
    ON src.mfds_drug_bundles (trust_item_seq) WHERE NOT is_deleted;
CREATE INDEX IF NOT EXISTS idx_mfds_bundles_cnsgn
    ON src.mfds_drug_bundles (cnsgn_item_seq) WHERE NOT is_deleted;

CREATE TABLE IF NOT EXISTS src.mfds_drug_patents (
    patent_key      VARCHAR(32) PRIMARY KEY,
    item_seq        VARCHAR(20) NOT NULL,
    item_name       TEXT,
    entp_name       TEXT,
    patent_no       VARCHAR(60),
    patent_no_norm  VARCHAR(40),
    page_category   VARCHAR(40),
    patent_type     VARCHAR(40),
    invention_title TEXT,
    patentee        TEXT,
    patent_status   VARCHAR(40),
    patent_end_date DATE,
    pms_end_date    DATE,
    row_hash        VARCHAR(64) NOT NULL,
    first_seen_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ,
    CONSTRAINT ck_mfds_patents_key_hex CHECK (patent_key ~ '^[0-9a-f]{32}$'),
    CONSTRAINT ck_mfds_patents_row_hash CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT ck_mfds_patents_soft_del CHECK (
        (NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)
    )
);
COMMENT ON TABLE src.mfds_drug_patents IS '식약처 의약품 특허정보(특허번호·구분·발명명칭·특허권자·존속만료일)';

CREATE INDEX IF NOT EXISTS idx_mfds_patents_item
    ON src.mfds_drug_patents (item_seq, patent_end_date DESC NULLS LAST) WHERE NOT is_deleted;

CREATE TABLE IF NOT EXISTS src.mfds_drug_domestic_patents (
    dom_patent_key  VARCHAR(32) PRIMARY KEY,
    item_seq        VARCHAR(20) NOT NULL,
    item_name       TEXT,
    ingr_kor_name   TEXT,
    ingr_eng_name   TEXT,
    entp_name       TEXT,
    patentee        TEXT,
    patent_no       VARCHAR(60) NOT NULL,
    patent_no_norm  VARCHAR(40),
    patent_reg_date DATE,
    row_hash        VARCHAR(64) NOT NULL,
    first_seen_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ,
    CONSTRAINT ck_mfds_dom_patents_key_hex CHECK (dom_patent_key ~ '^[0-9a-f]{32}$'),
    CONSTRAINT ck_mfds_dom_patents_row_hash CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT ck_mfds_dom_patents_soft_del CHECK (
        (NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)
    )
);
COMMENT ON TABLE src.mfds_drug_domestic_patents IS '식약처 의약품 국내 특허현황(특허등록번호·특허등록일·특허권자)';

CREATE INDEX IF NOT EXISTS idx_mfds_dom_patents_item
    ON src.mfds_drug_domestic_patents (item_seq, patent_no_norm) WHERE NOT is_deleted;

CREATE TABLE IF NOT EXISTS src.mfds_drug_revaluations (
    reval_key       VARCHAR(32) PRIMARY KEY,
    item_seq        VARCHAR(20),
    item_name       TEXT,
    entp_name       TEXT,
    entp_no         VARCHAR(30),
    biz_reg_no      VARCHAR(20),
    item_no         VARCHAR(50),
    class_name      TEXT,
    permit_date     DATE,
    reeval_type     VARCHAR(100),
    reeval_year     SMALLINT,
    result_date     DATE,
    row_hash        VARCHAR(64) NOT NULL,
    first_seen_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ,
    CONSTRAINT ck_mfds_reval_key_hex CHECK (reval_key ~ '^[0-9a-f]{32}$'),
    CONSTRAINT ck_mfds_reval_row_hash CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT ck_mfds_reval_soft_del CHECK (
        (NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)
    )
);
COMMENT ON TABLE src.mfds_drug_revaluations IS '식약처 의약품 재평가 정보(문헌·생동·임상 재평가 연도 및 결과 공고일)';

CREATE INDEX IF NOT EXISTS idx_mfds_reval_item
    ON src.mfds_drug_revaluations (item_seq, result_date DESC NULLS LAST)
    WHERE item_seq IS NOT NULL AND NOT is_deleted;

CREATE TABLE IF NOT EXISTS core.drug_safety_letter_links (
    item_seq     VARCHAR(20) NOT NULL,
    letter_no    VARCHAR(30) NOT NULL,
    matched_term TEXT        NOT NULL,
    match_type   VARCHAR(20) NOT NULL,
    row_hash     VARCHAR(64),
    loaded_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, letter_no),
    CONSTRAINT ck_safety_link_type CHECK (match_type IN ('ITEM_NAME', 'INGREDIENT')),
    CONSTRAINT ck_safety_link_hash CHECK (row_hash IS NULL OR row_hash ~ '^[0-9a-f]{64}$')
);
COMMENT ON TABLE core.drug_safety_letter_links IS '국내 품목(item_seq) ↔ 식약처 안전성 서한(letter_no) 제품명·주성분 매핑 브리지';

CREATE INDEX IF NOT EXISTS idx_core_safety_links_letter
    ON core.drug_safety_letter_links (letter_no);

DO $do$
DECLARE
    r RECORD;
BEGIN
    FOR r IN SELECT * FROM (VALUES
        ('src',  'mfds_safety_letters'),
        ('src',  'mfds_drug_bundles'),
        ('src',  'mfds_drug_patents'),
        ('src',  'mfds_drug_domestic_patents'),
        ('src',  'mfds_drug_revaluations'),
        ('core', 'drug_safety_letter_links')
    ) AS t(sch, tbl)
    LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_trigger
            WHERE tgrelid = to_regclass(format('%I.%I', r.sch, r.tbl))
              AND tgname  = 'trg_' || r.tbl || '_updated_at'
              AND NOT tgisinternal
        ) THEN
            EXECUTE format(
                'CREATE TRIGGER %I BEFORE UPDATE ON %I.%I
                 FOR EACH ROW WHEN (OLD.* IS DISTINCT FROM NEW.*)
                 EXECUTE FUNCTION ops.set_updated_at()',
                'trg_' || r.tbl || '_updated_at', r.sch, r.tbl
            );
        END IF;
    END LOOP;
END
$do$;

COMMIT;
