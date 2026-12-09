-- =============================================================================
-- Layer 1 (MFDS): 식품의약품안전처 원천 테이블 16종 (총 350컬럼)
-- 원칙: 1 엔드포인트 = 1 테이블 | 누락 필드 0% | 통일 lower_snake_case + COMMENT
-- =============================================================================

-- -----------------------------------------------------------------------------
-- [1] mfds_drugs : 의약품 제품 허가정보 상세 (15095677, API 44키 + loaded_at = 45)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_drugs (
    -- 식별 · 제품명
    item_seq                VARCHAR(20) PRIMARY KEY,
    item_name               TEXT        NOT NULL,
    item_eng_name           TEXT,
    -- 업체 · 제조
    entp_name               TEXT,
    entp_eng_name           TEXT,
    entp_no                 VARCHAR(30),
    bizrno                  VARCHAR(20),
    cnsgn_manuf             TEXT,
    -- 허가 · 분류 · 특수구분
    etc_otc_code            VARCHAR(20),
    permit_kind_name        VARCHAR(50),
    make_material_flag      VARCHAR(50),
    induty_type             VARCHAR(100),
    newdrug_class_name      VARCHAR(100),
    narcotic_kind_code      VARCHAR(100),
    rare_drug_yn            VARCHAR(10),
    atc_code                VARCHAR(20),
    -- 허가상태 · 일자 · 재심사 · 자료보호
    cancel_name             VARCHAR(20),
    item_permit_date        DATE,
    cancel_date             DATE,
    change_date             DATE,
    reexam_target           TEXT,
    reexam_date             TEXT,
    data_protect_start_date VARCHAR(20),
    data_protect_end_date   VARCHAR(20),
    gbn_name                TEXT,
    -- 성상 · 포장 · 보관 · 성분 · 코드 원문
    chart                   TEXT,
    total_content           TEXT,
    pack_unit               TEXT,
    storage_method          TEXT,
    valid_term              TEXT,
    material_name           TEXT,
    main_item_ingr          TEXT,
    main_ingr_eng           TEXT,
    ingr_name               TEXT,
    edi_code_raw            TEXT,
    bar_code_raw            TEXT,
    -- 식약처 허가사항 원문 PDF / 첨부문서 URL
    ee_doc_id               TEXT,
    ud_doc_id               TEXT,
    nb_doc_id               TEXT,
    insert_file             TEXT,
    -- XML 정제 본문 4종
    ee_doc_data             TEXT,
    ud_doc_data             TEXT,
    nb_doc_data             TEXT,
    pn_doc_data             TEXT,
    -- 적재 메타
    loaded_at               TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mfds_drugs_item_name   ON mfds_drugs (item_name);
CREATE INDEX idx_mfds_drugs_cancel_name ON mfds_drugs (cancel_name);
CREATE INDEX idx_mfds_drugs_change_date ON mfds_drugs (change_date);
CREATE INDEX idx_mfds_drugs_atc_code    ON mfds_drugs (atc_code);

COMMENT ON TABLE  mfds_drugs IS '식약처 의약품 제품 허가정보 상세 (15095677, DrugPrdtPrmsnInfoService08)';
COMMENT ON COLUMN mfds_drugs.item_seq                IS '원천: ITEM_SEQ (품목기준코드)';
COMMENT ON COLUMN mfds_drugs.item_name               IS '원천: ITEM_NAME (제품명)';
COMMENT ON COLUMN mfds_drugs.item_eng_name           IS '원천: ITEM_ENG_NAME (영문 제품명)';
COMMENT ON COLUMN mfds_drugs.entp_name               IS '원천: ENTP_NAME (업체명)';
COMMENT ON COLUMN mfds_drugs.entp_eng_name           IS '원천: ENTP_ENG_NAME (영문 업체명)';
COMMENT ON COLUMN mfds_drugs.entp_no                 IS '원천: ENTP_NO (업체허가번호)';
COMMENT ON COLUMN mfds_drugs.bizrno                  IS '원천: BIZRNO (사업자등록번호)';
COMMENT ON COLUMN mfds_drugs.cnsgn_manuf             IS '원천: CNSGN_MANUF (위탁제조업체)';
COMMENT ON COLUMN mfds_drugs.etc_otc_code            IS '원천: ETC_OTC_CODE (전문/일반 구분)';
COMMENT ON COLUMN mfds_drugs.permit_kind_name        IS '원천: PERMIT_KIND_NAME (허가/신고 구분)';
COMMENT ON COLUMN mfds_drugs.make_material_flag      IS '원천: MAKE_MATERIAL_FLAG (완제/원료 구분)';
COMMENT ON COLUMN mfds_drugs.induty_type             IS '원천: INDUTY_TYPE (업종 구분: 제조업/수입업 등)';
COMMENT ON COLUMN mfds_drugs.newdrug_class_name      IS '원천: NEWDRUG_CLASS_NAME (신약 구분)';
COMMENT ON COLUMN mfds_drugs.narcotic_kind_code      IS '원천: NARCOTIC_KIND_CODE (마약류 구분: 마약/향정)';
COMMENT ON COLUMN mfds_drugs.rare_drug_yn            IS '원천: RARE_DRUG_YN (희귀의약품 여부)';
COMMENT ON COLUMN mfds_drugs.atc_code                IS '원천: ATC_CODE (WHO ATC 코드)';
COMMENT ON COLUMN mfds_drugs.cancel_name             IS '원천: CANCEL_NAME (허가상태: 정상/취하/취소)';
COMMENT ON COLUMN mfds_drugs.item_permit_date        IS '원천: ITEM_PERMIT_DATE (허가일자)';
COMMENT ON COLUMN mfds_drugs.cancel_date             IS '원천: CANCEL_DATE (취소일자)';
COMMENT ON COLUMN mfds_drugs.change_date             IS '원천: CHANGE_DATE (최종 변경일자)';
COMMENT ON COLUMN mfds_drugs.reexam_target           IS '원천: REEXAM_TARGET (재심사 대상)';
COMMENT ON COLUMN mfds_drugs.reexam_date             IS '원천: REEXAM_DATE (재심사 기간)';
COMMENT ON COLUMN mfds_drugs.data_protect_start_date IS '원천: DATA_PROTECT_START_DATE (자료보호 시작일자)';
COMMENT ON COLUMN mfds_drugs.data_protect_end_date   IS '원천: DATA_PROTECT_END_DATE (자료보호 종료일자)';
COMMENT ON COLUMN mfds_drugs.gbn_name                IS '원천: GBN_NAME (변경이력 요약)';
COMMENT ON COLUMN mfds_drugs.chart                   IS '원천: CHART (성상)';
COMMENT ON COLUMN mfds_drugs.total_content           IS '원천: TOTAL_CONTENT (총량)';
COMMENT ON COLUMN mfds_drugs.pack_unit               IS '원천: PACK_UNIT (포장단위)';
COMMENT ON COLUMN mfds_drugs.storage_method          IS '원천: STORAGE_METHOD (저장방법)';
COMMENT ON COLUMN mfds_drugs.valid_term              IS '원천: VALID_TERM (유효기간)';
COMMENT ON COLUMN mfds_drugs.material_name           IS '원천: MATERIAL_NAME (원료약품 및 분량 원문)';
COMMENT ON COLUMN mfds_drugs.main_item_ingr          IS '원천: MAIN_ITEM_INGR (주성분명)';
COMMENT ON COLUMN mfds_drugs.main_ingr_eng           IS '원천: MAIN_INGR_ENG (영문 주성분명)';
COMMENT ON COLUMN mfds_drugs.ingr_name               IS '원천: INGR_NAME (첨가제명)';
COMMENT ON COLUMN mfds_drugs.edi_code_raw            IS '원천: EDI_CODE (보험코드 원문)';
COMMENT ON COLUMN mfds_drugs.bar_code_raw            IS '원천: BAR_CODE (표준코드 원문)';
COMMENT ON COLUMN mfds_drugs.ee_doc_id               IS '원천: EE_DOC_ID (효능효과 원문 PDF URL)';
COMMENT ON COLUMN mfds_drugs.ud_doc_id               IS '원천: UD_DOC_ID (용법용량 원문 PDF URL)';
COMMENT ON COLUMN mfds_drugs.nb_doc_id               IS '원천: NB_DOC_ID (주의사항 원문 PDF URL)';
COMMENT ON COLUMN mfds_drugs.insert_file             IS '원천: INSERT_FILE (첨부문서 파일 URL)';
COMMENT ON COLUMN mfds_drugs.ee_doc_data             IS '원천: EE_DOC_DATA (효능효과 XML 정제)';
COMMENT ON COLUMN mfds_drugs.ud_doc_data             IS '원천: UD_DOC_DATA (용법용량 XML 정제)';
COMMENT ON COLUMN mfds_drugs.nb_doc_data             IS '원천: NB_DOC_DATA (주의사항 XML 정제)';
COMMENT ON COLUMN mfds_drugs.pn_doc_data             IS '원천: PN_DOC_DATA (전문가용 정보 XML 정제)';

-- -----------------------------------------------------------------------------
-- [2] mfds_drug_idents : 의약품 낱알식별 정보 (15057639, API 33키 + loaded_at = 34)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_drug_idents (
    item_seq             VARCHAR(20) PRIMARY KEY,
    item_name            TEXT        NOT NULL,
    item_eng_name        TEXT,
    entp_seq             TEXT,
    entp_name            TEXT,
    bizrno               TEXT,
    chart                TEXT,
    item_image           TEXT,
    print_front          TEXT,
    print_back           TEXT,
    drug_shape           TEXT,
    color_class1         TEXT,
    color_class2         TEXT,
    line_front           TEXT,
    line_back            TEXT,
    leng_long            TEXT,
    leng_short           TEXT,
    thick                TEXT,
    form_code_name       TEXT,
    class_no             TEXT,
    class_name           TEXT,
    etc_otc_name         TEXT,
    mark_code_front_anal TEXT,
    mark_code_back_anal  TEXT,
    mark_code_front_img  TEXT,
    mark_code_back_img   TEXT,
    mark_code_front      TEXT,
    mark_code_back       TEXT,
    edi_code_raw         TEXT,
    std_cd_raw           TEXT,
    item_permit_date     DATE,
    img_regist_date      DATE,
    change_date          DATE,
    loaded_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mfds_drug_idents_print_front ON mfds_drug_idents (print_front);
CREATE INDEX idx_mfds_drug_idents_drug_shape  ON mfds_drug_idents (drug_shape);
CREATE INDEX idx_mfds_drug_idents_color1      ON mfds_drug_idents (color_class1);

COMMENT ON TABLE  mfds_drug_idents IS '식약처 의약품 낱알식별 정보 (15057639, MdcinGrnIdntfcInfoService03)';
COMMENT ON COLUMN mfds_drug_idents.edi_code_raw    IS '원천: EDI_CODE (보험코드 원문)';
COMMENT ON COLUMN mfds_drug_idents.std_cd_raw      IS '원천: STD_CD (표준코드 원문)';
COMMENT ON COLUMN mfds_drug_idents.img_regist_date IS '원천: IMG_REGIST_TS (이미지 등록일자)';

-- -----------------------------------------------------------------------------
-- [3] mfds_drug_guides : 의약품개요정보 e약은요 (15075057, API 14키 + loaded_at = 15)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_drug_guides (
    item_seq              VARCHAR(20) PRIMARY KEY,
    item_name             TEXT        NOT NULL,
    entp_name             TEXT,
    bizrno                TEXT,
    efcy_qesitm           TEXT,
    use_method_qesitm     TEXT,
    atpn_warn_qesitm      TEXT,
    atpn_qesitm           TEXT,
    intrc_qesitm          TEXT,
    se_qesitm             TEXT,
    deposit_method_qesitm TEXT,
    item_image            TEXT,
    open_date             DATE,
    update_date           DATE,
    loaded_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  mfds_drug_guides IS '식약처 의약품개요정보 e약은요 (15075057, DrbEasyDrugInfoService)';
COMMENT ON COLUMN mfds_drug_guides.item_seq              IS '원천: itemSeq (품목기준코드)';
COMMENT ON COLUMN mfds_drug_guides.efcy_qesitm           IS '원천: efcyQesitm (효능·효과, HTML 정제)';
COMMENT ON COLUMN mfds_drug_guides.use_method_qesitm     IS '원천: useMethodQesitm (사용법, HTML 정제)';
COMMENT ON COLUMN mfds_drug_guides.atpn_warn_qesitm      IS '원천: atpnWarnQesitm (사용 전 주의사항, HTML 정제)';
COMMENT ON COLUMN mfds_drug_guides.atpn_qesitm           IS '원천: atpnQesitm (사용상 주의사항, HTML 정제)';
COMMENT ON COLUMN mfds_drug_guides.intrc_qesitm          IS '원천: intrcQesitm (상호작용, HTML 정제)';
COMMENT ON COLUMN mfds_drug_guides.se_qesitm             IS '원천: seQesitm (이상반응, HTML 정제)';
COMMENT ON COLUMN mfds_drug_guides.deposit_method_qesitm IS '원천: depositMethodQesitm (보관법, HTML 정제)';
COMMENT ON COLUMN mfds_drug_guides.open_date             IS '원천: openDe (공개일자)';
COMMENT ON COLUMN mfds_drug_guides.update_date           IS '원천: updateDe (수정일자)';

-- -----------------------------------------------------------------------------
-- [4] mfds_drug_bioeq : 생물학적동등성인정품목 (15058447, API 8키 + loaded_at = 9)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_drug_bioeq (
    item_seq                VARCHAR(20) PRIMARY KEY,
    item_name               TEXT        NOT NULL,
    entp_name               TEXT,
    bizrno                  VARCHAR(30),
    ingr_kor_name           TEXT,
    ingr_qty                TEXT,
    shape_code_name         TEXT,
    bioeq_prodt_notice_date DATE,
    loaded_at               TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  mfds_drug_bioeq IS '식약처 생물학적동등성인정품목 (15058447, MdcBioEqInfoService01)';
COMMENT ON COLUMN mfds_drug_bioeq.item_seq                IS '원천: ITEM_SEQ (품목기준코드)';
COMMENT ON COLUMN mfds_drug_bioeq.ingr_kor_name           IS '원천: INGR_KOR_NAME (주성분 한글명)';
COMMENT ON COLUMN mfds_drug_bioeq.ingr_qty                IS '원천: INGR_QTY (성분 함량)';
COMMENT ON COLUMN mfds_drug_bioeq.shape_code_name         IS '원천: SHAPE_CODE_NAME (제형명)';
COMMENT ON COLUMN mfds_drug_bioeq.bioeq_prodt_notice_date IS '원천: BIOEQ_PRODT_NOTICE_DATE (생동성인정 공고일자)';

-- -----------------------------------------------------------------------------
-- [5] mfds_drug_comp : 대조약조회 (15058806, API 8키 + loaded_at = 9)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_drug_comp (
    item_seq          VARCHAR(20) PRIMARY KEY,
    item_name         TEXT        NOT NULL,
    entp_name         TEXT,
    bizrno            VARCHAR(30),
    ingr_name         TEXT,
    comp_drug_gb_kor  TEXT,
    shape_code_name   TEXT,
    bioeq_notice_date DATE,
    loaded_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  mfds_drug_comp IS '식약처 대조약조회 (15058806, MdcCompDrugInfoService04)';
COMMENT ON COLUMN mfds_drug_comp.item_seq          IS '원천: ITEM_SEQ (품목기준코드)';
COMMENT ON COLUMN mfds_drug_comp.ingr_name         IS '원천: INGR_NAME (성분명)';
COMMENT ON COLUMN mfds_drug_comp.comp_drug_gb_kor  IS '원천: COMP_DRUG_GB_KOR (대조약 구분명)';
COMMENT ON COLUMN mfds_drug_comp.shape_code_name   IS '원천: SHAPE_CODE_NAME (제형명)';
COMMENT ON COLUMN mfds_drug_comp.bioeq_notice_date IS '원천: BIOEQ_NOTICE_DATE (대조약 공고일자)';

-- -----------------------------------------------------------------------------
-- [6~10] DUR 품목 기본 5종 (각 API 21키 동일 + rule_key + loaded_at = 23컬럼)
--   - mfds_dur_age        : 특정연령대금기 (getSpcifyAgrdeTabooInfoList03)
--   - mfds_dur_pregnancy  : 임부금기       (getPwnmTabooInfoList03)
--   - mfds_dur_elderly    : 노인주의       (getOdsnAtentInfoList03)
--   - mfds_dur_dosage     : 용량주의       (getCpctyAtentInfoList03)
--   - mfds_dur_duration   : 투여기간주의   (getMdctnPdAtentInfoList03)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_dur_age (
    rule_key           VARCHAR(32) PRIMARY KEY,
    type_name          TEXT,
    item_seq           VARCHAR(20) NOT NULL,
    item_name          TEXT,
    entp_name          TEXT,
    etc_otc_name       TEXT,
    class_code         TEXT,
    class_name         TEXT,
    chart              TEXT,
    form_name          TEXT,
    mix_type           TEXT,
    ingr_code          TEXT,
    ingr_name          TEXT,
    ingr_eng_name      TEXT,
    ingr_eng_name_full TEXT,
    mix_ingr           TEXT,
    main_ingr          TEXT,
    prohbt_content     TEXT,
    remark             TEXT,
    item_permit_date   DATE,
    notification_date  DATE,
    change_date        DATE,
    loaded_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mfds_dur_age_item_seq  ON mfds_dur_age (item_seq);
CREATE INDEX idx_mfds_dur_age_ingr_code ON mfds_dur_age (ingr_code);

COMMENT ON TABLE  mfds_dur_age IS '식약처 DUR 특정연령대금기 (DURPrdlstInfoService03/getSpcifyAgrdeTabooInfoList03)';
COMMENT ON COLUMN mfds_dur_age.rule_key           IS 'ETL 결정적 SHA-256[:32] 키';
COMMENT ON COLUMN mfds_dur_age.type_name          IS '원천: TYPE_NAME (DUR 유형명)';
COMMENT ON COLUMN mfds_dur_age.item_seq           IS '원천: ITEM_SEQ (품목기준코드)';
COMMENT ON COLUMN mfds_dur_age.chart              IS '원천: CHART (성상)';
COMMENT ON COLUMN mfds_dur_age.form_name          IS '원천: FORM_NAME (제형명)';
COMMENT ON COLUMN mfds_dur_age.mix_type           IS '원천: MIX_TYPE (단일/복합 구분)';
COMMENT ON COLUMN mfds_dur_age.prohbt_content     IS '원천: PROHBT_CONTENT (금기/주의 내용)';

CREATE TABLE mfds_dur_pregnancy (LIKE mfds_dur_age INCLUDING ALL);
COMMENT ON TABLE mfds_dur_pregnancy IS '식약처 DUR 임부금기 (DURPrdlstInfoService03/getPwnmTabooInfoList03)';

CREATE TABLE mfds_dur_elderly (LIKE mfds_dur_age INCLUDING ALL);
COMMENT ON TABLE mfds_dur_elderly IS '식약처 DUR 노인주의 (DURPrdlstInfoService03/getOdsnAtentInfoList03)';

CREATE TABLE mfds_dur_dosage (LIKE mfds_dur_age INCLUDING ALL);
COMMENT ON TABLE mfds_dur_dosage IS '식약처 DUR 용량주의 (DURPrdlstInfoService03/getCpctyAtentInfoList03)';

CREATE TABLE mfds_dur_duration (LIKE mfds_dur_age INCLUDING ALL);
COMMENT ON TABLE mfds_dur_duration IS '식약처 DUR 투여기간주의 (DURPrdlstInfoService03/getMdctnPdAtentInfoList03)';

-- -----------------------------------------------------------------------------
-- [11] mfds_dur_efficacy_dup : DUR 효능군중복 (API 28키 + rule_key + loaded_at = 30)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_dur_efficacy_dup (
    rule_key           VARCHAR(32) PRIMARY KEY,
    dur_seq            TEXT,
    type_name          TEXT,
    item_seq           VARCHAR(20) NOT NULL,
    item_name          TEXT,
    entp_name          TEXT,
    bizrno             TEXT,
    etc_otc_code       TEXT,
    etc_otc_name       TEXT,
    class_code         TEXT,
    class_name         TEXT,
    chart              TEXT,
    form_code          TEXT,
    form_code_name     TEXT,
    form_name          TEXT,
    mix                TEXT,
    ingr_code          TEXT,
    ingr_name          TEXT,
    ingr_eng_name      TEXT,
    ingr_eng_name_full TEXT,
    mix_ingr           TEXT,
    main_ingr          TEXT,
    effect_name        TEXT,
    sers_name          TEXT,
    prohbt_content     TEXT,
    remark             TEXT,
    item_permit_date   DATE,
    notification_date  DATE,
    change_date        DATE,
    loaded_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mfds_dur_effdup_item_seq  ON mfds_dur_efficacy_dup (item_seq);
CREATE INDEX idx_mfds_dur_effdup_ingr_code ON mfds_dur_efficacy_dup (ingr_code);

COMMENT ON TABLE  mfds_dur_efficacy_dup IS '식약처 DUR 효능군중복 (DURPrdlstInfoService03/getEfcyDplctInfoList03)';
COMMENT ON COLUMN mfds_dur_efficacy_dup.dur_seq     IS '원천: DUR_SEQ (DUR 일련번호)';
COMMENT ON COLUMN mfds_dur_efficacy_dup.effect_name IS '원천: EFFECT_NAME (효능군명)';
COMMENT ON COLUMN mfds_dur_efficacy_dup.sers_name   IS '원천: SERS_NAME (계열명)';
COMMENT ON COLUMN mfds_dur_efficacy_dup.mix         IS '원천: MIX (단일/복합 구분)';

-- -----------------------------------------------------------------------------
-- [12] mfds_dur_split : DUR 서방정분할주의 (API 16키 + rule_key + loaded_at = 18)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_dur_split (
    rule_key         VARCHAR(32) PRIMARY KEY,
    type_name        TEXT,
    item_seq         VARCHAR(20) NOT NULL,
    item_name        TEXT,
    entp_name        TEXT,
    bizrno           TEXT,
    etc_otc_name     TEXT,
    class_code       TEXT,
    class_name       TEXT,
    chart            TEXT,
    form_code_name   TEXT,
    mix              TEXT,
    main_ingr        TEXT,
    prohbt_content   TEXT,
    remark           TEXT,
    item_permit_date DATE,
    change_date      DATE,
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mfds_dur_split_item_seq ON mfds_dur_split (item_seq);

COMMENT ON TABLE  mfds_dur_split IS '식약처 DUR 서방정분할주의 (DURPrdlstInfoService03/getSeobangjeongPartitnAtentInfoList03)';
COMMENT ON COLUMN mfds_dur_split.form_code_name IS '원천: FORM_CODE_NAME (제형코드명)';
COMMENT ON COLUMN mfds_dur_split.mix            IS '원천: MIX (단일/복합 구분)';

-- -----------------------------------------------------------------------------
-- [13] mfds_dur_ingr_combo : DUR 성분 병용금기 (15056780, API 19키 + combo_key + loaded_at = 21)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_dur_ingr_combo (
    combo_key             VARCHAR(32) PRIMARY KEY,
    type_name             TEXT,
    ingr_code             VARCHAR(20) NOT NULL,
    ingr_kor_name         TEXT,
    ingr_eng_name         TEXT,
    mix_type              TEXT,
    mix                   TEXT,
    ori                   TEXT,
    ingr_class            TEXT,
    mixture_ingr_code     VARCHAR(20) NOT NULL,
    mixture_ingr_kor_name TEXT,
    mixture_ingr_eng_name TEXT,
    mixture_mix_type      TEXT,
    mixture_mix           TEXT,
    mixture_ori           TEXT,
    mixture_class         TEXT,
    prohbt_content        TEXT,
    remark                TEXT,
    del_yn                VARCHAR(20),
    notification_date     DATE,
    loaded_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mfds_dur_combo_ingr     ON mfds_dur_ingr_combo (ingr_code);
CREATE INDEX idx_mfds_dur_combo_mix_ingr ON mfds_dur_ingr_combo (mixture_ingr_code);
CREATE INDEX idx_mfds_dur_combo_del_yn   ON mfds_dur_ingr_combo (del_yn);

COMMENT ON TABLE  mfds_dur_ingr_combo IS '식약처 DUR 성분 단위 병용금기 (15056780, DURIrdntInfoService03/getUsjntTabooInfoList02)';
COMMENT ON COLUMN mfds_dur_ingr_combo.ingr_class IS '원천: CLASS (기준 성분 약효분류)';
COMMENT ON COLUMN mfds_dur_ingr_combo.ori        IS '원천: ORI (기준 성분 원료코드 [Mxxxxxx] 포함)';
COMMENT ON COLUMN mfds_dur_ingr_combo.mixture_ori IS '원천: MIXTURE_ORI (상대 성분 원료코드 [Mxxxxxx] 포함)';

-- -----------------------------------------------------------------------------
-- [14] mfds_drug_recalls : 의약품 회수·판매중지 (Service05, API 15키 + recall_key + loaded_at = 17)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_drug_recalls (
    recall_key          VARCHAR(32) PRIMARY KEY,
    item_seq            VARCHAR(20),
    prduct              TEXT,
    entrps              TEXT,
    entrps_adres        TEXT,
    bizrno              VARCHAR(30),
    std_cd              TEXT,
    rtrvl_resn          TEXT,
    mnfctur_no          TEXT,
    mnfctur_dt          VARCHAR(50),
    usgpd               TEXT,
    packng_unit         TEXT,
    rtrvl_cmmnd_dt      VARCHAR(20),
    recall_command_date VARCHAR(20),
    open_end_date       VARCHAR(20),
    rm                  TEXT,
    loaded_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mfds_drug_recalls_item_seq ON mfds_drug_recalls (item_seq);
CREATE INDEX idx_mfds_drug_recalls_cmd_dt   ON mfds_drug_recalls (recall_command_date);
CREATE INDEX idx_mfds_drug_recalls_end_dt   ON mfds_drug_recalls (open_end_date);

COMMENT ON TABLE mfds_drug_recalls IS '식약처 의약품 회수·판매중지 명령 (MdcinRtrvlSleStpgeInfoService05)';

-- -----------------------------------------------------------------------------
-- [15] mfds_drug_prmsn_list : 의약품 제품 허가 목록 (15095677/getDrugPrdtPrmsnInq08, API 21키 + loaded_at = 22)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_drug_prmsn_list (
    item_seq         VARCHAR(20) PRIMARY KEY,
    item_name        TEXT        NOT NULL,
    item_eng_name    TEXT,
    entp_name        TEXT,
    entp_eng_name    TEXT,
    entp_seq         VARCHAR(30),
    entp_no          VARCHAR(30),
    bizrno           VARCHAR(20),
    item_permit_date DATE,
    induty           VARCHAR(50),
    prdlst_stdr_code VARCHAR(30),
    spclty_pblc      VARCHAR(30),
    prduct_type      TEXT,
    prduct_prmisn_no VARCHAR(50),
    item_ingr_name   TEXT,
    item_ingr_cnt    INTEGER,
    big_prdt_img_url TEXT,
    permit_kind_code VARCHAR(30),
    cancel_date      DATE,
    cancel_name      VARCHAR(20),
    edi_code_raw     TEXT,
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mfds_prmsn_list_prduct_type ON mfds_drug_prmsn_list (prduct_type);
CREATE INDEX idx_mfds_prmsn_list_spclty_pblc ON mfds_drug_prmsn_list (spclty_pblc);
CREATE INDEX idx_mfds_prmsn_list_cancel_name ON mfds_drug_prmsn_list (cancel_name);

COMMENT ON TABLE  mfds_drug_prmsn_list IS '식약처 의약품 제품 허가 목록 (15095677, DrugPrdtPrmsnInfoService08/getDrugPrdtPrmsnInq08)';
COMMENT ON COLUMN mfds_drug_prmsn_list.item_seq         IS '원천: ITEM_SEQ (품목기준코드)';
COMMENT ON COLUMN mfds_drug_prmsn_list.entp_seq         IS '원천: ENTP_SEQ (업체일련번호)';
COMMENT ON COLUMN mfds_drug_prmsn_list.induty           IS '원천: INDUTY (업종: 의약품 등)';
COMMENT ON COLUMN mfds_drug_prmsn_list.prdlst_stdr_code IS '원천: PRDLST_STDR_CODE (품목기준코드)';
COMMENT ON COLUMN mfds_drug_prmsn_list.spclty_pblc      IS '원천: SPCLTY_PBLC (전문/일반 구분)';
COMMENT ON COLUMN mfds_drug_prmsn_list.prduct_type      IS '원천: PRDUCT_TYPE (분류번호·약효분류명, 예: [03310]혈액대용제)';
COMMENT ON COLUMN mfds_drug_prmsn_list.prduct_prmisn_no IS '원천: PRDUCT_PRMISN_NO (품목허가번호)';
COMMENT ON COLUMN mfds_drug_prmsn_list.item_ingr_name   IS '원천: ITEM_INGR_NAME (영문 주성분 목록)';
COMMENT ON COLUMN mfds_drug_prmsn_list.item_ingr_cnt    IS '원천: ITEM_INGR_CNT (주성분 수)';
COMMENT ON COLUMN mfds_drug_prmsn_list.big_prdt_img_url IS '원천: BIG_PRDT_IMG_URL (큰 제품 이미지 URL)';
COMMENT ON COLUMN mfds_drug_prmsn_list.permit_kind_code IS '원천: PERMIT_KIND_CODE (허가/신고 구분)';
COMMENT ON COLUMN mfds_drug_prmsn_list.edi_code_raw     IS '원천: EDI_CODE (보험코드 원문)';

-- -----------------------------------------------------------------------------
-- [16] mfds_drug_main_ingrs : 의약품 제품 주성분 상세정보 (15095677/getDrugPrdtMcpnDtlInq08, API 13키 + ingr_key + loaded_at = 15)
-- -----------------------------------------------------------------------------
CREATE TABLE mfds_drug_main_ingrs (
    ingr_key         VARCHAR(32) PRIMARY KEY,
    item_seq         VARCHAR(20) NOT NULL,
    prduct           TEXT,
    entrps           TEXT,
    entrps_prmisn_no VARCHAR(30),
    bizrno           VARCHAR(20),
    tamt_seq         VARCHAR(20),
    mtral_sn         VARCHAR(20),
    mtral_code       VARCHAR(30),
    mtral_nm         TEXT,
    qnt              TEXT,
    ingd_unit_cd     VARCHAR(50),
    main_ingr_eng    TEXT,
    cpnt_ctnt_cont   TEXT,
    loaded_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_mfds_main_ingrs_item_seq   ON mfds_drug_main_ingrs (item_seq);
CREATE INDEX idx_mfds_main_ingrs_mtral_code ON mfds_drug_main_ingrs (mtral_code);
CREATE INDEX idx_mfds_main_ingrs_mtral_nm   ON mfds_drug_main_ingrs (mtral_nm);

COMMENT ON TABLE  mfds_drug_main_ingrs IS '식약처 의약품 제품 주성분 상세정보 (15095677, DrugPrdtPrmsnInfoService08/getDrugPrdtMcpnDtlInq08)';
COMMENT ON COLUMN mfds_drug_main_ingrs.ingr_key         IS 'ETL 결정적 SHA-256[:32] 키';
COMMENT ON COLUMN mfds_drug_main_ingrs.item_seq         IS '원천: ITEM_SEQ (품목기준코드)';
COMMENT ON COLUMN mfds_drug_main_ingrs.prduct           IS '원천: PRDUCT (제품명)';
COMMENT ON COLUMN mfds_drug_main_ingrs.entrps           IS '원천: ENTRPS (업체명)';
COMMENT ON COLUMN mfds_drug_main_ingrs.entrps_prmisn_no IS '원천: ENTRPS_PRMISN_NO (업체허가번호)';
COMMENT ON COLUMN mfds_drug_main_ingrs.bizrno           IS '원천: BIZRNO (사업자등록번호)';
COMMENT ON COLUMN mfds_drug_main_ingrs.tamt_seq         IS '원천: TAMT_SEQ (총량일련번호)';
COMMENT ON COLUMN mfds_drug_main_ingrs.mtral_sn         IS '원천: MTRAL_SN (원료일련번호)';
COMMENT ON COLUMN mfds_drug_main_ingrs.mtral_code       IS '원천: MTRAL_CODE (식약처 원료코드 Mxxxxxx)';
COMMENT ON COLUMN mfds_drug_main_ingrs.mtral_nm         IS '원천: MTRAL_NM (주성분 한글명)';
COMMENT ON COLUMN mfds_drug_main_ingrs.qnt              IS '원천: QNT (분량/함량)';
COMMENT ON COLUMN mfds_drug_main_ingrs.ingd_unit_cd     IS '원천: INGD_UNIT_CD (단위)';
COMMENT ON COLUMN mfds_drug_main_ingrs.main_ingr_eng    IS '원천: MAIN_INGR_ENG (품목 영문 주성분 목록)';
COMMENT ON COLUMN mfds_drug_main_ingrs.cpnt_ctnt_cont   IS '원천: CPNT_CTNT_CONT (유효성분 함량 비고)';
