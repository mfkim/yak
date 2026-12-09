-- =====================================================================
-- yak v2.1 Step 4: 해외 성분 모노그래프 (NIH RxNorm + OpenFDA Drug Label)
-- =====================================================================

-- 1. 국내 영문 성분 토큰 ↔ NIH RxNorm / FDA UNII 정규화 브릿지 (재개·체크포인트 지원)
CREATE TABLE IF NOT EXISTS ext_ingr_global_map
(
    raw_ingr_norm   VARCHAR(255) PRIMARY KEY,               -- 소문자·공백 정규화 원문 토큰
    raw_ingr_sample TEXT        NOT NULL,                   -- DB 원문 표기 샘플
    drug_count      INTEGER     NOT NULL DEFAULT 0,         -- 정상 품목 사용 빈도 (수집 우선순위)
    base_name_clean TEXT,                                   -- 염/수화물 제거 전처리명
    rxcui           VARCHAR(20),                            -- NIH RxNorm Ingredient RxCUI
    rx_ingr_name    TEXT,                                   -- RxNorm 공식 USAN 성분명 (예: acetaminophen)
    unii            VARCHAR(20),                            -- FDA UNII 코드 (예: 304NUG5GF4)
    monograph_key   VARCHAR(255),                           -- ext_ingr_monographs FK(논리)
    match_method    VARCHAR(30),                            -- RXNORM_IN | RXNORM_EXACT | SALT_STRIPPED | DIRECT
    status          VARCHAR(20) NOT NULL DEFAULT 'PENDING', -- PENDING | MATCHED | NO_FDA_LABEL | NOT_FOUND | ERROR
    error_message   TEXT,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ext_ingr_map_status ON ext_ingr_global_map (status, drug_count DESC);
CREATE INDEX IF NOT EXISTS idx_ext_ingr_map_key ON ext_ingr_global_map (monograph_key) WHERE monograph_key IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_ext_ingr_map_unii ON ext_ingr_global_map (unii) WHERE unii IS NOT NULL;


-- 2. 성분별 임상약리 모노그래프 캐시 (OpenFDA Drug Label + RxNorm 동의어)
CREATE TABLE IF NOT EXISTS ext_ingr_monographs
(
    monograph_key               VARCHAR(255) PRIMARY KEY,       -- UNII 우선, 없으면 소문자 canonical_name
    unii                        VARCHAR(20),
    rxcui                       VARCHAR(20),
    canonical_name              TEXT        NOT NULL,           -- 공식 영문 성분명 (USAN)
    synonyms                    JSONB,                          -- 동의어 배열 (RxNorm + OpenFDA)
    pharm_class_epc             JSONB,                          -- Established Pharmacologic Class
    pharm_class_moa             JSONB,                          -- Mechanism of Action 태그
    pharm_class_cs              JSONB,                          -- Chemical Structure 계열
    fda_set_id                  VARCHAR(64),
    fda_spl_id                  VARCHAR(64),
    fda_effective_time          VARCHAR(20),                    -- 라벨 개정일 (YYYYMMDD)
    fda_product_type            VARCHAR(60),                    -- HUMAN PRESCRIPTION DRUG 등
    fda_brand_name              TEXT,
    fda_generic_name            TEXT,
    fda_route                   JSONB,
    is_single_ingredient_label  BOOLEAN     NOT NULL DEFAULT FALSE,
    section_score               SMALLINT    NOT NULL DEFAULT 0, -- 대표 라벨 충실도 점수
    -- 핵심 임상 섹션 (OpenFDA SPL 원문 정제본)
    boxed_warning               TEXT,
    description                 TEXT,                           -- 11. 화학명·분자량·용해도
    indications_and_usage       TEXT,                           -- 1. 임상적 적응증
    dosage_and_administration   TEXT,                           -- 2. 상용량·용법
    contraindications           TEXT,                           -- 4. 금기
    warnings_and_cautions       TEXT,                           -- 5. 경고 및 주의사항
    adverse_reactions           TEXT,                           -- 6. 이상반응
    drug_interactions           TEXT,                           -- 7. 약물상호작용
    use_in_specific_populations TEXT,                           -- 8. 특수환자군 전체 (수유·가임·간/신장애 포함)
    pregnancy                   TEXT,                           -- 8.1 임부 (PLLR 서술형 요약)
    pediatric_use               TEXT,                           -- 8.4 소아
    geriatric_use               TEXT,                           -- 8.5 고령자
    overdosage                  TEXT,                           -- 10. 과량투여 및 투석여부
    clinical_pharmacology       TEXT,                           -- 12. 임상약리 전체
    mechanism_of_action         TEXT,                           -- 12.1 작용기전
    pharmacodynamics            TEXT,                           -- 12.2 약력학
    pharmacokinetics            TEXT,                           -- 12.3 약동학 (ADME)
    nonclinical_toxicology      TEXT,                           -- 13. 비임상 독성
    clinical_studies            TEXT,                           -- 14. 임상시험 (발현·지속시간 등)
    recent_major_changes        TEXT,
    summary_kor                 JSONB,                          -- 추후 국문 구조화 요약 저장용 예약 컬럼
    loaded_at                   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ext_mono_unii ON ext_ingr_monographs (unii) WHERE unii IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_ext_mono_rxcui ON ext_ingr_monographs (rxcui) WHERE rxcui IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_ext_mono_name ON ext_ingr_monographs USING GIN (canonical_name gin_trgm_ops);


-- 3. 국내 품목(item_seq) ↔ 성분 모노그래프 연결 브릿지 (복합제 다중 성분 지원)
CREATE TABLE IF NOT EXISTS drug_monograph_links
(
    item_seq      VARCHAR(20)  NOT NULL,
    monograph_key VARCHAR(255) NOT NULL,
    raw_ingr_norm VARCHAR(255) NOT NULL,
    display_order SMALLINT     NOT NULL DEFAULT 1,
    loaded_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    PRIMARY KEY (item_seq, monograph_key)
);

CREATE INDEX IF NOT EXISTS idx_drug_mono_links_item ON drug_monograph_links (item_seq, display_order);
CREATE INDEX IF NOT EXISTS idx_drug_mono_links_key ON drug_monograph_links (monograph_key);


-- 4. 서빙 뷰: 품목별 성분정보 탭 (v_drug_monographs)
CREATE OR REPLACE VIEW v_drug_monographs AS
SELECT l.item_seq,
       l.display_order,
       l.raw_ingr_norm,
       m.monograph_key,
       m.unii,
       m.rxcui,
       m.canonical_name,
       m.synonyms,
       m.pharm_class_epc,
       m.pharm_class_moa,
       m.pharm_class_cs,
       m.fda_set_id,
       m.fda_effective_time,
       m.fda_product_type,
       m.fda_route,
       m.is_single_ingredient_label,
       m.section_score,
       m.boxed_warning,
       m.description,
       m.indications_and_usage,
       m.dosage_and_administration,
       m.contraindications,
       m.warnings_and_cautions,
       m.adverse_reactions,
       m.drug_interactions,
       m.use_in_specific_populations,
       m.pregnancy,
       m.pediatric_use,
       m.geriatric_use,
       m.overdosage,
       m.clinical_pharmacology,
       m.mechanism_of_action,
       m.pharmacodynamics,
       m.pharmacokinetics,
       m.nonclinical_toxicology,
       m.clinical_studies,
       m.recent_major_changes,
       m.summary_kor
FROM drug_monograph_links l
         JOIN ext_ingr_monographs m ON m.monograph_key = l.monograph_key;
