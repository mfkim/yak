-- =============================================================================
-- Layer 1 (External): 해외 Open API 원천 테이블 2종 (총 51컬럼)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- [20] ext_ingr_global_map : 미국 NIH NLM RxNorm 영문 성분 정규화 브릿지 (12컬럼)
-- -----------------------------------------------------------------------------
CREATE TABLE ext_ingr_global_map (
    raw_ingr_norm   VARCHAR(255) PRIMARY KEY,
    raw_ingr_sample TEXT         NOT NULL,
    drug_count      INTEGER      NOT NULL DEFAULT 0,
    base_name_clean TEXT,
    rxcui           VARCHAR(20),
    rx_ingr_name    TEXT,
    unii            VARCHAR(20),
    monograph_key   VARCHAR(255),
    match_method    VARCHAR(30),
    status          VARCHAR(20)  NOT NULL DEFAULT 'PENDING',
    error_message   TEXT,
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_ext_ingr_map_drug_count ON ext_ingr_global_map (drug_count DESC);
CREATE INDEX idx_ext_ingr_map_status     ON ext_ingr_global_map (status);
CREATE INDEX idx_ext_ingr_map_unii       ON ext_ingr_global_map (unii)          WHERE unii IS NOT NULL;
CREATE INDEX idx_ext_ingr_map_mono_key   ON ext_ingr_global_map (monograph_key) WHERE monograph_key IS NOT NULL;

COMMENT ON TABLE ext_ingr_global_map IS '미국 NIH NLM RxNorm 영문 주성분 정규화·USAN·UNII 매핑 브릿지';

-- -----------------------------------------------------------------------------
-- [21] ext_ingr_monographs : 미국 FDA OpenFDA Drug Label SPL 모노그래프 (39컬럼)
-- -----------------------------------------------------------------------------
CREATE TABLE ext_ingr_monographs (
    monograph_key               VARCHAR(255) PRIMARY KEY,
    unii                        VARCHAR(20),
    rxcui                       VARCHAR(20),
    canonical_name              TEXT         NOT NULL,
    synonyms                    JSONB,
    pharm_class_epc             JSONB,
    pharm_class_moa             JSONB,
    pharm_class_cs              JSONB,
    fda_set_id                  VARCHAR(64),
    fda_spl_id                  VARCHAR(64),
    fda_effective_time          VARCHAR(20),
    fda_product_type            VARCHAR(60),
    fda_brand_name              TEXT,
    fda_generic_name            TEXT,
    fda_route                   JSONB,
    is_single_ingredient_label  BOOLEAN      NOT NULL DEFAULT FALSE,
    section_score               SMALLINT     NOT NULL DEFAULT 0,
    boxed_warning               TEXT,
    description                 TEXT,
    indications_and_usage       TEXT,
    dosage_and_administration   TEXT,
    contraindications           TEXT,
    warnings_and_cautions       TEXT,
    adverse_reactions           TEXT,
    drug_interactions           TEXT,
    use_in_specific_populations TEXT,
    pregnancy                   TEXT,
    pediatric_use               TEXT,
    geriatric_use               TEXT,
    overdosage                  TEXT,
    clinical_pharmacology       TEXT,
    mechanism_of_action         TEXT,
    pharmacodynamics            TEXT,
    pharmacokinetics            TEXT,
    nonclinical_toxicology      TEXT,
    clinical_studies            TEXT,
    recent_major_changes        TEXT,
    summary_kor                 JSONB,
    loaded_at                   TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_ext_monographs_unii           ON ext_ingr_monographs (unii)  WHERE unii IS NOT NULL;
CREATE INDEX idx_ext_monographs_rxcui          ON ext_ingr_monographs (rxcui) WHERE rxcui IS NOT NULL;
CREATE INDEX idx_ext_monographs_canonical_trgm ON ext_ingr_monographs USING GIN (canonical_name gin_trgm_ops);

COMMENT ON TABLE ext_ingr_monographs IS '미국 FDA OpenFDA Drug Label API (SPL) 단일 주성분 임상약리 모노그래프';
