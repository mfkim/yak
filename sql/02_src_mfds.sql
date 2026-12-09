-- =============================================================================
-- 02_src_mfds.sql : 국내 식약처 Open API 원천 테이블 16종 (src 스키마, 총 414컬럼)
-- -----------------------------------------------------------------------------
-- 요구 버전 : PostgreSQL 12+
-- 실행 방법 : psql -v ON_ERROR_STOP=1 -U yak -d yak -f sql/02_src_mfds.sql
--   ※ 주의  : -v ON_ERROR_STOP=1 필수, psql -1 / --single-transaction 금지
-- 배열 순서 : [1] 허가목록 -> [2] 허가상세 -> [3] 주성분상세 -> [4~7] 낱알·개요·생동·대조
--             -> [8~14] 품목 DUR 7종 -> [15] 성분 병용금기 -> [16] 회수·판매중지
-- =============================================================================

-- =============================================================================
-- PHASE 1 : 테이블 16종 · 주석 · NOT VALID 제약 · 트리거
-- =============================================================================
BEGIN;

SET LOCAL lock_timeout = '5s';

-- -----------------------------------------------------------------------------
-- [1] src.mfds_drug_prmsn_list : 의약품 제품 허가 목록 (15095677/getDrugPrdtPrmsnInq08)
--     API 21키 + 증분메타 5 = 26컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_drug_prmsn_list (
    item_seq         VARCHAR(20) PRIMARY KEY,
    item_name        TEXT        NOT NULL,
    item_eng_name    TEXT,
    entp_name        TEXT,
    entp_eng_name    TEXT,
    entp_seq         VARCHAR(30),
    entp_no          VARCHAR(30),
    biz_reg_no       VARCHAR(20),
    permit_date      DATE,
    industry_type    VARCHAR(50),
    item_std_code    VARCHAR(30),
    etc_otc_name     VARCHAR(30),
    product_type     TEXT,
    permit_no        VARCHAR(50),
    main_ingr_eng    TEXT,
    main_ingr_count  INTEGER,
    big_image_url    TEXT,
    permit_kind_code VARCHAR(30),
    cancel_date      DATE,
    cancel_status    VARCHAR(20),
    edi_code_raw     TEXT,
    row_hash         VARCHAR(64) NOT NULL,
    first_seen_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted       BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at       TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_drug_prmsn_list IS '식약처 의약품 제품 허가 목록 (15095677/getDrugPrdtPrmsnInq08)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.biz_reg_no      IS '원천: BIZRNO (사업자등록번호)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.permit_date     IS '원천: ITEM_PERMIT_DATE (품목허가일자)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.industry_type   IS '원천: INDUTY (업종 구분)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.item_std_code   IS '원천: PRDLST_STDR_CODE (품목기준코드)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.etc_otc_name    IS '원천: SPCLTY_PBLC (전문/일반 구분)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.product_type    IS '원천: PRDUCT_TYPE ([01140]해열.진통.소염제 등)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.permit_no       IS '원천: PRDUCT_PRMISN_NO (품목허가번호)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.main_ingr_eng   IS '원천: ITEM_INGR_NAME (영문 주성분 목록)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.main_ingr_count IS '원천: ITEM_INGR_CNT (주성분 개수)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.big_image_url   IS '원천: BIG_PRDT_IMG_URL (큰 제품 이미지 URL)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.cancel_status   IS '원천: CANCEL_NAME (허가상태)';
COMMENT ON COLUMN src.mfds_drug_prmsn_list.edi_code_raw    IS '원천: EDI_CODE (원문 보험코드)';

-- -----------------------------------------------------------------------------
-- [2] src.mfds_drugs : 의약품 제품 허가정보 상세 (15095677/getDrugPrdtPrmsnDtlInq08)
--     API 44키 + 증분메타 5 = 49컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_drugs (
    item_seq                VARCHAR(20)  PRIMARY KEY,
    item_name               TEXT         NOT NULL,
    item_eng_name           TEXT,
    entp_name               TEXT,
    entp_eng_name           TEXT,
    entp_no                 VARCHAR(30),
    biz_reg_no              VARCHAR(20),
    consign_manufacturer    TEXT,
    etc_otc_code            VARCHAR(20),
    permit_kind_name        VARCHAR(50),
    product_category        VARCHAR(50),
    industry_type           VARCHAR(100),
    new_drug_class          VARCHAR(100),
    narcotic_kind           VARCHAR(100),
    is_rare_drug            BOOLEAN,
    atc_code                VARCHAR(20),
    cancel_status           VARCHAR(20),
    permit_date             DATE,
    cancel_date             DATE,
    change_date             DATE,
    reexam_target           TEXT,
    reexam_period           TEXT,
    data_protect_start_date DATE,
    data_protect_end_date   DATE,
    change_history          TEXT,
    appearance              TEXT,
    total_content           TEXT,
    package_unit            TEXT,
    storage_method          TEXT,
    validity_period         TEXT,
    material_raw            TEXT,
    main_ingr_kor           TEXT,
    main_ingr_eng           TEXT,
    additives_raw           TEXT,
    edi_code_raw            TEXT,
    barcode_raw             TEXT,
    ee_doc_url              TEXT,
    ud_doc_url              TEXT,
    nb_doc_url              TEXT,
    insert_file_url         TEXT,
    ee_doc_text             TEXT,
    ud_doc_text             TEXT,
    nb_doc_text             TEXT,
    pn_doc_text             TEXT,
    row_hash                VARCHAR(64)  NOT NULL,
    first_seen_at           TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    is_deleted              BOOLEAN      NOT NULL DEFAULT FALSE,
    deleted_at              TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_drugs IS '식약처 의약품 제품 허가정보 상세 (15095677/getDrugPrdtPrmsnDtlInq08)';
COMMENT ON COLUMN src.mfds_drugs.biz_reg_no              IS '원천: BIZRNO (사업자등록번호)';
COMMENT ON COLUMN src.mfds_drugs.consign_manufacturer    IS '원천: CNSGN_MANUF (위탁제조업체)';
COMMENT ON COLUMN src.mfds_drugs.product_category        IS '원천: MAKE_MATERIAL_FLAG (완제의약품/원료의약품)';
COMMENT ON COLUMN src.mfds_drugs.industry_type           IS '원천: INDUTY_TYPE (업종 구분)';
COMMENT ON COLUMN src.mfds_drugs.new_drug_class          IS '원천: NEWDRUG_CLASS_NAME (신약 구분)';
COMMENT ON COLUMN src.mfds_drugs.narcotic_kind           IS '원천: NARCOTIC_KIND_CODE (마약/향정/한외마약)';
COMMENT ON COLUMN src.mfds_drugs.is_rare_drug            IS '원천: RARE_DRUG_YN (Y->TRUE, N->FALSE, 공란->NULL)';
COMMENT ON COLUMN src.mfds_drugs.cancel_status           IS '원천: CANCEL_NAME (정상/취하/유효기간만료/취소 등)';
COMMENT ON COLUMN src.mfds_drugs.permit_date             IS '원천: ITEM_PERMIT_DATE';
COMMENT ON COLUMN src.mfds_drugs.reexam_period           IS '원천: REEXAM_DATE (재심사 기간 문자열)';
COMMENT ON COLUMN src.mfds_drugs.change_history          IS '원천: GBN_NAME (변경이력 요약)';
COMMENT ON COLUMN src.mfds_drugs.appearance              IS '원천: CHART (성상)';
COMMENT ON COLUMN src.mfds_drugs.package_unit            IS '원천: PACK_UNIT (포장단위)';
COMMENT ON COLUMN src.mfds_drugs.validity_period         IS '원천: VALID_TERM (유효기간)';
COMMENT ON COLUMN src.mfds_drugs.material_raw            IS '원천: MATERIAL_NAME (원료약품 및 분량 원문)';
COMMENT ON COLUMN src.mfds_drugs.main_ingr_kor           IS '원천: MAIN_ITEM_INGR (주성분 한글 원문)';
COMMENT ON COLUMN src.mfds_drugs.additives_raw           IS '원천: INGR_NAME (첨가제 원문)';
COMMENT ON COLUMN src.mfds_drugs.edi_code_raw            IS '원천: EDI_CODE';
COMMENT ON COLUMN src.mfds_drugs.barcode_raw             IS '원천: BAR_CODE';
COMMENT ON COLUMN src.mfds_drugs.ee_doc_url              IS '원천: EE_DOC_ID (효능효과 PDF URL)';
COMMENT ON COLUMN src.mfds_drugs.ud_doc_url              IS '원천: UD_DOC_ID (용법용량 PDF URL)';
COMMENT ON COLUMN src.mfds_drugs.nb_doc_url              IS '원천: NB_DOC_ID (주의사항 PDF URL)';
COMMENT ON COLUMN src.mfds_drugs.insert_file_url         IS '원천: INSERT_FILE (첨부문서 URL)';
COMMENT ON COLUMN src.mfds_drugs.ee_doc_text             IS '원천: EE_DOC_DATA (XML 정제)';
COMMENT ON COLUMN src.mfds_drugs.ud_doc_text             IS '원천: UD_DOC_DATA (XML 정제)';
COMMENT ON COLUMN src.mfds_drugs.nb_doc_text             IS '원천: NB_DOC_DATA (XML 정제)';
COMMENT ON COLUMN src.mfds_drugs.pn_doc_text             IS '원천: PN_DOC_DATA (전문가용 문서 XML 정제)';

-- -----------------------------------------------------------------------------
-- [3] src.mfds_drug_main_ingrs : 의약품 제품 주성분 상세 (15095677/getDrugPrdtMcpnDtlInq08)
--     합성PK 1 + API 13키 + 증분메타 5 = 19컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_drug_main_ingrs (
    ingr_key            VARCHAR(32) PRIMARY KEY,
    item_seq            VARCHAR(20) NOT NULL,
    item_name           TEXT,
    entp_name           TEXT,
    entp_permit_no      VARCHAR(30),
    biz_reg_no          VARCHAR(20),
    total_amount_seq    VARCHAR(20),
    material_seq        VARCHAR(20),
    material_code       VARCHAR(30),
    material_name       TEXT,
    quantity            TEXT,
    unit_name           VARCHAR(50),
    main_ingr_eng       TEXT,
    active_content_note TEXT,
    row_hash            VARCHAR(64) NOT NULL,
    first_seen_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted          BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at          TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_drug_main_ingrs IS '식약처 의약품 제품 주성분 상세 1:N (15095677/getDrugPrdtMcpnDtlInq08)';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.ingr_key            IS 'ETL 결정적 SHA-256[:32] 키';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.item_name           IS '원천: PRDUCT';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.entp_name           IS '원천: ENTRPS';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.entp_permit_no      IS '원천: ENTRPS_PRMISN_NO';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.biz_reg_no          IS '원천: BIZRNO';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.total_amount_seq    IS '원천: TAMT_SEQ';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.material_seq        IS '원천: MTRAL_SN';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.material_code       IS '원천: MTRAL_CODE (Mxxxxxx)';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.material_name       IS '원천: MTRAL_NM';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.quantity            IS '원천: QNT';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.unit_name           IS '원천: INGD_UNIT_CD';
COMMENT ON COLUMN src.mfds_drug_main_ingrs.active_content_note IS '원천: CPNT_CTNT_CONT';

-- -----------------------------------------------------------------------------
-- [4] src.mfds_drug_idents : 의약품 낱알식별 정보 (15057639)
--     API 33키 + 증분메타 5 = 38컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_drug_idents (
    item_seq           VARCHAR(20) PRIMARY KEY,
    item_name          TEXT,
    item_eng_name      TEXT,
    entp_seq           TEXT,
    entp_name          TEXT,
    biz_reg_no         TEXT,
    appearance         TEXT,
    image_url          TEXT,
    print_front        TEXT,
    print_back         TEXT,
    drug_shape         TEXT,
    color_front        TEXT,
    color_back         TEXT,
    line_front         TEXT,
    line_back          TEXT,
    length_long        TEXT,
    length_short       TEXT,
    thickness          TEXT,
    dosage_form_name   TEXT,
    class_no           TEXT,
    class_name         TEXT,
    etc_otc_name       TEXT,
    mark_front_desc    TEXT,
    mark_back_desc     TEXT,
    mark_front_img_url TEXT,
    mark_back_img_url  TEXT,
    mark_front_code    TEXT,
    mark_back_code     TEXT,
    edi_code_raw       TEXT,
    std_code_raw       TEXT,
    permit_date        DATE,
    image_regist_date  DATE,
    change_date        DATE,
    row_hash           VARCHAR(64) NOT NULL,
    first_seen_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted         BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at         TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_drug_idents IS '식약처 의약품 낱알식별 정보 (15057639/getMdcinGrnIdntfcInfoList03)';
COMMENT ON COLUMN src.mfds_drug_idents.biz_reg_no         IS '원천: BIZRNO';
COMMENT ON COLUMN src.mfds_drug_idents.appearance         IS '원천: CHART';
COMMENT ON COLUMN src.mfds_drug_idents.image_url          IS '원천: ITEM_IMAGE';
COMMENT ON COLUMN src.mfds_drug_idents.color_front        IS '원천: COLOR_CLASS1';
COMMENT ON COLUMN src.mfds_drug_idents.color_back         IS '원천: COLOR_CLASS2';
COMMENT ON COLUMN src.mfds_drug_idents.length_long        IS '원천: LENG_LONG';
COMMENT ON COLUMN src.mfds_drug_idents.length_short       IS '원천: LENG_SHORT';
COMMENT ON COLUMN src.mfds_drug_idents.thickness          IS '원천: THICK';
COMMENT ON COLUMN src.mfds_drug_idents.dosage_form_name   IS '원천: FORM_CODE_NAME';
COMMENT ON COLUMN src.mfds_drug_idents.mark_front_desc    IS '원천: MARK_CODE_FRONT_ANAL';
COMMENT ON COLUMN src.mfds_drug_idents.mark_back_desc     IS '원천: MARK_CODE_BACK_ANAL';
COMMENT ON COLUMN src.mfds_drug_idents.mark_front_img_url IS '원천: MARK_CODE_FRONT_IMG';
COMMENT ON COLUMN src.mfds_drug_idents.mark_back_img_url  IS '원천: MARK_CODE_BACK_IMG';
COMMENT ON COLUMN src.mfds_drug_idents.mark_front_code    IS '원천: MARK_CODE_FRONT';
COMMENT ON COLUMN src.mfds_drug_idents.mark_back_code     IS '원천: MARK_CODE_BACK';
COMMENT ON COLUMN src.mfds_drug_idents.edi_code_raw       IS '원천: EDI_CODE';
COMMENT ON COLUMN src.mfds_drug_idents.std_code_raw       IS '원천: STD_CD';
COMMENT ON COLUMN src.mfds_drug_idents.permit_date        IS '원천: ITEM_PERMIT_DATE';
COMMENT ON COLUMN src.mfds_drug_idents.image_regist_date  IS '원천: IMG_REGIST_TS';

-- -----------------------------------------------------------------------------
-- [5] src.mfds_drug_guides : 의약품개요정보 e약은요 (15075057)
--     API 14키 + 증분메타 5 = 19컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_drug_guides (
    item_seq         VARCHAR(20) PRIMARY KEY,
    item_name        TEXT,
    entp_name        TEXT,
    biz_reg_no       TEXT,
    efficacy_text    TEXT,
    usage_text       TEXT,
    warning_text     TEXT,
    precaution_text  TEXT,
    interaction_text TEXT,
    side_effect_text TEXT,
    storage_text     TEXT,
    image_url        TEXT,
    open_date        DATE,
    update_date      DATE,
    row_hash         VARCHAR(64) NOT NULL,
    first_seen_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted       BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at       TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_drug_guides IS '식약처 의약품개요정보 e약은요 (15075057/getDrbEasyDrugList)';
COMMENT ON COLUMN src.mfds_drug_guides.biz_reg_no       IS '원천: bizrno';
COMMENT ON COLUMN src.mfds_drug_guides.efficacy_text    IS '원천: efcyQesitm (HTML 정제)';
COMMENT ON COLUMN src.mfds_drug_guides.usage_text       IS '원천: useMethodQesitm (HTML 정제)';
COMMENT ON COLUMN src.mfds_drug_guides.warning_text     IS '원천: atpnWarnQesitm (HTML 정제)';
COMMENT ON COLUMN src.mfds_drug_guides.precaution_text  IS '원천: atpnQesitm (HTML 정제)';
COMMENT ON COLUMN src.mfds_drug_guides.interaction_text IS '원천: intrcQesitm (HTML 정제)';
COMMENT ON COLUMN src.mfds_drug_guides.side_effect_text IS '원천: seQesitm (HTML 정제)';
COMMENT ON COLUMN src.mfds_drug_guides.storage_text     IS '원천: depositMethodQesitm (HTML 정제)';
COMMENT ON COLUMN src.mfds_drug_guides.image_url        IS '원천: itemImage';
COMMENT ON COLUMN src.mfds_drug_guides.open_date        IS '원천: openDe';
COMMENT ON COLUMN src.mfds_drug_guides.update_date      IS '원천: updateDe';

-- -----------------------------------------------------------------------------
-- [6] src.mfds_drug_bioeq : 생물학적동등성인정품목 (15058447)
--     API 8키 + 증분메타 5 = 13컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_drug_bioeq (
    item_seq         VARCHAR(20) PRIMARY KEY,
    item_name        TEXT,
    entp_name        TEXT,
    biz_reg_no       VARCHAR(30),
    ingr_kor_name    TEXT,
    ingr_qty         TEXT,
    dosage_form_name TEXT,
    notice_date      DATE,
    row_hash         VARCHAR(64) NOT NULL,
    first_seen_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted       BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at       TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_drug_bioeq IS '식약처 생물학적동등성인정품목 (15058447/getMdcBioEqList01)';
COMMENT ON COLUMN src.mfds_drug_bioeq.biz_reg_no       IS '원천: BIZRNO';
COMMENT ON COLUMN src.mfds_drug_bioeq.dosage_form_name IS '원천: SHAPE_CODE_NAME';
COMMENT ON COLUMN src.mfds_drug_bioeq.notice_date      IS '원천: BIOEQ_PRODT_NOTICE_DATE';

-- -----------------------------------------------------------------------------
-- [7] src.mfds_drug_comp : 대조약조회 (15058806)
--     API 8키 + 증분메타 5 = 13컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_drug_comp (
    item_seq         VARCHAR(20) PRIMARY KEY,
    item_name        TEXT,
    entp_name        TEXT,
    biz_reg_no       VARCHAR(30),
    ingr_name        TEXT,
    comp_drug_type   TEXT,
    dosage_form_name TEXT,
    notice_date      DATE,
    row_hash         VARCHAR(64) NOT NULL,
    first_seen_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted       BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at       TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_drug_comp IS '식약처 대조약조회 마스터 (15058806/getMdcCompDrugList04)';
COMMENT ON COLUMN src.mfds_drug_comp.biz_reg_no       IS '원천: BIZRNO';
COMMENT ON COLUMN src.mfds_drug_comp.comp_drug_type   IS '원천: COMP_DRUG_GB_KOR';
COMMENT ON COLUMN src.mfds_drug_comp.dosage_form_name IS '원천: SHAPE_CODE_NAME';
COMMENT ON COLUMN src.mfds_drug_comp.notice_date      IS '원천: BIOEQ_NOTICE_DATE';

-- -----------------------------------------------------------------------------
-- [8]~[12] 식약처 품목 DUR 기본 5종 (연령·임부·노인·용량·투여기간)
--          각 테이블: 합성PK 1 + API 21키 + 증분메타 5 = 27컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_dur_age (
    rule_key           VARCHAR(32) PRIMARY KEY,
    type_name          TEXT,
    item_seq           VARCHAR(20) NOT NULL,
    item_name          TEXT,
    entp_name          TEXT,
    etc_otc_name       TEXT,
    class_code         TEXT,
    class_name         TEXT,
    appearance         TEXT,
    form_name          TEXT,
    mix_type           TEXT,
    ingr_code          TEXT,
    ingr_name          TEXT,
    ingr_eng_name      TEXT,
    ingr_eng_full_name TEXT,
    mix_ingr           TEXT,
    main_ingr          TEXT,
    prohibit_content   TEXT,
    remark             TEXT,
    permit_date        DATE,
    notice_date        DATE,
    change_date        DATE,
    row_hash           VARCHAR(64) NOT NULL,
    first_seen_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted         BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at         TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_dur_age IS '식약처 DUR 특정연령대금기 (15059486/getSpcifyAgrdeTabooInfoList03)';
COMMENT ON COLUMN src.mfds_dur_age.appearance         IS '원천: CHART';
COMMENT ON COLUMN src.mfds_dur_age.ingr_eng_full_name IS '원천: INGR_ENG_NAME_FULL';
COMMENT ON COLUMN src.mfds_dur_age.prohibit_content   IS '원천: PROHBT_CONTENT';
COMMENT ON COLUMN src.mfds_dur_age.permit_date        IS '원천: ITEM_PERMIT_DATE';
COMMENT ON COLUMN src.mfds_dur_age.notice_date        IS '원천: NOTIFICATION_DATE';

CREATE TABLE IF NOT EXISTS src.mfds_dur_pregnancy (
    rule_key           VARCHAR(32) PRIMARY KEY,
    type_name          TEXT,
    item_seq           VARCHAR(20) NOT NULL,
    item_name          TEXT,
    entp_name          TEXT,
    etc_otc_name       TEXT,
    class_code         TEXT,
    class_name         TEXT,
    appearance         TEXT,
    form_name          TEXT,
    mix_type           TEXT,
    ingr_code          TEXT,
    ingr_name          TEXT,
    ingr_eng_name      TEXT,
    ingr_eng_full_name TEXT,
    mix_ingr           TEXT,
    main_ingr          TEXT,
    prohibit_content   TEXT,
    remark             TEXT,
    permit_date        DATE,
    notice_date        DATE,
    change_date        DATE,
    row_hash           VARCHAR(64) NOT NULL,
    first_seen_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted         BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at         TIMESTAMPTZ
);

COMMENT ON TABLE src.mfds_dur_pregnancy IS '식약처 DUR 임부금기 (15059486/getPwnmTabooInfoList03)';

CREATE TABLE IF NOT EXISTS src.mfds_dur_elderly (
    rule_key           VARCHAR(32) PRIMARY KEY,
    type_name          TEXT,
    item_seq           VARCHAR(20) NOT NULL,
    item_name          TEXT,
    entp_name          TEXT,
    etc_otc_name       TEXT,
    class_code         TEXT,
    class_name         TEXT,
    appearance         TEXT,
    form_name          TEXT,
    mix_type           TEXT,
    ingr_code          TEXT,
    ingr_name          TEXT,
    ingr_eng_name      TEXT,
    ingr_eng_full_name TEXT,
    mix_ingr           TEXT,
    main_ingr          TEXT,
    prohibit_content   TEXT,
    remark             TEXT,
    permit_date        DATE,
    notice_date        DATE,
    change_date        DATE,
    row_hash           VARCHAR(64) NOT NULL,
    first_seen_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted         BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at         TIMESTAMPTZ
);

COMMENT ON TABLE src.mfds_dur_elderly IS '식약처 DUR 노인주의 (15059486/getOdsnAtentInfoList03)';

CREATE TABLE IF NOT EXISTS src.mfds_dur_dosage (
    rule_key           VARCHAR(32) PRIMARY KEY,
    type_name          TEXT,
    item_seq           VARCHAR(20) NOT NULL,
    item_name          TEXT,
    entp_name          TEXT,
    etc_otc_name       TEXT,
    class_code         TEXT,
    class_name         TEXT,
    appearance         TEXT,
    form_name          TEXT,
    mix_type           TEXT,
    ingr_code          TEXT,
    ingr_name          TEXT,
    ingr_eng_name      TEXT,
    ingr_eng_full_name TEXT,
    mix_ingr           TEXT,
    main_ingr          TEXT,
    prohibit_content   TEXT,
    remark             TEXT,
    permit_date        DATE,
    notice_date        DATE,
    change_date        DATE,
    row_hash           VARCHAR(64) NOT NULL,
    first_seen_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted         BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at         TIMESTAMPTZ
);

COMMENT ON TABLE src.mfds_dur_dosage IS '식약처 DUR 용량주의 (15059486/getCpctyAtentInfoList03)';

CREATE TABLE IF NOT EXISTS src.mfds_dur_duration (
    rule_key           VARCHAR(32) PRIMARY KEY,
    type_name          TEXT,
    item_seq           VARCHAR(20) NOT NULL,
    item_name          TEXT,
    entp_name          TEXT,
    etc_otc_name       TEXT,
    class_code         TEXT,
    class_name         TEXT,
    appearance         TEXT,
    form_name          TEXT,
    mix_type           TEXT,
    ingr_code          TEXT,
    ingr_name          TEXT,
    ingr_eng_name      TEXT,
    ingr_eng_full_name TEXT,
    mix_ingr           TEXT,
    main_ingr          TEXT,
    prohibit_content   TEXT,
    remark             TEXT,
    permit_date        DATE,
    notice_date        DATE,
    change_date        DATE,
    row_hash           VARCHAR(64) NOT NULL,
    first_seen_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted         BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at         TIMESTAMPTZ
);

COMMENT ON TABLE src.mfds_dur_duration IS '식약처 DUR 투여기간주의 (15059486/getMdctnPdAtentInfoList03)';

-- -----------------------------------------------------------------------------
-- [13] src.mfds_dur_efficacy_dup : DUR 효능군중복주의 (15059486)
--      합성PK 1 + API 28키 + 증분메타 5 = 34컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_dur_efficacy_dup (
    rule_key           VARCHAR(32) PRIMARY KEY,
    dur_seq            TEXT,
    type_name          TEXT,
    item_seq           VARCHAR(20) NOT NULL,
    item_name          TEXT,
    entp_name          TEXT,
    biz_reg_no         TEXT,
    etc_otc_code       TEXT,
    etc_otc_name       TEXT,
    class_code         TEXT,
    class_name         TEXT,
    appearance         TEXT,
    form_code          TEXT,
    form_code_name     TEXT,
    form_name          TEXT,
    mix_type           TEXT,
    ingr_code          TEXT,
    ingr_name          TEXT,
    ingr_eng_name      TEXT,
    ingr_eng_full_name TEXT,
    mix_ingr           TEXT,
    main_ingr          TEXT,
    effect_group_name  TEXT,
    series_name        TEXT,
    prohibit_content   TEXT,
    remark             TEXT,
    permit_date        DATE,
    notice_date        DATE,
    change_date        DATE,
    row_hash           VARCHAR(64) NOT NULL,
    first_seen_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted         BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at         TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_dur_efficacy_dup IS '식약처 DUR 효능군중복주의 (15059486/getEfcyDplctInfoList03)';
COMMENT ON COLUMN src.mfds_dur_efficacy_dup.biz_reg_no        IS '원천: BIZRNO';
COMMENT ON COLUMN src.mfds_dur_efficacy_dup.appearance        IS '원천: CHART';
COMMENT ON COLUMN src.mfds_dur_efficacy_dup.mix_type          IS '원천: MIX';
COMMENT ON COLUMN src.mfds_dur_efficacy_dup.effect_group_name IS '원천: EFFECT_NAME (효능군명)';
COMMENT ON COLUMN src.mfds_dur_efficacy_dup.series_name       IS '원천: SERS_NAME (계열명)';
COMMENT ON COLUMN src.mfds_dur_efficacy_dup.prohibit_content  IS '원천: PROHBT_CONTENT';
COMMENT ON COLUMN src.mfds_dur_efficacy_dup.permit_date       IS '원천: ITEM_PERMIT_DATE';
COMMENT ON COLUMN src.mfds_dur_efficacy_dup.notice_date       IS '원천: NOTIFICATION_DATE';

-- -----------------------------------------------------------------------------
-- [14] src.mfds_dur_split : DUR 서방정분할주의 (15059486)
--      합성PK 1 + API 16키 + 증분메타 5 = 22컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_dur_split (
    rule_key         VARCHAR(32) PRIMARY KEY,
    type_name        TEXT,
    item_seq         VARCHAR(20) NOT NULL,
    item_name        TEXT,
    entp_name        TEXT,
    biz_reg_no       TEXT,
    etc_otc_name     TEXT,
    class_code       TEXT,
    class_name       TEXT,
    appearance       TEXT,
    form_code_name   TEXT,
    mix_type         TEXT,
    main_ingr        TEXT,
    prohibit_content TEXT,
    remark           TEXT,
    permit_date      DATE,
    change_date      DATE,
    row_hash         VARCHAR(64) NOT NULL,
    first_seen_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted       BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at       TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_dur_split IS '식약처 DUR 서방정분할주의 (15059486/getSeobangjeongPartitnAtentInfoList03)';
COMMENT ON COLUMN src.mfds_dur_split.biz_reg_no       IS '원천: BIZRNO';
COMMENT ON COLUMN src.mfds_dur_split.appearance       IS '원천: CHART';
COMMENT ON COLUMN src.mfds_dur_split.mix_type         IS '원천: MIX';
COMMENT ON COLUMN src.mfds_dur_split.prohibit_content IS '원천: PROHBT_CONTENT';
COMMENT ON COLUMN src.mfds_dur_split.permit_date      IS '원천: ITEM_PERMIT_DATE';

-- -----------------------------------------------------------------------------
-- [15] src.mfds_dur_ingr_combo : DUR 성분 병용금기 (15056780)
--      합성PK 1 + API 19키 + 증분메타 5 = 25컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_dur_ingr_combo (
    combo_key             VARCHAR(32) PRIMARY KEY,
    type_name             TEXT,
    ingr_code             VARCHAR(20) NOT NULL,
    ingr_kor_name         TEXT,
    ingr_eng_name         TEXT,
    mix_type              TEXT,
    mix_ingr              TEXT,
    origin_raw            TEXT,
    ingr_class            TEXT,
    mixture_ingr_code     VARCHAR(20) NOT NULL,
    mixture_ingr_kor_name TEXT,
    mixture_ingr_eng_name TEXT,
    mixture_mix_type      TEXT,
    mixture_mix_ingr      TEXT,
    mixture_origin_raw    TEXT,
    mixture_class         TEXT,
    prohibit_content      TEXT,
    remark                TEXT,
    status_name           VARCHAR(20),
    notice_date           DATE,
    row_hash              VARCHAR(64) NOT NULL,
    first_seen_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted            BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at            TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_dur_ingr_combo IS '식약처 DUR 성분 병용금기 (15056780/getUsjntTabooInfoList02)';
COMMENT ON COLUMN src.mfds_dur_ingr_combo.mix_ingr           IS '원천: MIX';
COMMENT ON COLUMN src.mfds_dur_ingr_combo.origin_raw         IS '원천: ORI ([Mxxxxxx] 원료코드 목록)';
COMMENT ON COLUMN src.mfds_dur_ingr_combo.ingr_class         IS '원천: CLASS';
COMMENT ON COLUMN src.mfds_dur_ingr_combo.mixture_mix_ingr   IS '원천: MIXTURE_MIX';
COMMENT ON COLUMN src.mfds_dur_ingr_combo.mixture_origin_raw IS '원천: MIXTURE_ORI';
COMMENT ON COLUMN src.mfds_dur_ingr_combo.prohibit_content   IS '원천: PROHBT_CONTENT';
COMMENT ON COLUMN src.mfds_dur_ingr_combo.status_name        IS '원천: DEL_YN (정상/삭제)';
COMMENT ON COLUMN src.mfds_dur_ingr_combo.notice_date        IS '원천: NOTIFICATION_DATE';

-- -----------------------------------------------------------------------------
-- [16] src.mfds_drug_recalls : 의약품 회수·판매중지 명령 (Service05)
--      합성PK 1 + API 15키 + 증분메타 5 = 21컬럼
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS src.mfds_drug_recalls (
    recall_key            VARCHAR(32) PRIMARY KEY,
    item_seq              VARCHAR(20),
    item_name             TEXT,
    entp_name             TEXT,
    entp_address          TEXT,
    biz_reg_no            VARCHAR(30),
    std_code_raw          TEXT,
    recall_reason         TEXT,
    lot_no                TEXT,
    manufacture_date_raw  VARCHAR(50),
    shelf_life_raw        TEXT,
    package_unit          TEXT,
    command_timestamp_raw VARCHAR(20),
    command_date          DATE,
    open_end_date         DATE,
    remark                TEXT,
    row_hash              VARCHAR(64) NOT NULL,
    first_seen_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_deleted            BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at            TIMESTAMPTZ
);

COMMENT ON TABLE  src.mfds_drug_recalls IS '식약처 의약품 회수·판매중지 명령 (MdcinRtrvlSleStpgeInfoService05)';
COMMENT ON COLUMN src.mfds_drug_recalls.recall_key            IS 'ETL 결정적 SHA-256[:32] 키';
COMMENT ON COLUMN src.mfds_drug_recalls.item_name             IS '원천: PRDUCT';
COMMENT ON COLUMN src.mfds_drug_recalls.entp_name             IS '원천: ENTRPS';
COMMENT ON COLUMN src.mfds_drug_recalls.entp_address          IS '원천: ENTRPS_ADRES';
COMMENT ON COLUMN src.mfds_drug_recalls.biz_reg_no            IS '원천: BIZRNO';
COMMENT ON COLUMN src.mfds_drug_recalls.std_code_raw          IS '원천: STD_CD';
COMMENT ON COLUMN src.mfds_drug_recalls.recall_reason         IS '원천: RTRVL_RESN';
COMMENT ON COLUMN src.mfds_drug_recalls.lot_no                IS '원천: MNFCTUR_NO';
COMMENT ON COLUMN src.mfds_drug_recalls.manufacture_date_raw  IS '원천: MNFCTUR_DT';
COMMENT ON COLUMN src.mfds_drug_recalls.shelf_life_raw        IS '원천: USGPD';
COMMENT ON COLUMN src.mfds_drug_recalls.package_unit          IS '원천: PACKNG_UNIT';
COMMENT ON COLUMN src.mfds_drug_recalls.command_timestamp_raw IS '원천: RTRVL_CMMND_DT';
COMMENT ON COLUMN src.mfds_drug_recalls.command_date          IS '원천: RECALL_COMMAND_DATE (DATE 정형화)';
COMMENT ON COLUMN src.mfds_drug_recalls.open_end_date         IS '원천: OPEN_END_DATE (DATE 정형화)';
COMMENT ON COLUMN src.mfds_drug_recalls.remark                IS '원천: RM';

-- -----------------------------------------------------------------------------
-- 공통 CHECK 제약조건 NOT VALID 등록 (43개: 공통 32 + 도메인/합성키 11)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t       TEXT;
    tbl_oid OID;
    r       RECORD;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'mfds_drug_prmsn_list', 'mfds_drugs', 'mfds_drug_main_ingrs',
        'mfds_drug_idents', 'mfds_drug_guides', 'mfds_drug_bioeq', 'mfds_drug_comp',
        'mfds_dur_age', 'mfds_dur_pregnancy', 'mfds_dur_elderly',
        'mfds_dur_dosage', 'mfds_dur_duration', 'mfds_dur_efficacy_dup',
        'mfds_dur_split', 'mfds_dur_ingr_combo', 'mfds_drug_recalls'
    ]
    LOOP
        tbl_oid := to_regclass(format('%I.%I', 'src', t));

        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = tbl_oid AND conname = 'ck_' || t || '_row_hash') THEN
            EXECUTE format(
                'ALTER TABLE src.%I ADD CONSTRAINT %I CHECK (row_hash ~ ''^[0-9a-f]{64}$'') NOT VALID',
                t, 'ck_' || t || '_row_hash'
            );
        END IF;

        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = tbl_oid AND conname = 'ck_' || t || '_soft_del') THEN
            EXECUTE format(
                'ALTER TABLE src.%I ADD CONSTRAINT %I CHECK ((NOT is_deleted AND deleted_at IS NULL) OR (is_deleted AND deleted_at IS NOT NULL)) NOT VALID',
                t, 'ck_' || t || '_soft_del'
            );
        END IF;
    END LOOP;

    FOR r IN
        SELECT * FROM (VALUES
            ('mfds_drug_prmsn_list',  'ck_prmsn_list_ingr_cnt', $c$CHECK (main_ingr_count IS NULL OR main_ingr_count >= 0)$c$),
            ('mfds_drug_main_ingrs',  'ck_main_ingrs_key_hex',  $c$CHECK (ingr_key   ~ '^[0-9a-f]{32}$')$c$),
            ('mfds_dur_age',          'ck_dur_age_key_hex',     $c$CHECK (rule_key   ~ '^[0-9a-f]{32}$')$c$),
            ('mfds_dur_pregnancy',    'ck_dur_preg_key_hex',    $c$CHECK (rule_key   ~ '^[0-9a-f]{32}$')$c$),
            ('mfds_dur_elderly',      'ck_dur_elder_key_hex',   $c$CHECK (rule_key   ~ '^[0-9a-f]{32}$')$c$),
            ('mfds_dur_dosage',       'ck_dur_dosage_key_hex',  $c$CHECK (rule_key   ~ '^[0-9a-f]{32}$')$c$),
            ('mfds_dur_duration',     'ck_dur_dur_key_hex',     $c$CHECK (rule_key   ~ '^[0-9a-f]{32}$')$c$),
            ('mfds_dur_efficacy_dup', 'ck_dur_efcy_key_hex',    $c$CHECK (rule_key   ~ '^[0-9a-f]{32}$')$c$),
            ('mfds_dur_split',        'ck_dur_split_key_hex',   $c$CHECK (rule_key   ~ '^[0-9a-f]{32}$')$c$),
            ('mfds_dur_ingr_combo',   'ck_dur_combo_key_hex',   $c$CHECK (combo_key  ~ '^[0-9a-f]{32}$')$c$),
            ('mfds_drug_recalls',     'ck_recalls_key_hex',     $c$CHECK (recall_key ~ '^[0-9a-f]{32}$')$c$)
        ) AS x(tbl, cname, def)
    LOOP
        tbl_oid := to_regclass(format('%I.%I', 'src', r.tbl));
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = tbl_oid AND conname = r.cname) THEN
            EXECUTE format('ALTER TABLE src.%I ADD CONSTRAINT %I %s NOT VALID', r.tbl, r.cname, r.def);
        END IF;
    END LOOP;
END
$do$;

-- -----------------------------------------------------------------------------
-- 공통 updated_at 자동 갱신 트리거 (pg_trigger 사전 검사 -> 재실행 DML 락 회피)
-- -----------------------------------------------------------------------------
DO $do$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'mfds_drug_prmsn_list', 'mfds_drugs', 'mfds_drug_main_ingrs',
        'mfds_drug_idents', 'mfds_drug_guides', 'mfds_drug_bioeq', 'mfds_drug_comp',
        'mfds_dur_age', 'mfds_dur_pregnancy', 'mfds_dur_elderly',
        'mfds_dur_dosage', 'mfds_dur_duration', 'mfds_dur_efficacy_dup',
        'mfds_dur_split', 'mfds_dur_ingr_combo', 'mfds_drug_recalls'
    ]
    LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_trigger
            WHERE tgrelid = to_regclass(format('%I.%I', 'src', t))
              AND tgname  = 'trg_' || t || '_updated_at'
              AND NOT tgisinternal
        ) THEN
            EXECUTE format(
                'CREATE TRIGGER %I BEFORE UPDATE ON src.%I
                 FOR EACH ROW WHEN (OLD.* IS DISTINCT FROM NEW.*)
                 EXECUTE FUNCTION ops.set_updated_at()',
                'trg_' || t || '_updated_at', t
            );
        END IF;
    END LOOP;
END
$do$;

COMMIT;

-- =============================================================================
-- PHASE 2 : 온라인 인덱스 생성(CONCURRENTLY) 및 테이블별 제약 검증 (autocommit)
-- =============================================================================
SET lock_timeout = 0;
SET statement_timeout = 0;

SELECT format('DROP INDEX CONCURRENTLY IF EXISTS %s', i.indexrelid::regclass)
FROM pg_index i
WHERE NOT i.indisvalid
  AND NOT i.indisprimary
  AND i.indrelid IN (
      'src.mfds_drug_prmsn_list'::regclass,  'src.mfds_drugs'::regclass,
      'src.mfds_drug_main_ingrs'::regclass,  'src.mfds_drug_idents'::regclass,
      'src.mfds_drug_guides'::regclass,      'src.mfds_drug_bioeq'::regclass,
      'src.mfds_drug_comp'::regclass,        'src.mfds_dur_age'::regclass,
      'src.mfds_dur_pregnancy'::regclass,    'src.mfds_dur_elderly'::regclass,
      'src.mfds_dur_dosage'::regclass,       'src.mfds_dur_duration'::regclass,
      'src.mfds_dur_efficacy_dup'::regclass, 'src.mfds_dur_split'::regclass,
      'src.mfds_dur_ingr_combo'::regclass,   'src.mfds_drug_recalls'::regclass
  )
  AND NOT EXISTS (SELECT 1 FROM pg_stat_progress_create_index p WHERE p.relid = i.indrelid)
\gexec

-- [1] mfds_drug_prmsn_list
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_prmsn_cancel       ON src.mfds_drug_prmsn_list (cancel_status);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_prmsn_product_type ON src.mfds_drug_prmsn_list (product_type);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_prmsn_etc_otc      ON src.mfds_drug_prmsn_list (etc_otc_name);

-- [2] mfds_drugs
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_drugs_cancel       ON src.mfds_drugs (cancel_status);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_drugs_atc          ON src.mfds_drugs (atc_code) WHERE atc_code IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_drugs_change_date  ON src.mfds_drugs (change_date DESC) WHERE change_date IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_drugs_permit_date  ON src.mfds_drugs (permit_date DESC) WHERE permit_date IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_drugs_deleted      ON src.mfds_drugs (deleted_at DESC) WHERE is_deleted;

-- [3] mfds_drug_main_ingrs
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_main_ingrs_item    ON src.mfds_drug_main_ingrs (item_seq);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_main_ingrs_code    ON src.mfds_drug_main_ingrs (material_code) WHERE material_code IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_main_ingrs_name    ON src.mfds_drug_main_ingrs (material_name);

-- [4]~[7] idents / guides / bioeq / comp
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_idents_shape_color ON src.mfds_drug_idents (drug_shape, color_front, color_back);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_idents_class_no    ON src.mfds_drug_idents (class_no);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_guides_update_date ON src.mfds_drug_guides (update_date DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_bioeq_notice_date  ON src.mfds_drug_bioeq (notice_date DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_comp_notice_date   ON src.mfds_drug_comp (notice_date DESC);

-- [8]~[14] DUR 품목 7종
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_age_item       ON src.mfds_dur_age (item_seq);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_age_ingr       ON src.mfds_dur_age (ingr_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_preg_item      ON src.mfds_dur_pregnancy (item_seq);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_preg_ingr      ON src.mfds_dur_pregnancy (ingr_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_elder_item     ON src.mfds_dur_elderly (item_seq);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_elder_ingr     ON src.mfds_dur_elderly (ingr_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_dosage_item    ON src.mfds_dur_dosage (item_seq);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_dosage_ingr    ON src.mfds_dur_dosage (ingr_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_duration_item  ON src.mfds_dur_duration (item_seq);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_duration_ingr  ON src.mfds_dur_duration (ingr_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_efcy_item      ON src.mfds_dur_efficacy_dup (item_seq);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_efcy_ingr      ON src.mfds_dur_efficacy_dup (ingr_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_efcy_group     ON src.mfds_dur_efficacy_dup (effect_group_name, series_name);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_split_item     ON src.mfds_dur_split (item_seq);

-- [15]~[16] DUR 병용금기 & 회수
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_combo_ingr     ON src.mfds_dur_ingr_combo (ingr_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_combo_mix      ON src.mfds_dur_ingr_combo (mixture_ingr_code);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_dur_combo_status   ON src.mfds_dur_ingr_combo (status_name);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_recalls_item       ON src.mfds_drug_recalls (item_seq) WHERE item_seq IS NOT NULL;
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_recalls_cmd_date   ON src.mfds_drug_recalls (command_date DESC);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_mfds_recalls_open_end   ON src.mfds_drug_recalls (open_end_date DESC);

SET lock_timeout = '5s';

CREATE OR REPLACE PROCEDURE pg_temp.validate_table_checks(p_tbl regclass)
LANGUAGE plpgsql AS $proc$
DECLARE
    r RECORD;
BEGIN
    FOR r IN
        SELECT conname
        FROM pg_constraint
        WHERE contype = 'c' AND NOT convalidated AND conrelid = p_tbl
        ORDER BY conname
    LOOP
        BEGIN
            EXECUTE format('ALTER TABLE %s VALIDATE CONSTRAINT %I', p_tbl, r.conname);
        EXCEPTION WHEN check_violation THEN
            RAISE WARNING '기존 데이터가 제약 %.% 를 위반합니다 (NOT VALID 유지).', p_tbl, r.conname;
        END;
    END LOOP;
END;
$proc$;

CALL pg_temp.validate_table_checks('src.mfds_drug_prmsn_list'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_drugs'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_drug_main_ingrs'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_drug_idents'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_drug_guides'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_drug_bioeq'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_drug_comp'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_dur_age'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_dur_pregnancy'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_dur_elderly'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_dur_dosage'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_dur_duration'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_dur_efficacy_dup'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_dur_split'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_dur_ingr_combo'::regclass);
CALL pg_temp.validate_table_checks('src.mfds_drug_recalls'::regclass);

RESET lock_timeout;
RESET statement_timeout;
