BEGIN;

ALTER TABLE mfds_drugs
    ADD COLUMN IF NOT EXISTS cnsgn_manuf             TEXT,
    ADD COLUMN IF NOT EXISTS ee_doc_id               TEXT,
    ADD COLUMN IF NOT EXISTS ud_doc_id               TEXT,
    ADD COLUMN IF NOT EXISTS nb_doc_id               TEXT,
    ADD COLUMN IF NOT EXISTS insert_file             TEXT,
    ADD COLUMN IF NOT EXISTS reexam_target           TEXT,
    ADD COLUMN IF NOT EXISTS reexam_date             TEXT,
    ADD COLUMN IF NOT EXISTS permit_kind_name        VARCHAR(50),
    ADD COLUMN IF NOT EXISTS entp_no                 VARCHAR(30),
    ADD COLUMN IF NOT EXISTS make_material_flag      VARCHAR(50),
    ADD COLUMN IF NOT EXISTS newdrug_class_name      VARCHAR(100),
    ADD COLUMN IF NOT EXISTS induty_type             VARCHAR(100),
    ADD COLUMN IF NOT EXISTS narcotic_kind_code      VARCHAR(100),
    ADD COLUMN IF NOT EXISTS gbn_name                TEXT,
    ADD COLUMN IF NOT EXISTS total_content           TEXT,
    ADD COLUMN IF NOT EXISTS bizrno                  VARCHAR(20),
    ADD COLUMN IF NOT EXISTS data_protect_start_date VARCHAR(20),
    ADD COLUMN IF NOT EXISTS data_protect_end_date   VARCHAR(20);

UPDATE mfds_drugs
SET
    cnsgn_manuf             = raw_payload ->> 'CNSGN_MANUF',
    ee_doc_id               = raw_payload ->> 'EE_DOC_ID',
    ud_doc_id               = raw_payload ->> 'UD_DOC_ID',
    nb_doc_id               = raw_payload ->> 'NB_DOC_ID',
    insert_file             = raw_payload ->> 'INSERT_FILE',
    reexam_target           = raw_payload ->> 'REEXAM_TARGET',
    reexam_date             = raw_payload ->> 'REEXAM_DATE',
    permit_kind_name        = raw_payload ->> 'PERMIT_KIND_NAME',
    entp_no                 = raw_payload ->> 'ENTP_NO',
    make_material_flag      = raw_payload ->> 'MAKE_MATERIAL_FLAG',
    newdrug_class_name      = raw_payload ->> 'NEWDRUG_CLASS_NAME',
    induty_type             = raw_payload ->> 'INDUTY_TYPE',
    narcotic_kind_code      = raw_payload ->> 'NARCOTIC_KIND_CODE',
    gbn_name                = raw_payload ->> 'GBN_NAME',
    total_content           = raw_payload ->> 'TOTAL_CONTENT',
    bizrno                  = raw_payload ->> 'BIZRNO',
    data_protect_start_date = raw_payload ->> 'DATA_PROTECT_START_DATE',
    data_protect_end_date   = raw_payload ->> 'DATA_PROTECT_END_DATE'
WHERE raw_payload IS NOT NULL;

ANALYZE mfds_drugs;
COMMIT;
