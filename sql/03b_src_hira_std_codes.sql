-- =============================================================================
-- 03b_src_hira_std_codes.sql : 심평원 약가마스터 의약품표준코드 API 단독 마스터
-- =============================================================================
BEGIN;

SET LOCAL lock_timeout = '5s';


CREATE TABLE IF NOT EXISTS src.hira_std_code_master (
    kd_barcode          VARCHAR(13) PRIMARY KEY,
    rep_kd_barcode      VARCHAR(13),
    edi_code            VARCHAR(9)  NOT NULL,
    revised_edi_code    VARCHAR(20),
    item_seq            VARCHAR(20),
    std_name            TEXT        NOT NULL,
    entp_name           TEXT,
    drug_spec           TEXT,
    pack_total_qty      INTEGER,
    form_name           VARCHAR(100),
    pack_form           TEXT,
    etc_otc_name        VARCHAR(30),
    special_mgmt_type   VARCHAR(60),
    is_safety_otc       BOOLEAN     NOT NULL DEFAULT FALSE,
    is_special_drug     BOOLEAN     NOT NULL DEFAULT FALSE,
    ingr_code           VARCHAR(20),
    atc_code            VARCHAR(20),
    permit_date         DATE,
    cancel_date         DATE,
    transfer_start_date DATE,
    transfer_end_date   DATE,
    is_serial_excluded  BOOLEAN,
    serial_excl_reason  TEXT,
    reader_type_name    VARCHAR(50),
    remark              TEXT,
    row_hash            VARCHAR(64) NOT NULL,
    first_seen_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted          BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at          TIMESTAMPTZ,
    CONSTRAINT ck_hira_std_code_pack_qty
        CHECK (pack_total_qty IS NULL OR pack_total_qty >= 0),
    CONSTRAINT ck_hira_std_code_row_hash
        CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    CONSTRAINT ck_hira_std_code_soft_del
        CHECK ((NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL))
);

ALTER TABLE src.hira_std_code_master
    ADD COLUMN IF NOT EXISTS is_safety_otc BOOLEAN NOT NULL DEFAULT FALSE;

COMMENT ON TABLE src.hira_std_code_master IS '심평원 약가마스터 의약품표준코드 REST API 원천 마스터 (식약처 item_seq ↔ 심평원 edi_code 공식 브리지)';

DO $do$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger
        WHERE tgrelid = 'src.hira_std_code_master'::regclass
          AND tgname  = 'trg_hira_std_code_master_updated_at'
          AND NOT tgisinternal
    ) THEN
        CREATE TRIGGER trg_hira_std_code_master_updated_at
            BEFORE UPDATE ON src.hira_std_code_master
            FOR EACH ROW WHEN (OLD.* IS DISTINCT FROM NEW.*)
            EXECUTE FUNCTION ops.set_updated_at();
    END IF;
END
$do$;

CREATE INDEX IF NOT EXISTS idx_hira_std_code_item_seq
    ON src.hira_std_code_master (item_seq) WHERE item_seq IS NOT NULL AND NOT is_deleted;
CREATE INDEX IF NOT EXISTS idx_hira_std_code_edi
    ON src.hira_std_code_master (edi_code) WHERE NOT is_deleted;
CREATE INDEX IF NOT EXISTS idx_hira_std_code_ingr
    ON src.hira_std_code_master (ingr_code) WHERE ingr_code IS NOT NULL AND NOT is_deleted;

COMMIT;
