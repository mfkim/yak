-- =============================================================================
-- 04c_src_supply_dur_admin.sql : 수급불안정 · 수급관리 · 행정처분 · 성분 DUR 확장 (5종)
--   1) src.mfds_dur_ingr_rules            (식약처 DUR 성분정보 6종 정량 기준 통합)
--   2) src.mfds_supply_shortages          (식약처 의약품 공급부족 보고 정보)
--   3) src.mfds_admin_dispositions        (식약처 의약품 행정처분 정보)
--   4) src.hira_supply_report_targets     (심평원 생산·수입·공급중단 보고대상 의약품)
--   5) core.drug_admin_disposition_links  (품목 ↔ 행정처분 다중 코드 매핑 브리지)
-- =============================================================================
BEGIN;

SET LOCAL lock_timeout = '5s';

CREATE TABLE IF NOT EXISTS src.mfds_dur_ingr_rules (
    ingr_rule_key    VARCHAR(32)  PRIMARY KEY,
    dur_type         VARCHAR(20)  NOT NULL,
    dur_seq          VARCHAR(30),
    type_name        VARCHAR(50),
    ingr_code        VARCHAR(20)  NOT NULL,
    ingr_name        TEXT,
    ingr_eng_name    TEXT,
    mix_type         VARCHAR(30),
    mix_ingr         TEXT,
    ori_ingr         TEXT,
    class_name       TEXT,
    form_name        TEXT,
    grade            VARCHAR(30),
    max_qty          TEXT,
    max_dosage_term  VARCHAR(100),
    age_base         VARCHAR(100),
    effect_code      TEXT,
    series_name      TEXT,
    prohibit_content TEXT,
    remark           TEXT,
    status_name      VARCHAR(20),
    notice_date      DATE,
    row_hash         VARCHAR(64)  NOT NULL,
    first_seen_at    TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    is_deleted       BOOLEAN      NOT NULL DEFAULT FALSE,
    deleted_at       TIMESTAMPTZ,
    CONSTRAINT ck_mfds_dur_ingr_rules_key CHECK (ingr_rule_key ~ '^[0-9a-f]{32}$'),
    CONSTRAINT ck_mfds_dur_ingr_rules_type CHECK (
        dur_type IN ('pregnancy', 'dosage', 'duration', 'elderly', 'age', 'efficacy_dup')
    ),
    CONSTRAINT ck_mfds_dur_ingr_rules_hash CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT ck_mfds_dur_ingr_rules_soft_del CHECK (
        (NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)
    )
);
COMMENT ON TABLE src.mfds_dur_ingr_rules IS '식약처 DUR 성분정보 6종(임부등급·1일최대용량·최대투여기간·연령기준·노인·효능군중복) 정형 규칙';
COMMENT ON COLUMN src.mfds_dur_ingr_rules.dur_type IS 'DUR 규칙 구분(pregnancy/dosage/duration/elderly/age/efficacy_dup)';
COMMENT ON COLUMN src.mfds_dur_ingr_rules.ingr_code IS '식약처 DUR 성분코드(Dxxxxxx)';
COMMENT ON COLUMN src.mfds_dur_ingr_rules.grade IS '임부금기 등급(1등급/2등급)';
COMMENT ON COLUMN src.mfds_dur_ingr_rules.max_qty IS '1일 최대 투여용량 기준';
COMMENT ON COLUMN src.mfds_dur_ingr_rules.max_dosage_term IS '최대 투여기간 기준';
COMMENT ON COLUMN src.mfds_dur_ingr_rules.age_base IS '특정연령대 금기 기준 연령';

CREATE INDEX IF NOT EXISTS idx_mfds_dur_ingr_rules_lookup
    ON src.mfds_dur_ingr_rules (dur_type, ingr_code)
    WHERE NOT is_deleted;

CREATE TABLE IF NOT EXISTS src.mfds_supply_shortages (
    shortage_key    VARCHAR(32) PRIMARY KEY,
    item_seq        VARCHAR(20),
    item_name       TEXT,
    entp_name       TEXT,
    biz_reg_no      VARCHAR(20),
    std_codes_raw   TEXT,
    report_date     DATE,
    report_date_raw VARCHAR(30),
    row_hash        VARCHAR(64) NOT NULL,
    first_seen_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted      BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ,
    CONSTRAINT ck_mfds_shortages_key CHECK (shortage_key ~ '^[0-9a-f]{32}$'),
    CONSTRAINT ck_mfds_shortages_hash CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT ck_mfds_shortages_soft_del CHECK (
        (NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)
    )
);
COMMENT ON TABLE src.mfds_supply_shortages IS '식약처 의약품 공급부족 보고 정보(품목기준코드·보고일자·표준코드 목록)';
COMMENT ON COLUMN src.mfds_supply_shortages.item_seq IS '식약처 품목기준코드';
COMMENT ON COLUMN src.mfds_supply_shortages.report_date IS '공급부족 보고일자';
COMMENT ON COLUMN src.mfds_supply_shortages.std_codes_raw IS '연관 표준바코드·보험코드 원문 목록';

CREATE INDEX IF NOT EXISTS idx_mfds_supply_shortages_item
    ON src.mfds_supply_shortages (item_seq, report_date DESC NULLS LAST)
    WHERE NOT is_deleted AND item_seq IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_mfds_supply_shortages_date
    ON src.mfds_supply_shortages (report_date DESC NULLS LAST)
    WHERE NOT is_deleted;

CREATE TABLE IF NOT EXISTS src.mfds_admin_dispositions (
    adm_disps_seq      VARCHAR(30) PRIMARY KEY,
    entp_name          TEXT,
    entp_addr          TEXT,
    entp_no            VARCHAR(30),
    biz_reg_no         VARCHAR(20),
    item_name_raw      TEXT,
    item_seq_raw       TEXT,
    violated_law       TEXT,
    disposition_detail TEXT,
    settle_date        DATE,
    open_end_date      DATE,
    row_hash           VARCHAR(64) NOT NULL,
    first_seen_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted         BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at         TIMESTAMPTZ,
    CONSTRAINT ck_mfds_admin_disp_hash CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT ck_mfds_admin_disp_soft_del CHECK (
        (NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)
    )
);
COMMENT ON TABLE src.mfds_admin_dispositions IS '식약처 의약품 등 행정처분 정보(위반법령·처분내용·처분확정일·공개종료일)';
COMMENT ON COLUMN src.mfds_admin_dispositions.adm_disps_seq IS '행정처분 일련번호';
COMMENT ON COLUMN src.mfds_admin_dispositions.settle_date IS '처분확정일자';
COMMENT ON COLUMN src.mfds_admin_dispositions.open_end_date IS '공개종료일자';

CREATE INDEX IF NOT EXISTS idx_mfds_admin_dispositions_date
    ON src.mfds_admin_dispositions (settle_date DESC NULLS LAST, adm_disps_seq DESC)
    WHERE NOT is_deleted;

CREATE TABLE IF NOT EXISTS src.hira_supply_report_targets (
    target_key    VARCHAR(32) PRIMARY KEY,
    item_seq      VARCHAR(20),
    rep_code      VARCHAR(20),
    item_name     TEXT,
    entp_name     TEXT,
    etc_otc_name  VARCHAR(30),
    atc_code      VARCHAR(20),
    announce_year SMALLINT,
    row_hash      VARCHAR(64) NOT NULL,
    first_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted    BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at    TIMESTAMPTZ,
    CONSTRAINT ck_hira_supply_targets_key CHECK (target_key ~ '^[0-9a-f]{32}$'),
    CONSTRAINT ck_hira_supply_targets_hash CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT ck_hira_supply_targets_soft_del CHECK (
        (NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)
    )
);
COMMENT ON TABLE src.hira_supply_report_targets IS '심평원 생산·수입·공급중단 보고대상 의약품 지정 목록(공고연도·대표코드·품목기준코드)';
COMMENT ON COLUMN src.hira_supply_report_targets.item_seq IS '식약처 품목기준코드';
COMMENT ON COLUMN src.hira_supply_report_targets.announce_year IS '생산·수입·공급중단 보고대상 공고연도';

CREATE INDEX IF NOT EXISTS idx_hira_supply_targets_item
    ON src.hira_supply_report_targets (item_seq, announce_year DESC NULLS LAST)
    WHERE NOT is_deleted AND item_seq IS NOT NULL;

CREATE TABLE IF NOT EXISTS core.drug_admin_disposition_links (
    item_seq      VARCHAR(20) NOT NULL,
    adm_disps_seq VARCHAR(30) NOT NULL,
    match_type    VARCHAR(20) NOT NULL,
    row_hash      VARCHAR(64),
    loaded_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, adm_disps_seq),
    CONSTRAINT ck_admin_disp_link_type CHECK (match_type IN ('ITEM_SEQ', 'ENTP_ITEM_NAME')),
    CONSTRAINT ck_admin_disp_link_hash CHECK (row_hash IS NULL OR row_hash ~ '^[0-9a-f]{64}$')
);
COMMENT ON TABLE core.drug_admin_disposition_links IS '국내 허가 의약품(item_seq) ↔ 식약처 행정처분(adm_disps_seq) 다중 품목코드 분해 브리지';

CREATE INDEX IF NOT EXISTS idx_core_admin_disp_links_seq
    ON core.drug_admin_disposition_links (adm_disps_seq);

DO $do$
DECLARE
    r RECORD;
BEGIN
    FOR r IN SELECT * FROM (VALUES
        ('src',  'mfds_dur_ingr_rules'),
        ('src',  'mfds_supply_shortages'),
        ('src',  'mfds_admin_dispositions'),
        ('src',  'hira_supply_report_targets'),
        ('core', 'drug_admin_disposition_links')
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
