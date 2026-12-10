# yak v3 PostgreSQL 18 스키마 · 서빙 뷰 명세서

- 생성 시각: 2026-12-11 06:43:28 KST
- 대상 스키마: `ops` (감사·워터마크) / `src` (원천 23종) / `core` (파생 6종) / `gold` (보조 뷰 4 + 마트 4 + 서빙 뷰 18)

---

## 1. 오브젝트 현황 요약

| 스키마 | 오브젝트 | 유형 | 적재 건수 |
| :--- | :--- | :--- | ---: |
| `ops` | `etl_run_logs` | Table | 39 |
| `ops` | `etl_watermarks` | Table | 25 |
| `src` | `ext_ingr_global_map` | Table | 3,872 |
| `src` | `ext_ingr_monographs` | Table | 1,249 |
| `src` | `hira_atc_master` | Table | 21,967 |
| `src` | `hira_dgamt` | Table | 94,433 |
| `src` | `hira_disease_master` | Table | 44,846 |
| `src` | `hira_ingr_master` | Table | 60,901 |
| `src` | `kpis_standard_codes` | Table | 513,841 |
| `src` | `mfds_drug_bioeq` | Table | 12,053 |
| `src` | `mfds_drug_comp` | Table | 3,345 |
| `src` | `mfds_drug_guides` | Table | 4,740 |
| `src` | `mfds_drug_idents` | Table | 25,521 |
| `src` | `mfds_drug_main_ingrs` | Table | 125,189 |
| `src` | `mfds_drug_prmsn_list` | Table | 42,677 |
| `src` | `mfds_drug_recalls` | Table | 961 |
| `src` | `mfds_drugs` | Table | 42,677 |
| `src` | `mfds_dur_age` | Table | 2,767 |
| `src` | `mfds_dur_dosage` | Table | 6,396 |
| `src` | `mfds_dur_duration` | Table | 461 |
| `src` | `mfds_dur_efficacy_dup` | Table | 7,092 |
| `src` | `mfds_dur_elderly` | Table | 2,299 |
| `src` | `mfds_dur_ingr_combo` | Table | 1,838 |
| `src` | `mfds_dur_pregnancy` | Table | 15,789 |
| `src` | `mfds_dur_split` | Table | 2,193 |
| `core` | `drug_disease_links` | Table | 195,726 |
| `core` | `drug_ingredients` | Table | 391,546 |
| `core` | `drug_materials` | Table | 94,050 |
| `core` | `drug_monograph_links` | Table | 46,969 |
| `core` | `drug_sections` | Table | 458,875 |
| `core` | `ingr_monograph_summaries` | Table | 0 |
| `gold` | `mv_drug_dur_combo` | Materialized View | 280,832 |
| `gold` | `mv_drug_flags` | Materialized View | 42,677 |
| `gold` | `mv_drug_master` | Materialized View | 42,677 |
| `gold` | `mv_dur_ingr_drugs` | Materialized View | 15,676 |
| `gold` | `v_drug_alternatives` | View | - |
| `gold` | `v_drug_code_packages` | View | - |
| `gold` | `v_drug_detail` | View | - |
| `gold` | `v_drug_diseases` | View | - |
| `gold` | `v_drug_dur_combo` | View | - |
| `gold` | `v_drug_dur_combo_drugs` | View | - |
| `gold` | `v_drug_dur_details` | View | - |
| `gold` | `v_drug_easy_guide` | View | - |
| `gold` | `v_drug_ident` | View | - |
| `gold` | `v_drug_ingredients` | View | - |
| `gold` | `v_drug_main_ingrs` | View | - |
| `gold` | `v_drug_master` | View | - |
| `gold` | `v_drug_materials` | View | - |
| `gold` | `v_drug_monographs` | View | - |
| `gold` | `v_drug_organ_dosing` | View | - |
| `gold` | `v_drug_price_history` | View | - |
| `gold` | `v_drug_recalls` | View | - |
| `gold` | `v_drug_sections` | View | - |
| `gold` | `v_dur_combo_bidirectional` | View | - |
| `gold` | `v_dur_rules_all` | View | - |
| `gold` | `v_hira_dgamt_latest` | View | - |
| `gold` | `v_kpis_latest_codes` | View | - |

---

## 2. 스키마별 상세 명세

### `ops` 스키마 (2개)

#### `ops.etl_run_logs` (Table, 건수: 39)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `run_id` | `bigint` | N |  |
| `schema_name` | `character varying(32)` | N | `'src'::character varying` |
| `source_name` | `character varying(64)` | N |  |
| `run_mode` | `character varying(20)` | N | `'full'::character varying` |
| `started_at` | `timestamp with time zone` | N | `now()` |
| `finished_at` | `timestamp with time zone` | Y |  |
| `duration_sec` | `numeric(10,2)` | Y |  |
| `watermark_from` | `character varying(32)` | Y |  |
| `watermark_to` | `character varying(32)` | Y |  |
| `api_total_count` | `integer` | Y |  |
| `rows_fetched` | `integer` | N | `0` |
| `rows_inserted` | `integer` | N | `0` |
| `rows_updated` | `integer` | N | `0` |
| `rows_unchanged` | `integer` | N | `0` |
| `rows_deleted` | `integer` | N | `0` |
| `bronze_path` | `text` | Y |  |
| `status` | `character varying(20)` | N | `'RUNNING'::character varying` |
| `error_message` | `text` | Y |  |

**인덱스:**
- `etl_run_logs_pkey` (PK): `CREATE UNIQUE INDEX etl_run_logs_pkey ON ops.etl_run_logs USING btree (run_id)`
- `idx_etl_run_logs_last_success` (INDEX): `CREATE INDEX idx_etl_run_logs_last_success ON ops.etl_run_logs USING btree (source_name, finished_at DESC) WHERE ((status)::text = 'SUCCESS'::text)`
- `idx_etl_run_logs_source_started` (INDEX): `CREATE INDEX idx_etl_run_logs_source_started ON ops.etl_run_logs USING btree (source_name, started_at DESC)`
- `idx_etl_run_logs_started` (INDEX): `CREATE INDEX idx_etl_run_logs_started ON ops.etl_run_logs USING btree (started_at DESC)`

#### `ops.etl_watermarks` (Table, 건수: 25)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `source_name` | `character varying(64)` | N |  |
| `schema_name` | `character varying(32)` | N | `'src'::character varying` |
| `last_watermark` | `character varying(32)` | Y |  |
| `last_run_id` | `bigint` | Y |  |
| `last_api_total` | `integer` | Y |  |
| `last_success_at` | `timestamp with time zone` | Y |  |
| `updated_at` | `timestamp with time zone` | N | `now()` |

**인덱스:**
- `etl_watermarks_pkey` (PK): `CREATE UNIQUE INDEX etl_watermarks_pkey ON ops.etl_watermarks USING btree (source_name)`
- `idx_etl_watermarks_last_run_id` (INDEX): `CREATE INDEX idx_etl_watermarks_last_run_id ON ops.etl_watermarks USING btree (last_run_id) WHERE (last_run_id IS NOT NULL)`

### `src` 스키마 (23개)

#### `src.ext_ingr_global_map` (Table, 건수: 3,872)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `raw_ingr_norm` | `character varying(255)` | N |  |
| `raw_ingr_sample` | `text` | N |  |
| `drug_count` | `integer` | N | `0` |
| `base_name_clean` | `text` | Y |  |
| `rxcui` | `character varying(20)` | Y |  |
| `rx_ingr_name` | `text` | Y |  |
| `unii` | `character varying(20)` | Y |  |
| `monograph_key` | `character varying(255)` | Y |  |
| `match_method` | `character varying(30)` | Y |  |
| `status` | `character varying(20)` | N | `'PENDING'::character varying` |
| `error_message` | `text` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `ext_ingr_global_map_pkey` (PK): `CREATE UNIQUE INDEX ext_ingr_global_map_pkey ON src.ext_ingr_global_map USING btree (raw_ingr_norm)`
- `idx_ext_map_mono_key` (INDEX): `CREATE INDEX idx_ext_map_mono_key ON src.ext_ingr_global_map USING btree (monograph_key) WHERE (monograph_key IS NOT NULL)`
- `idx_ext_map_status` (INDEX): `CREATE INDEX idx_ext_map_status ON src.ext_ingr_global_map USING btree (status, drug_count DESC)`
- `idx_ext_map_unii` (INDEX): `CREATE INDEX idx_ext_map_unii ON src.ext_ingr_global_map USING btree (unii) WHERE (unii IS NOT NULL)`

#### `src.ext_ingr_monographs` (Table, 건수: 1,249)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `monograph_key` | `character varying(255)` | N |  |
| `unii` | `character varying(20)` | Y |  |
| `rxcui` | `character varying(20)` | Y |  |
| `canonical_name` | `text` | N |  |
| `synonyms` | `jsonb` | Y |  |
| `pharm_class_epc` | `jsonb` | Y |  |
| `pharm_class_moa` | `jsonb` | Y |  |
| `pharm_class_cs` | `jsonb` | Y |  |
| `fda_set_id` | `character varying(64)` | Y |  |
| `fda_spl_id` | `character varying(64)` | Y |  |
| `fda_effective_date` | `date` | Y |  |
| `fda_product_type` | `character varying(60)` | Y |  |
| `fda_brand_name` | `text` | Y |  |
| `fda_generic_name` | `text` | Y |  |
| `fda_route` | `jsonb` | Y |  |
| `is_single_ingredient_label` | `boolean` | N | `false` |
| `section_score` | `smallint` | N | `0` |
| `boxed_warning` | `text` | Y |  |
| `description` | `text` | Y |  |
| `indications_and_usage` | `text` | Y |  |
| `dosage_and_administration` | `text` | Y |  |
| `contraindications` | `text` | Y |  |
| `warnings_and_cautions` | `text` | Y |  |
| `adverse_reactions` | `text` | Y |  |
| `drug_interactions` | `text` | Y |  |
| `use_in_specific_populations` | `text` | Y |  |
| `pregnancy` | `text` | Y |  |
| `pediatric_use` | `text` | Y |  |
| `geriatric_use` | `text` | Y |  |
| `overdosage` | `text` | Y |  |
| `clinical_pharmacology` | `text` | Y |  |
| `mechanism_of_action` | `text` | Y |  |
| `pharmacodynamics` | `text` | Y |  |
| `pharmacokinetics` | `text` | Y |  |
| `nonclinical_toxicology` | `text` | Y |  |
| `clinical_studies` | `text` | Y |  |
| `recent_major_changes` | `text` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `ext_ingr_monographs_pkey` (PK): `CREATE UNIQUE INDEX ext_ingr_monographs_pkey ON src.ext_ingr_monographs USING btree (monograph_key)`
- `idx_ext_mono_name_trgm` (INDEX): `CREATE INDEX idx_ext_mono_name_trgm ON src.ext_ingr_monographs USING gin (canonical_name gin_trgm_ops)`
- `idx_ext_mono_rxcui` (INDEX): `CREATE INDEX idx_ext_mono_rxcui ON src.ext_ingr_monographs USING btree (rxcui) WHERE (rxcui IS NOT NULL)`
- `idx_ext_mono_unii` (INDEX): `CREATE INDEX idx_ext_mono_unii ON src.ext_ingr_monographs USING btree (unii) WHERE (unii IS NOT NULL)`

#### `src.hira_atc_master` (Table, 건수: 21,967)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `edi_code` | `character varying(20)` | N |  |
| `atc_code` | `character varying(20)` | N |  |
| `atc_name` | `text` | Y |  |
| `ingr_code` | `character varying(20)` | Y |  |
| `meft_div_no` | `character varying(20)` | Y |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `atc_lvl1` | `character varying(1)` | Y | `"left"((atc_code)::text, 1)` |
| `atc_lvl2` | `character varying(3)` | Y | `"left"((atc_code)::text, 3)` |
| `atc_lvl3` | `character varying(4)` | Y | `"left"((atc_code)::text, 4)` |
| `atc_lvl4` | `character varying(5)` | Y | `"left"((atc_code)::text, 5)` |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `hira_atc_master_pkey` (PK): `CREATE UNIQUE INDEX hira_atc_master_pkey ON src.hira_atc_master USING btree (edi_code, atc_code)`
- `idx_hira_atc_code` (INDEX): `CREATE INDEX idx_hira_atc_code ON src.hira_atc_master USING btree (atc_code)`
- `idx_hira_atc_ingr` (INDEX): `CREATE INDEX idx_hira_atc_ingr ON src.hira_atc_master USING btree (ingr_code) WHERE (ingr_code IS NOT NULL)`
- `idx_hira_atc_lvl4` (INDEX): `CREATE INDEX idx_hira_atc_lvl4 ON src.hira_atc_master USING btree (atc_lvl4)`

#### `src.hira_dgamt` (Table, 건수: 94,433)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `edi_code` | `character varying(9)` | N |  |
| `apply_start_date` | `date` | N |  |
| `item_name` | `text` | N |  |
| `entp_name` | `text` | Y |  |
| `ingr_code` | `character varying(20)` | Y |  |
| `meft_div_no` | `character varying(10)` | Y |  |
| `route` | `character varying(20)` | Y |  |
| `spec` | `character varying(50)` | Y |  |
| `unit` | `character varying(30)` | Y |  |
| `max_price` | `bigint` | Y |  |
| `pay_type` | `character varying(20)` | Y |  |
| `etc_otc` | `character varying(20)` | Y |  |
| `subst_possible_type` | `character varying(30)` | Y |  |
| `low_price_ess_type` | `character varying(30)` | Y |  |
| `low_price_ess_add_price` | `bigint` | Y |  |
| `opt_compound_type` | `character varying(50)` | Y |  |
| `prev_edi_code` | `character varying(20)` | Y |  |
| `next_edi_code` | `character varying(20)` | Y |  |
| `sell_expect_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `hira_dgamt_pkey` (PK): `CREATE UNIQUE INDEX hira_dgamt_pkey ON src.hira_dgamt USING btree (edi_code, apply_start_date)`
- `idx_hira_dgamt_apply_date` (INDEX): `CREATE INDEX idx_hira_dgamt_apply_date ON src.hira_dgamt USING btree (apply_start_date DESC)`
- `idx_hira_dgamt_ingr` (INDEX): `CREATE INDEX idx_hira_dgamt_ingr ON src.hira_dgamt USING btree (ingr_code) WHERE (ingr_code IS NOT NULL)`
- `idx_hira_dgamt_pay_type` (INDEX): `CREATE INDEX idx_hira_dgamt_pay_type ON src.hira_dgamt USING btree (pay_type)`

#### `src.hira_disease_master` (Table, 건수: 44,846)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `disease_code` | `character varying(20)` | N |  |
| `disease_cat3` | `character varying(3)` | Y | `"left"((disease_code)::text, 3)` |
| `disease_kor_name` | `text` | N |  |
| `disease_eng_name` | `text` | Y |  |
| `synonyms_kor` | `text` | Y |  |
| `synonyms_eng` | `text` | Y |  |
| `alias_count` | `integer` | N | `0` |
| `complete_flag` | `character varying(10)` | Y |  |
| `main_disease_flag` | `character varying(20)` | Y |  |
| `sex_type` | `character varying(20)` | Y |  |
| `min_age` | `character varying(20)` | Y |  |
| `max_age` | `character varying(20)` | Y |  |
| `med_type` | `character varying(30)` | Y |  |
| `infect_type` | `character varying(30)` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `hira_disease_master_pkey` (PK): `CREATE UNIQUE INDEX hira_disease_master_pkey ON src.hira_disease_master USING btree (disease_code)`
- `idx_hira_disease_cat3` (INDEX): `CREATE INDEX idx_hira_disease_cat3 ON src.hira_disease_master USING btree (disease_cat3)`
- `idx_hira_disease_eng_trgm` (INDEX): `CREATE INDEX idx_hira_disease_eng_trgm ON src.hira_disease_master USING gin (disease_eng_name gin_trgm_ops)`
- `idx_hira_disease_kor_trgm` (INDEX): `CREATE INDEX idx_hira_disease_kor_trgm ON src.hira_disease_master USING gin (disease_kor_name gin_trgm_ops)`
- `idx_hira_disease_syn_trgm` (INDEX): `CREATE INDEX idx_hira_disease_syn_trgm ON src.hira_disease_master USING gin (synonyms_kor gin_trgm_ops)`

#### `src.hira_ingr_master` (Table, 건수: 60,901)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `ingr_code` | `character varying(20)` | N |  |
| `ingr_name` | `text` | N |  |
| `quantity_text` | `text` | N | `''::text` |
| `unit_name` | `text` | N | `''::text` |
| `meft_div_no` | `character varying(10)` | Y |  |
| `div_name` | `text` | Y |  |
| `route` | `text` | Y |  |
| `form_name` | `text` | Y |  |
| `ingr_base_code` | `character varying(4)` | Y | `SUBSTRING(ingr_code FROM 1 FOR 4)` |
| `strength_code` | `character varying(2)` | Y | `SUBSTRING(ingr_code FROM 5 FOR 2)` |
| `route_code` | `character varying(1)` | Y | `SUBSTRING(ingr_code FROM 7 FOR 1)` |
| `form_code` | `character varying(2)` | Y | `SUBSTRING(ingr_code FROM 8 FOR 2)` |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `hira_ingr_master_pkey` (PK): `CREATE UNIQUE INDEX hira_ingr_master_pkey ON src.hira_ingr_master USING btree (ingr_code, ingr_name, quantity_text, unit_name)`
- `idx_hira_ingr_base_code` (INDEX): `CREATE INDEX idx_hira_ingr_base_code ON src.hira_ingr_master USING btree (ingr_base_code)`
- `idx_hira_ingr_meft_div` (INDEX): `CREATE INDEX idx_hira_ingr_meft_div ON src.hira_ingr_master USING btree (meft_div_no)`

#### `src.kpis_standard_codes` (Table, 건수: 513,841)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `kd_barcode` | `character varying(13)` | N |  |
| `apply_start_date` | `date` | N |  |
| `apply_end_date` | `date` | N |  |
| `edi_code` | `character varying(9)` | N |  |
| `item_seq` | `character varying(20)` | N |  |
| `std_name` | `text` | N |  |
| `transfer_start_date` | `date` | Y |  |
| `transfer_end_date` | `date` | Y |  |
| `pack_total_qty` | `integer` | Y |  |
| `max_price` | `bigint` | Y |  |
| `pay_type_code` | `character varying(2)` | Y |  |
| `is_safety_otc` | `boolean` | Y |  |
| `etc_otc_code` | `character varying(2)` | Y |  |
| `is_special_drug` | `boolean` | Y |  |
| `mfds_cancel_date` | `date` | Y |  |
| `serial_excl_code` | `character varying(2)` | Y |  |
| `serial_excl_reason_code` | `character varying(4)` | Y |  |
| `reader_type_code` | `character varying(2)` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `kpis_standard_codes_pkey` (PK): `CREATE UNIQUE INDEX kpis_standard_codes_pkey ON src.kpis_standard_codes USING btree (kd_barcode, apply_start_date)`
- `idx_kpis_apply_end` (INDEX): `CREATE INDEX idx_kpis_apply_end ON src.kpis_standard_codes USING btree (apply_end_date DESC)`
- `idx_kpis_edi_code` (INDEX): `CREATE INDEX idx_kpis_edi_code ON src.kpis_standard_codes USING btree (edi_code)`
- `idx_kpis_item_edi` (INDEX): `CREATE INDEX idx_kpis_item_edi ON src.kpis_standard_codes USING btree (item_seq, edi_code)`

#### `src.mfds_drug_bioeq` (Table, 건수: 12,053)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `biz_reg_no` | `character varying(30)` | Y |  |
| `ingr_kor_name` | `text` | Y |  |
| `ingr_qty` | `text` | Y |  |
| `dosage_form_name` | `text` | Y |  |
| `notice_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_drug_bioeq_pkey` (PK): `CREATE UNIQUE INDEX mfds_drug_bioeq_pkey ON src.mfds_drug_bioeq USING btree (item_seq)`
- `idx_mfds_bioeq_notice_date` (INDEX): `CREATE INDEX idx_mfds_bioeq_notice_date ON src.mfds_drug_bioeq USING btree (notice_date DESC)`

#### `src.mfds_drug_comp` (Table, 건수: 3,345)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `biz_reg_no` | `character varying(30)` | Y |  |
| `ingr_name` | `text` | Y |  |
| `comp_drug_type` | `text` | Y |  |
| `dosage_form_name` | `text` | Y |  |
| `notice_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_drug_comp_pkey` (PK): `CREATE UNIQUE INDEX mfds_drug_comp_pkey ON src.mfds_drug_comp USING btree (item_seq)`
- `idx_mfds_comp_notice_date` (INDEX): `CREATE INDEX idx_mfds_comp_notice_date ON src.mfds_drug_comp USING btree (notice_date DESC)`

#### `src.mfds_drug_guides` (Table, 건수: 4,740)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `biz_reg_no` | `text` | Y |  |
| `efficacy_text` | `text` | Y |  |
| `usage_text` | `text` | Y |  |
| `warning_text` | `text` | Y |  |
| `precaution_text` | `text` | Y |  |
| `interaction_text` | `text` | Y |  |
| `side_effect_text` | `text` | Y |  |
| `storage_text` | `text` | Y |  |
| `image_url` | `text` | Y |  |
| `open_date` | `date` | Y |  |
| `update_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_drug_guides_pkey` (PK): `CREATE UNIQUE INDEX mfds_drug_guides_pkey ON src.mfds_drug_guides USING btree (item_seq)`
- `idx_mfds_guides_update_date` (INDEX): `CREATE INDEX idx_mfds_guides_update_date ON src.mfds_drug_guides USING btree (update_date DESC)`

#### `src.mfds_drug_idents` (Table, 건수: 25,521)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `item_eng_name` | `text` | Y |  |
| `entp_seq` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `biz_reg_no` | `text` | Y |  |
| `appearance` | `text` | Y |  |
| `image_url` | `text` | Y |  |
| `print_front` | `text` | Y |  |
| `print_back` | `text` | Y |  |
| `drug_shape` | `text` | Y |  |
| `color_front` | `text` | Y |  |
| `color_back` | `text` | Y |  |
| `line_front` | `text` | Y |  |
| `line_back` | `text` | Y |  |
| `length_long` | `text` | Y |  |
| `length_short` | `text` | Y |  |
| `thickness` | `text` | Y |  |
| `dosage_form_name` | `text` | Y |  |
| `class_no` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `mark_front_desc` | `text` | Y |  |
| `mark_back_desc` | `text` | Y |  |
| `mark_front_img_url` | `text` | Y |  |
| `mark_back_img_url` | `text` | Y |  |
| `mark_front_code` | `text` | Y |  |
| `mark_back_code` | `text` | Y |  |
| `edi_code_raw` | `text` | Y |  |
| `std_code_raw` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `image_regist_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_drug_idents_pkey` (PK): `CREATE UNIQUE INDEX mfds_drug_idents_pkey ON src.mfds_drug_idents USING btree (item_seq)`
- `idx_mfds_idents_class_no` (INDEX): `CREATE INDEX idx_mfds_idents_class_no ON src.mfds_drug_idents USING btree (class_no)`
- `idx_mfds_idents_shape_color` (INDEX): `CREATE INDEX idx_mfds_idents_shape_color ON src.mfds_drug_idents USING btree (drug_shape, color_front, color_back)`

#### `src.mfds_drug_main_ingrs` (Table, 건수: 125,189)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `ingr_key` | `character varying(32)` | N |  |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `entp_permit_no` | `character varying(30)` | Y |  |
| `biz_reg_no` | `character varying(20)` | Y |  |
| `total_amount_seq` | `character varying(20)` | Y |  |
| `material_seq` | `character varying(20)` | Y |  |
| `material_code` | `character varying(30)` | Y |  |
| `material_name` | `text` | Y |  |
| `quantity` | `text` | Y |  |
| `unit_name` | `character varying(50)` | Y |  |
| `main_ingr_eng` | `text` | Y |  |
| `active_content_note` | `text` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_drug_main_ingrs_pkey` (PK): `CREATE UNIQUE INDEX mfds_drug_main_ingrs_pkey ON src.mfds_drug_main_ingrs USING btree (ingr_key)`
- `idx_mfds_main_ingrs_code` (INDEX): `CREATE INDEX idx_mfds_main_ingrs_code ON src.mfds_drug_main_ingrs USING btree (material_code) WHERE (material_code IS NOT NULL)`
- `idx_mfds_main_ingrs_item` (INDEX): `CREATE INDEX idx_mfds_main_ingrs_item ON src.mfds_drug_main_ingrs USING btree (item_seq)`
- `idx_mfds_main_ingrs_name` (INDEX): `CREATE INDEX idx_mfds_main_ingrs_name ON src.mfds_drug_main_ingrs USING btree (material_name)`

#### `src.mfds_drug_prmsn_list` (Table, 건수: 42,677)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | N |  |
| `item_eng_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `entp_eng_name` | `text` | Y |  |
| `entp_seq` | `character varying(30)` | Y |  |
| `entp_no` | `character varying(30)` | Y |  |
| `biz_reg_no` | `character varying(20)` | Y |  |
| `permit_date` | `date` | Y |  |
| `industry_type` | `character varying(50)` | Y |  |
| `item_std_code` | `character varying(30)` | Y |  |
| `etc_otc_name` | `character varying(30)` | Y |  |
| `product_type` | `text` | Y |  |
| `permit_no` | `character varying(50)` | Y |  |
| `main_ingr_eng` | `text` | Y |  |
| `main_ingr_count` | `integer` | Y |  |
| `big_image_url` | `text` | Y |  |
| `permit_kind_code` | `character varying(30)` | Y |  |
| `cancel_date` | `date` | Y |  |
| `cancel_status` | `character varying(20)` | Y |  |
| `edi_code_raw` | `text` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_drug_prmsn_list_pkey` (PK): `CREATE UNIQUE INDEX mfds_drug_prmsn_list_pkey ON src.mfds_drug_prmsn_list USING btree (item_seq)`
- `idx_mfds_prmsn_cancel` (INDEX): `CREATE INDEX idx_mfds_prmsn_cancel ON src.mfds_drug_prmsn_list USING btree (cancel_status)`
- `idx_mfds_prmsn_etc_otc` (INDEX): `CREATE INDEX idx_mfds_prmsn_etc_otc ON src.mfds_drug_prmsn_list USING btree (etc_otc_name)`
- `idx_mfds_prmsn_product_type` (INDEX): `CREATE INDEX idx_mfds_prmsn_product_type ON src.mfds_drug_prmsn_list USING btree (product_type)`

#### `src.mfds_drug_recalls` (Table, 건수: 961)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `recall_key` | `character varying(32)` | N |  |
| `item_seq` | `character varying(20)` | Y |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `entp_address` | `text` | Y |  |
| `biz_reg_no` | `character varying(30)` | Y |  |
| `std_code_raw` | `text` | Y |  |
| `recall_reason` | `text` | Y |  |
| `lot_no` | `text` | Y |  |
| `manufacture_date_raw` | `character varying(50)` | Y |  |
| `shelf_life_raw` | `text` | Y |  |
| `package_unit` | `text` | Y |  |
| `command_timestamp_raw` | `character varying(20)` | Y |  |
| `command_date` | `date` | Y |  |
| `open_end_date` | `date` | Y |  |
| `remark` | `text` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_drug_recalls_pkey` (PK): `CREATE UNIQUE INDEX mfds_drug_recalls_pkey ON src.mfds_drug_recalls USING btree (recall_key)`
- `idx_mfds_recalls_cmd_date` (INDEX): `CREATE INDEX idx_mfds_recalls_cmd_date ON src.mfds_drug_recalls USING btree (command_date DESC)`
- `idx_mfds_recalls_item` (INDEX): `CREATE INDEX idx_mfds_recalls_item ON src.mfds_drug_recalls USING btree (item_seq) WHERE (item_seq IS NOT NULL)`
- `idx_mfds_recalls_open_end` (INDEX): `CREATE INDEX idx_mfds_recalls_open_end ON src.mfds_drug_recalls USING btree (open_end_date DESC)`

#### `src.mfds_drugs` (Table, 건수: 42,677)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | N |  |
| `item_eng_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `entp_eng_name` | `text` | Y |  |
| `entp_no` | `character varying(30)` | Y |  |
| `biz_reg_no` | `character varying(20)` | Y |  |
| `consign_manufacturer` | `text` | Y |  |
| `etc_otc_code` | `character varying(20)` | Y |  |
| `permit_kind_name` | `character varying(50)` | Y |  |
| `product_category` | `character varying(50)` | Y |  |
| `industry_type` | `character varying(100)` | Y |  |
| `new_drug_class` | `character varying(100)` | Y |  |
| `narcotic_kind` | `character varying(100)` | Y |  |
| `is_rare_drug` | `boolean` | Y |  |
| `atc_code` | `character varying(20)` | Y |  |
| `cancel_status` | `character varying(20)` | Y |  |
| `permit_date` | `date` | Y |  |
| `cancel_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `reexam_target` | `text` | Y |  |
| `reexam_period` | `text` | Y |  |
| `data_protect_start_date` | `date` | Y |  |
| `data_protect_end_date` | `date` | Y |  |
| `change_history` | `text` | Y |  |
| `appearance` | `text` | Y |  |
| `total_content` | `text` | Y |  |
| `package_unit` | `text` | Y |  |
| `storage_method` | `text` | Y |  |
| `validity_period` | `text` | Y |  |
| `material_raw` | `text` | Y |  |
| `main_ingr_kor` | `text` | Y |  |
| `main_ingr_eng` | `text` | Y |  |
| `additives_raw` | `text` | Y |  |
| `edi_code_raw` | `text` | Y |  |
| `barcode_raw` | `text` | Y |  |
| `ee_doc_url` | `text` | Y |  |
| `ud_doc_url` | `text` | Y |  |
| `nb_doc_url` | `text` | Y |  |
| `insert_file_url` | `text` | Y |  |
| `ee_doc_text` | `text` | Y |  |
| `ud_doc_text` | `text` | Y |  |
| `nb_doc_text` | `text` | Y |  |
| `pn_doc_text` | `text` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_drugs_pkey` (PK): `CREATE UNIQUE INDEX mfds_drugs_pkey ON src.mfds_drugs USING btree (item_seq)`
- `idx_mfds_drugs_atc` (INDEX): `CREATE INDEX idx_mfds_drugs_atc ON src.mfds_drugs USING btree (atc_code) WHERE (atc_code IS NOT NULL)`
- `idx_mfds_drugs_cancel` (INDEX): `CREATE INDEX idx_mfds_drugs_cancel ON src.mfds_drugs USING btree (cancel_status)`
- `idx_mfds_drugs_change_date` (INDEX): `CREATE INDEX idx_mfds_drugs_change_date ON src.mfds_drugs USING btree (change_date DESC) WHERE (change_date IS NOT NULL)`
- `idx_mfds_drugs_deleted` (INDEX): `CREATE INDEX idx_mfds_drugs_deleted ON src.mfds_drugs USING btree (deleted_at DESC) WHERE is_deleted`
- `idx_mfds_drugs_permit_date` (INDEX): `CREATE INDEX idx_mfds_drugs_permit_date ON src.mfds_drugs USING btree (permit_date DESC) WHERE (permit_date IS NOT NULL)`

#### `src.mfds_dur_age` (Table, 건수: 2,767)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `rule_key` | `character varying(32)` | N |  |
| `type_name` | `text` | Y |  |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `class_code` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `appearance` | `text` | Y |  |
| `form_name` | `text` | Y |  |
| `mix_type` | `text` | Y |  |
| `ingr_code` | `text` | Y |  |
| `ingr_name` | `text` | Y |  |
| `ingr_eng_name` | `text` | Y |  |
| `ingr_eng_full_name` | `text` | Y |  |
| `mix_ingr` | `text` | Y |  |
| `main_ingr` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `notice_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_dur_age_pkey` (PK): `CREATE UNIQUE INDEX mfds_dur_age_pkey ON src.mfds_dur_age USING btree (rule_key)`
- `idx_mfds_dur_age_ingr` (INDEX): `CREATE INDEX idx_mfds_dur_age_ingr ON src.mfds_dur_age USING btree (ingr_code)`
- `idx_mfds_dur_age_item` (INDEX): `CREATE INDEX idx_mfds_dur_age_item ON src.mfds_dur_age USING btree (item_seq)`

#### `src.mfds_dur_dosage` (Table, 건수: 6,396)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `rule_key` | `character varying(32)` | N |  |
| `type_name` | `text` | Y |  |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `class_code` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `appearance` | `text` | Y |  |
| `form_name` | `text` | Y |  |
| `mix_type` | `text` | Y |  |
| `ingr_code` | `text` | Y |  |
| `ingr_name` | `text` | Y |  |
| `ingr_eng_name` | `text` | Y |  |
| `ingr_eng_full_name` | `text` | Y |  |
| `mix_ingr` | `text` | Y |  |
| `main_ingr` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `notice_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_dur_dosage_pkey` (PK): `CREATE UNIQUE INDEX mfds_dur_dosage_pkey ON src.mfds_dur_dosage USING btree (rule_key)`
- `idx_mfds_dur_dosage_ingr` (INDEX): `CREATE INDEX idx_mfds_dur_dosage_ingr ON src.mfds_dur_dosage USING btree (ingr_code)`
- `idx_mfds_dur_dosage_item` (INDEX): `CREATE INDEX idx_mfds_dur_dosage_item ON src.mfds_dur_dosage USING btree (item_seq)`

#### `src.mfds_dur_duration` (Table, 건수: 461)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `rule_key` | `character varying(32)` | N |  |
| `type_name` | `text` | Y |  |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `class_code` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `appearance` | `text` | Y |  |
| `form_name` | `text` | Y |  |
| `mix_type` | `text` | Y |  |
| `ingr_code` | `text` | Y |  |
| `ingr_name` | `text` | Y |  |
| `ingr_eng_name` | `text` | Y |  |
| `ingr_eng_full_name` | `text` | Y |  |
| `mix_ingr` | `text` | Y |  |
| `main_ingr` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `notice_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_dur_duration_pkey` (PK): `CREATE UNIQUE INDEX mfds_dur_duration_pkey ON src.mfds_dur_duration USING btree (rule_key)`
- `idx_mfds_dur_duration_ingr` (INDEX): `CREATE INDEX idx_mfds_dur_duration_ingr ON src.mfds_dur_duration USING btree (ingr_code)`
- `idx_mfds_dur_duration_item` (INDEX): `CREATE INDEX idx_mfds_dur_duration_item ON src.mfds_dur_duration USING btree (item_seq)`

#### `src.mfds_dur_efficacy_dup` (Table, 건수: 7,092)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `rule_key` | `character varying(32)` | N |  |
| `dur_seq` | `text` | Y |  |
| `type_name` | `text` | Y |  |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `biz_reg_no` | `text` | Y |  |
| `etc_otc_code` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `class_code` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `appearance` | `text` | Y |  |
| `form_code` | `text` | Y |  |
| `form_code_name` | `text` | Y |  |
| `form_name` | `text` | Y |  |
| `mix_type` | `text` | Y |  |
| `ingr_code` | `text` | Y |  |
| `ingr_name` | `text` | Y |  |
| `ingr_eng_name` | `text` | Y |  |
| `ingr_eng_full_name` | `text` | Y |  |
| `mix_ingr` | `text` | Y |  |
| `main_ingr` | `text` | Y |  |
| `effect_group_name` | `text` | Y |  |
| `series_name` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `notice_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_dur_efficacy_dup_pkey` (PK): `CREATE UNIQUE INDEX mfds_dur_efficacy_dup_pkey ON src.mfds_dur_efficacy_dup USING btree (rule_key)`
- `idx_mfds_dur_efcy_group` (INDEX): `CREATE INDEX idx_mfds_dur_efcy_group ON src.mfds_dur_efficacy_dup USING btree (effect_group_name, series_name)`
- `idx_mfds_dur_efcy_ingr` (INDEX): `CREATE INDEX idx_mfds_dur_efcy_ingr ON src.mfds_dur_efficacy_dup USING btree (ingr_code)`
- `idx_mfds_dur_efcy_item` (INDEX): `CREATE INDEX idx_mfds_dur_efcy_item ON src.mfds_dur_efficacy_dup USING btree (item_seq)`

#### `src.mfds_dur_elderly` (Table, 건수: 2,299)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `rule_key` | `character varying(32)` | N |  |
| `type_name` | `text` | Y |  |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `class_code` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `appearance` | `text` | Y |  |
| `form_name` | `text` | Y |  |
| `mix_type` | `text` | Y |  |
| `ingr_code` | `text` | Y |  |
| `ingr_name` | `text` | Y |  |
| `ingr_eng_name` | `text` | Y |  |
| `ingr_eng_full_name` | `text` | Y |  |
| `mix_ingr` | `text` | Y |  |
| `main_ingr` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `notice_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_dur_elderly_pkey` (PK): `CREATE UNIQUE INDEX mfds_dur_elderly_pkey ON src.mfds_dur_elderly USING btree (rule_key)`
- `idx_mfds_dur_elder_ingr` (INDEX): `CREATE INDEX idx_mfds_dur_elder_ingr ON src.mfds_dur_elderly USING btree (ingr_code)`
- `idx_mfds_dur_elder_item` (INDEX): `CREATE INDEX idx_mfds_dur_elder_item ON src.mfds_dur_elderly USING btree (item_seq)`

#### `src.mfds_dur_ingr_combo` (Table, 건수: 1,838)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `combo_key` | `character varying(32)` | N |  |
| `type_name` | `text` | Y |  |
| `ingr_code` | `character varying(20)` | N |  |
| `ingr_kor_name` | `text` | Y |  |
| `ingr_eng_name` | `text` | Y |  |
| `mix_type` | `text` | Y |  |
| `mix_ingr` | `text` | Y |  |
| `origin_raw` | `text` | Y |  |
| `ingr_class` | `text` | Y |  |
| `mixture_ingr_code` | `character varying(20)` | N |  |
| `mixture_ingr_kor_name` | `text` | Y |  |
| `mixture_ingr_eng_name` | `text` | Y |  |
| `mixture_mix_type` | `text` | Y |  |
| `mixture_mix_ingr` | `text` | Y |  |
| `mixture_origin_raw` | `text` | Y |  |
| `mixture_class` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `status_name` | `character varying(20)` | Y |  |
| `notice_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_dur_ingr_combo_pkey` (PK): `CREATE UNIQUE INDEX mfds_dur_ingr_combo_pkey ON src.mfds_dur_ingr_combo USING btree (combo_key)`
- `idx_mfds_dur_combo_ingr` (INDEX): `CREATE INDEX idx_mfds_dur_combo_ingr ON src.mfds_dur_ingr_combo USING btree (ingr_code)`
- `idx_mfds_dur_combo_mix` (INDEX): `CREATE INDEX idx_mfds_dur_combo_mix ON src.mfds_dur_ingr_combo USING btree (mixture_ingr_code)`
- `idx_mfds_dur_combo_status` (INDEX): `CREATE INDEX idx_mfds_dur_combo_status ON src.mfds_dur_ingr_combo USING btree (status_name)`

#### `src.mfds_dur_pregnancy` (Table, 건수: 15,789)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `rule_key` | `character varying(32)` | N |  |
| `type_name` | `text` | Y |  |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `class_code` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `appearance` | `text` | Y |  |
| `form_name` | `text` | Y |  |
| `mix_type` | `text` | Y |  |
| `ingr_code` | `text` | Y |  |
| `ingr_name` | `text` | Y |  |
| `ingr_eng_name` | `text` | Y |  |
| `ingr_eng_full_name` | `text` | Y |  |
| `mix_ingr` | `text` | Y |  |
| `main_ingr` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `notice_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_dur_pregnancy_pkey` (PK): `CREATE UNIQUE INDEX mfds_dur_pregnancy_pkey ON src.mfds_dur_pregnancy USING btree (rule_key)`
- `idx_mfds_dur_preg_ingr` (INDEX): `CREATE INDEX idx_mfds_dur_preg_ingr ON src.mfds_dur_pregnancy USING btree (ingr_code)`
- `idx_mfds_dur_preg_item` (INDEX): `CREATE INDEX idx_mfds_dur_preg_item ON src.mfds_dur_pregnancy USING btree (item_seq)`

#### `src.mfds_dur_split` (Table, 건수: 2,193)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `rule_key` | `character varying(32)` | N |  |
| `type_name` | `text` | Y |  |
| `item_seq` | `character varying(20)` | N |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `biz_reg_no` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `class_code` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `appearance` | `text` | Y |  |
| `form_code_name` | `text` | Y |  |
| `mix_type` | `text` | Y |  |
| `main_ingr` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `row_hash` | `character varying(64)` | N |  |
| `first_seen_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |
| `is_deleted` | `boolean` | N | `false` |
| `deleted_at` | `timestamp with time zone` | Y |  |

**인덱스:**
- `mfds_dur_split_pkey` (PK): `CREATE UNIQUE INDEX mfds_dur_split_pkey ON src.mfds_dur_split USING btree (rule_key)`
- `idx_mfds_dur_split_item` (INDEX): `CREATE INDEX idx_mfds_dur_split_item ON src.mfds_dur_split USING btree (item_seq)`

### `core` 스키마 (6개)

#### `core.drug_disease_links` (Table, 건수: 195,726)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `disease_code` | `character varying(20)` | N |  |
| `matched_term` | `text` | N |  |
| `match_source` | `character varying(10)` | N |  |
| `match_score` | `smallint` | N |  |
| `row_hash` | `character varying(64)` | Y |  |
| `loaded_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |

**인덱스:**
- `drug_disease_links_pkey` (PK): `CREATE UNIQUE INDEX drug_disease_links_pkey ON core.drug_disease_links USING btree (item_seq, disease_code)`
- `idx_core_disease_code` (INDEX): `CREATE INDEX idx_core_disease_code ON core.drug_disease_links USING btree (disease_code)`
- `idx_core_disease_item` (INDEX): `CREATE INDEX idx_core_disease_item ON core.drug_disease_links USING btree (item_seq, match_score DESC)`

#### `core.drug_ingredients` (Table, 건수: 391,546)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `role` | `character varying(10)` | N |  |
| `raw_code` | `character varying(20)` | N | `''::character varying` |
| `ingr_name` | `text` | N |  |
| `display_order` | `smallint` | N |  |
| `row_hash` | `character varying(64)` | Y |  |
| `loaded_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |

**인덱스:**
- `drug_ingredients_pkey` (PK): `CREATE UNIQUE INDEX drug_ingredients_pkey ON core.drug_ingredients USING btree (item_seq, role, raw_code, ingr_name)`
- `idx_core_ingr_item_role` (INDEX): `CREATE INDEX idx_core_ingr_item_role ON core.drug_ingredients USING btree (item_seq, role, display_order)`
- `idx_core_ingr_name_trgm` (INDEX): `CREATE INDEX idx_core_ingr_name_trgm ON core.drug_ingredients USING gin (ingr_name gin_trgm_ops)`
- `idx_core_ingr_raw_code` (INDEX): `CREATE INDEX idx_core_ingr_raw_code ON core.drug_ingredients USING btree (raw_code) WHERE ((raw_code)::text <> ''::text)`
- `idx_core_ingr_role_name` (INDEX): `CREATE INDEX idx_core_ingr_role_name ON core.drug_ingredients USING btree (role, ingr_name)`

#### `core.drug_materials` (Table, 건수: 94,050)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `seq_no` | `smallint` | N |  |
| `total_qty` | `text` | Y |  |
| `ingr_name` | `text` | N |  |
| `amount` | `character varying(100)` | Y |  |
| `unit` | `character varying(100)` | Y |  |
| `standard` | `character varying(100)` | Y |  |
| `ingr_info` | `text` | Y |  |
| `row_hash` | `character varying(64)` | Y |  |
| `loaded_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |

**인덱스:**
- `drug_materials_pkey` (PK): `CREATE UNIQUE INDEX drug_materials_pkey ON core.drug_materials USING btree (item_seq, seq_no)`
- `idx_core_materials_name` (INDEX): `CREATE INDEX idx_core_materials_name ON core.drug_materials USING btree (ingr_name)`

#### `core.drug_monograph_links` (Table, 건수: 46,969)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `monograph_key` | `character varying(255)` | N |  |
| `raw_ingr_norm` | `character varying(255)` | N |  |
| `display_order` | `smallint` | N | `1` |
| `row_hash` | `character varying(64)` | Y |  |
| `loaded_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |

**인덱스:**
- `drug_monograph_links_pkey` (PK): `CREATE UNIQUE INDEX drug_monograph_links_pkey ON core.drug_monograph_links USING btree (item_seq, monograph_key)`
- `idx_core_mono_links_item` (INDEX): `CREATE INDEX idx_core_mono_links_item ON core.drug_monograph_links USING btree (item_seq, display_order)`
- `idx_core_mono_links_key` (INDEX): `CREATE INDEX idx_core_mono_links_key ON core.drug_monograph_links USING btree (monograph_key)`

#### `core.drug_sections` (Table, 건수: 458,875)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | N |  |
| `doc_type` | `character varying(10)` | N |  |
| `section_seq` | `smallint` | N |  |
| `section_code` | `character varying(30)` | N |  |
| `section_group` | `character varying(10)` | N |  |
| `section_title` | `text` | N |  |
| `content` | `text` | N |  |
| `has_renal_info` | `boolean` | N | `false` |
| `has_hepatic_info` | `boolean` | N | `false` |
| `renal_snippet` | `text` | Y |  |
| `hepatic_snippet` | `text` | Y |  |
| `row_hash` | `character varying(64)` | Y |  |
| `loaded_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |

**인덱스:**
- `drug_sections_pkey` (PK): `CREATE UNIQUE INDEX drug_sections_pkey ON core.drug_sections USING btree (item_seq, doc_type, section_seq)`
- `idx_core_sections_code` (INDEX): `CREATE INDEX idx_core_sections_code ON core.drug_sections USING btree (section_code)`
- `idx_core_sections_hepatic` (INDEX): `CREATE INDEX idx_core_sections_hepatic ON core.drug_sections USING btree (item_seq) WHERE has_hepatic_info`
- `idx_core_sections_item_group` (INDEX): `CREATE INDEX idx_core_sections_item_group ON core.drug_sections USING btree (item_seq, section_group, doc_type)`
- `idx_core_sections_renal` (INDEX): `CREATE INDEX idx_core_sections_renal ON core.drug_sections USING btree (item_seq) WHERE has_renal_info`

#### `core.ingr_monograph_summaries` (Table, 건수: 0)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `monograph_key` | `character varying(255)` | N |  |
| `summary_kor` | `jsonb` | N |  |
| `model_name` | `character varying(64)` | Y |  |
| `row_hash` | `character varying(64)` | Y |  |
| `loaded_at` | `timestamp with time zone` | N | `now()` |
| `updated_at` | `timestamp with time zone` | N | `now()` |

**인덱스:**
- `ingr_monograph_summaries_pkey` (PK): `CREATE UNIQUE INDEX ingr_monograph_summaries_pkey ON core.ingr_monograph_summaries USING btree (monograph_key)`

### `gold` 스키마 (26개)

#### `gold.mv_drug_dur_combo` (Materialized View, 건수: 280,832)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `item_name` | `text` | Y |  |
| `combo_key` | `character varying(32)` | Y |  |
| `base_ingr_code` | `character varying(20)` | Y |  |
| `base_ingr_kor_name` | `text` | Y |  |
| `target_ingr_code` | `character varying(20)` | Y |  |
| `target_ingr_kor_name` | `text` | Y |  |
| `target_ingr_eng_name` | `text` | Y |  |
| `target_class` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `notice_date` | `date` | Y |  |

**인덱스:**
- `idx_gold_mv_drug_dur_combo_pk` (UNIQUE): `CREATE UNIQUE INDEX idx_gold_mv_drug_dur_combo_pk ON gold.mv_drug_dur_combo USING btree (item_seq, combo_key, base_ingr_code, target_ingr_code)`
- `idx_gold_mv_drug_dur_combo_base` (INDEX): `CREATE INDEX idx_gold_mv_drug_dur_combo_base ON gold.mv_drug_dur_combo USING btree (base_ingr_code, item_seq)`
- `idx_gold_mv_drug_dur_combo_item` (INDEX): `CREATE INDEX idx_gold_mv_drug_dur_combo_item ON gold.mv_drug_dur_combo USING btree (item_seq, notice_date DESC NULLS LAST)`
- `idx_gold_mv_drug_dur_combo_target` (INDEX): `CREATE INDEX idx_gold_mv_drug_dur_combo_target ON gold.mv_drug_dur_combo USING btree (target_ingr_code)`

#### `gold.mv_drug_flags` (Materialized View, 건수: 42,677)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `recall_count` | `integer` | Y |  |
| `has_active_recall` | `boolean` | Y |  |
| `latest_recall_date` | `date` | Y |  |
| `has_renal_info` | `boolean` | Y |  |
| `has_hepatic_info` | `boolean` | Y |  |
| `parsed_main_ingr_count` | `integer` | Y |  |
| `additive_count` | `integer` | Y |  |
| `dur_combo_count` | `integer` | Y |  |
| `disease_link_count` | `integer` | Y |  |
| `monograph_count` | `integer` | Y |  |
| `has_monograph` | `boolean` | Y |  |

**인덱스:**
- `idx_gold_mv_drug_flags_pk` (UNIQUE): `CREATE UNIQUE INDEX idx_gold_mv_drug_flags_pk ON gold.mv_drug_flags USING btree (item_seq)`
- `idx_gold_mv_drug_flags_active_recall` (INDEX): `CREATE INDEX idx_gold_mv_drug_flags_active_recall ON gold.mv_drug_flags USING btree (item_seq) WHERE has_active_recall`
- `idx_gold_mv_drug_flags_monograph` (INDEX): `CREATE INDEX idx_gold_mv_drug_flags_monograph ON gold.mv_drug_flags USING btree (item_seq) WHERE has_monograph`

#### `gold.mv_drug_master` (Materialized View, 건수: 42,677)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `item_name` | `text` | Y |  |
| `item_eng_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `entp_eng_name` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `cancel_status` | `character varying(20)` | Y |  |
| `is_active_permit` | `boolean` | Y |  |
| `permit_date` | `date` | Y |  |
| `cancel_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `is_rare_drug` | `boolean` | Y |  |
| `appearance` | `text` | Y |  |
| `package_unit` | `text` | Y |  |
| `storage_method` | `text` | Y |  |
| `validity_period` | `text` | Y |  |
| `main_ingr_kor` | `text` | Y |  |
| `main_ingr_eng` | `text` | Y |  |
| `main_ingr_count` | `integer` | Y |  |
| `edi_code` | `character varying(9)` | Y |  |
| `pay_type` | `character varying(20)` | Y |  |
| `max_price` | `bigint` | Y |  |
| `price_apply_date` | `date` | Y |  |
| `hira_spec` | `character varying(50)` | Y |  |
| `hira_unit` | `character varying(30)` | Y |  |
| `subst_possible_type` | `character varying(30)` | Y |  |
| `edi_count` | `integer` | Y |  |
| `barcode_count` | `integer` | Y |  |
| `ingr_code` | `character varying` | Y |  |
| `ingr_base_code` | `text` | Y |  |
| `kfdc_class_no` | `text` | Y |  |
| `meft_div_no` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `route` | `character varying` | Y |  |
| `form_name` | `text` | Y |  |
| `hira_ingr_summary` | `text` | Y |  |
| `atc_code` | `character varying` | Y |  |
| `atc_lvl4` | `text` | Y |  |
| `atc_name` | `text` | Y |  |
| `item_image` | `text` | Y |  |
| `has_pill_ident` | `boolean` | Y |  |
| `drug_shape` | `text` | Y |  |
| `color_front` | `text` | Y |  |
| `color_back` | `text` | Y |  |
| `print_front` | `text` | Y |  |
| `print_back` | `text` | Y |  |
| `line_front` | `text` | Y |  |
| `line_back` | `text` | Y |  |
| `length_long` | `text` | Y |  |
| `length_short` | `text` | Y |  |
| `thickness` | `text` | Y |  |
| `has_easy_guide` | `boolean` | Y |  |
| `is_bioeq` | `boolean` | Y |  |
| `is_comp_drug` | `boolean` | Y |  |
| `consign_manufacturer` | `text` | Y |  |
| `permit_kind_name` | `character varying(50)` | Y |  |
| `product_category` | `character varying(50)` | Y |  |
| `industry_type` | `character varying(100)` | Y |  |
| `new_drug_class` | `character varying(100)` | Y |  |
| `narcotic_kind` | `character varying(100)` | Y |  |
| `is_narcotic` | `boolean` | Y |  |
| `is_new_drug` | `boolean` | Y |  |
| `is_imported` | `boolean` | Y |  |
| `has_pn_doc` | `boolean` | Y |  |
| `dur_rule_count` | `integer` | Y |  |
| `dur_type_codes` | `text[]` | Y |  |
| `dur_type_names` | `text[]` | Y |  |
| `has_dur_pregnancy` | `boolean` | Y |  |
| `has_dur_age` | `boolean` | Y |  |
| `has_dur_elderly` | `boolean` | Y |  |
| `has_dur_dosage` | `boolean` | Y |  |
| `has_dur_duration` | `boolean` | Y |  |
| `has_dur_efficacy_dup` | `boolean` | Y |  |
| `has_dur_split` | `boolean` | Y |  |

**인덱스:**
- `idx_gold_mv_drug_master_pk` (UNIQUE): `CREATE UNIQUE INDEX idx_gold_mv_drug_master_pk ON gold.mv_drug_master USING btree (item_seq)`
- `idx_gold_mv_drug_master_active` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_active ON gold.mv_drug_master USING btree (permit_date DESC NULLS LAST, item_seq) WHERE is_active_permit`
- `idx_gold_mv_drug_master_atc` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_atc ON gold.mv_drug_master USING btree (atc_code, is_active_permit) WHERE (atc_code IS NOT NULL)`
- `idx_gold_mv_drug_master_atc_lvl4` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_atc_lvl4 ON gold.mv_drug_master USING btree (atc_lvl4, is_active_permit) WHERE (atc_lvl4 IS NOT NULL)`
- `idx_gold_mv_drug_master_edi` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_edi ON gold.mv_drug_master USING btree (edi_code) WHERE (edi_code IS NOT NULL)`
- `idx_gold_mv_drug_master_entp_name_trgm` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_entp_name_trgm ON gold.mv_drug_master USING gin (entp_name gin_trgm_ops) WHERE (entp_name IS NOT NULL)`
- `idx_gold_mv_drug_master_hira_ingr_trgm` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_hira_ingr_trgm ON gold.mv_drug_master USING gin (hira_ingr_summary gin_trgm_ops) WHERE (hira_ingr_summary IS NOT NULL)`
- `idx_gold_mv_drug_master_ingr` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_ingr ON gold.mv_drug_master USING btree (ingr_code, is_active_permit) WHERE (ingr_code IS NOT NULL)`
- `idx_gold_mv_drug_master_ingr_base` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_ingr_base ON gold.mv_drug_master USING btree (ingr_base_code, is_active_permit) WHERE (ingr_base_code IS NOT NULL)`
- `idx_gold_mv_drug_master_ingr_eng_trgm` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_ingr_eng_trgm ON gold.mv_drug_master USING gin (main_ingr_eng gin_trgm_ops) WHERE (main_ingr_eng IS NOT NULL)`
- `idx_gold_mv_drug_master_ingr_kor_trgm` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_ingr_kor_trgm ON gold.mv_drug_master USING gin (main_ingr_kor gin_trgm_ops) WHERE (main_ingr_kor IS NOT NULL)`
- `idx_gold_mv_drug_master_item_eng_trgm` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_item_eng_trgm ON gold.mv_drug_master USING gin (item_eng_name gin_trgm_ops) WHERE (item_eng_name IS NOT NULL)`
- `idx_gold_mv_drug_master_item_name_trgm` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_item_name_trgm ON gold.mv_drug_master USING gin (item_name gin_trgm_ops) WHERE (item_name IS NOT NULL)`
- `idx_gold_mv_drug_master_kfdc_class` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_kfdc_class ON gold.mv_drug_master USING btree (kfdc_class_no) WHERE (kfdc_class_no IS NOT NULL)`
- `idx_gold_mv_drug_master_meft_div` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_meft_div ON gold.mv_drug_master USING btree (meft_div_no) WHERE (meft_div_no IS NOT NULL)`
- `idx_gold_mv_drug_master_pill_shape_color` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_pill_shape_color ON gold.mv_drug_master USING btree (drug_shape, color_front, color_back) WHERE has_pill_ident`
- `idx_gold_mv_drug_master_print_back_trgm` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_print_back_trgm ON gold.mv_drug_master USING gin (print_back gin_trgm_ops) WHERE (print_back IS NOT NULL)`
- `idx_gold_mv_drug_master_print_front_trgm` (INDEX): `CREATE INDEX idx_gold_mv_drug_master_print_front_trgm ON gold.mv_drug_master USING gin (print_front gin_trgm_ops) WHERE (print_front IS NOT NULL)`

#### `gold.mv_dur_ingr_drugs` (Materialized View, 건수: 15,676)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `dur_ingr_code` | `character varying(20)` | Y |  |
| `item_seq` | `character varying(20)` | Y |  |

**인덱스:**
- `idx_gold_mv_dur_ingr_drugs_pk` (UNIQUE): `CREATE UNIQUE INDEX idx_gold_mv_dur_ingr_drugs_pk ON gold.mv_dur_ingr_drugs USING btree (dur_ingr_code, item_seq)`
- `idx_gold_mv_dur_ingr_drugs_item` (INDEX): `CREATE INDEX idx_gold_mv_dur_ingr_drugs_item ON gold.mv_dur_ingr_drugs USING btree (item_seq, dur_ingr_code)`

#### `gold.v_drug_alternatives` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `source_item_seq` | `character varying(20)` | Y |  |
| `alt_type` | `text` | Y |  |
| `match_key` | `character varying` | Y |  |
| `alt_item_seq` | `character varying(20)` | Y |  |
| `alt_item_name` | `text` | Y |  |
| `alt_entp_name` | `text` | Y |  |
| `alt_etc_otc_name` | `text` | Y |  |
| `alt_edi_code` | `character varying(9)` | Y |  |
| `alt_pay_type` | `character varying(20)` | Y |  |
| `alt_max_price` | `bigint` | Y |  |
| `alt_ingr_code` | `character varying` | Y |  |
| `alt_atc_code` | `character varying` | Y |  |
| `alt_item_image` | `text` | Y |  |
| `alt_is_bioeq` | `boolean` | Y |  |
| `alt_is_comp_drug` | `boolean` | Y |  |
| `source_max_price` | `bigint` | Y |  |
| `price_diff` | `bigint` | Y |  |
| `alt_hira_ingr_summary` | `text` | Y |  |

#### `gold.v_drug_code_packages` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `kd_barcode` | `character varying(13)` | Y |  |
| `edi_code` | `character varying(9)` | Y |  |
| `std_name` | `text` | Y |  |
| `pack_total_qty` | `integer` | Y |  |
| `kpis_max_price` | `bigint` | Y |  |
| `kpis_pay_type_code` | `character varying(2)` | Y |  |
| `hira_pay_type` | `character varying(20)` | Y |  |
| `hira_max_price` | `bigint` | Y |  |
| `hira_spec` | `character varying(50)` | Y |  |
| `hira_unit` | `character varying(30)` | Y |  |
| `subst_possible_type` | `character varying(30)` | Y |  |
| `sell_expect_date` | `date` | Y |  |
| `low_price_ess_type` | `character varying(30)` | Y |  |
| `is_safety_otc` | `boolean` | Y |  |
| `is_special_drug` | `boolean` | Y |  |
| `apply_start_date` | `date` | Y |  |
| `apply_end_date` | `date` | Y |  |

#### `gold.v_drug_detail` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `item_name` | `text` | Y |  |
| `item_eng_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `entp_eng_name` | `text` | Y |  |
| `entp_no` | `character varying(30)` | Y |  |
| `biz_reg_no` | `character varying(20)` | Y |  |
| `permit_no` | `character varying(50)` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `cancel_status` | `character varying(20)` | Y |  |
| `is_active_permit` | `boolean` | Y |  |
| `permit_date` | `date` | Y |  |
| `cancel_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `is_rare_drug` | `boolean` | Y |  |
| `appearance` | `text` | Y |  |
| `total_content` | `text` | Y |  |
| `package_unit` | `text` | Y |  |
| `storage_method` | `text` | Y |  |
| `validity_period` | `text` | Y |  |
| `change_history` | `text` | Y |  |
| `reexam_target` | `text` | Y |  |
| `reexam_period` | `text` | Y |  |
| `data_protect_start_date` | `date` | Y |  |
| `data_protect_end_date` | `date` | Y |  |
| `ee_doc_url` | `text` | Y |  |
| `ud_doc_url` | `text` | Y |  |
| `nb_doc_url` | `text` | Y |  |
| `insert_file_url` | `text` | Y |  |
| `main_ingr_kor` | `text` | Y |  |
| `main_ingr_eng` | `text` | Y |  |
| `main_ingr_count` | `integer` | Y |  |
| `edi_code` | `character varying(9)` | Y |  |
| `pay_type` | `character varying(20)` | Y |  |
| `max_price` | `bigint` | Y |  |
| `price_apply_date` | `date` | Y |  |
| `hira_spec` | `character varying(50)` | Y |  |
| `hira_unit` | `character varying(30)` | Y |  |
| `subst_possible_type` | `character varying(30)` | Y |  |
| `sell_expect_date` | `date` | Y |  |
| `low_price_ess_type` | `character varying(30)` | Y |  |
| `low_price_ess_add_price` | `bigint` | Y |  |
| `opt_compound_type` | `character varying(50)` | Y |  |
| `edi_count` | `integer` | Y |  |
| `barcode_count` | `integer` | Y |  |
| `ingr_code` | `character varying` | Y |  |
| `ingr_base_code` | `text` | Y |  |
| `kfdc_class_no` | `text` | Y |  |
| `meft_div_no` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `route` | `character varying` | Y |  |
| `form_name` | `text` | Y |  |
| `hira_ingr_summary` | `text` | Y |  |
| `atc_code` | `character varying` | Y |  |
| `atc_lvl4` | `text` | Y |  |
| `atc_name` | `text` | Y |  |
| `item_image` | `text` | Y |  |
| `big_image_url` | `text` | Y |  |
| `has_pill_ident` | `boolean` | Y |  |
| `has_easy_guide` | `boolean` | Y |  |
| `is_bioeq` | `boolean` | Y |  |
| `bioeq_notice_date` | `date` | Y |  |
| `is_comp_drug` | `boolean` | Y |  |
| `comp_drug_type` | `text` | Y |  |
| `comp_notice_date` | `date` | Y |  |
| `consign_manufacturer` | `text` | Y |  |
| `permit_kind_name` | `character varying(50)` | Y |  |
| `product_category` | `character varying(50)` | Y |  |
| `industry_type` | `character varying(100)` | Y |  |
| `new_drug_class` | `character varying(100)` | Y |  |
| `narcotic_kind` | `character varying(100)` | Y |  |
| `is_narcotic` | `boolean` | Y |  |
| `is_new_drug` | `boolean` | Y |  |
| `is_imported` | `boolean` | Y |  |
| `has_pn_doc` | `boolean` | Y |  |
| `dur_rule_count` | `integer` | Y |  |
| `dur_type_codes` | `text[]` | Y |  |
| `dur_type_names` | `text[]` | Y |  |
| `recall_count` | `integer` | Y |  |
| `has_active_recall` | `boolean` | Y |  |
| `latest_recall_date` | `date` | Y |  |
| `has_renal_info` | `boolean` | Y |  |
| `has_hepatic_info` | `boolean` | Y |  |
| `parsed_main_ingr_count` | `integer` | Y |  |
| `additive_count` | `integer` | Y |  |
| `dur_combo_count` | `integer` | Y |  |
| `disease_link_count` | `integer` | Y |  |
| `monograph_count` | `integer` | Y |  |
| `has_monograph` | `boolean` | Y |  |

#### `gold.v_drug_diseases` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `disease_code` | `character varying(20)` | Y |  |
| `disease_cat3` | `character varying(3)` | Y |  |
| `disease_kor_name` | `text` | Y |  |
| `disease_eng_name` | `text` | Y |  |
| `matched_term` | `text` | Y |  |
| `match_source` | `character varying(10)` | Y |  |
| `match_score` | `smallint` | Y |  |
| `complete_flag` | `character varying(10)` | Y |  |
| `main_disease_flag` | `character varying(20)` | Y |  |
| `infect_type` | `character varying(30)` | Y |  |

#### `gold.v_drug_dur_combo` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `item_name` | `text` | Y |  |
| `combo_key` | `character varying(32)` | Y |  |
| `base_ingr_code` | `character varying(20)` | Y |  |
| `base_ingr_kor_name` | `text` | Y |  |
| `target_ingr_code` | `character varying(20)` | Y |  |
| `target_ingr_kor_name` | `text` | Y |  |
| `target_ingr_eng_name` | `text` | Y |  |
| `target_class` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `notice_date` | `date` | Y |  |

#### `gold.v_drug_dur_combo_drugs` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `source_item_seq` | `character varying(20)` | Y |  |
| `target_item_seq` | `character varying(20)` | Y |  |
| `target_item_name` | `text` | Y |  |
| `target_entp_name` | `text` | Y |  |
| `target_etc_otc_name` | `text` | Y |  |
| `target_edi_code` | `character varying(9)` | Y |  |
| `target_pay_type` | `character varying(20)` | Y |  |
| `target_max_price` | `bigint` | Y |  |
| `target_item_image` | `text` | Y |  |
| `base_ingr_code` | `character varying(20)` | Y |  |
| `base_ingr_kor_name` | `text` | Y |  |
| `target_ingr_code` | `character varying(20)` | Y |  |
| `target_ingr_kor_name` | `text` | Y |  |
| `target_ingr_eng_name` | `text` | Y |  |
| `target_class` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `notice_date` | `date` | Y |  |

#### `gold.v_drug_dur_details` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `rule_key` | `character varying(32)` | Y |  |
| `item_seq` | `character varying(20)` | Y |  |
| `dur_type` | `text` | Y |  |
| `type_name` | `text` | Y |  |
| `ingr_code` | `text` | Y |  |
| `ingr_name` | `text` | Y |  |
| `ingr_eng_name` | `text` | Y |  |
| `mix_type` | `text` | Y |  |
| `mix_ingr` | `text` | Y |  |
| `main_ingr` | `text` | Y |  |
| `effect_group_name` | `text` | Y |  |
| `series_name` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `notice_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |

#### `gold.v_drug_easy_guide` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `efficacy_text` | `text` | Y |  |
| `usage_text` | `text` | Y |  |
| `warning_text` | `text` | Y |  |
| `precaution_text` | `text` | Y |  |
| `interaction_text` | `text` | Y |  |
| `side_effect_text` | `text` | Y |  |
| `storage_text` | `text` | Y |  |
| `image_url` | `text` | Y |  |
| `open_date` | `date` | Y |  |
| `update_date` | `date` | Y |  |

#### `gold.v_drug_ident` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `appearance` | `text` | Y |  |
| `image_url` | `text` | Y |  |
| `print_front` | `text` | Y |  |
| `print_back` | `text` | Y |  |
| `drug_shape` | `text` | Y |  |
| `color_front` | `text` | Y |  |
| `color_back` | `text` | Y |  |
| `line_front` | `text` | Y |  |
| `line_back` | `text` | Y |  |
| `length_long` | `text` | Y |  |
| `length_short` | `text` | Y |  |
| `thickness` | `text` | Y |  |
| `dosage_form_name` | `text` | Y |  |
| `class_no` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `mark_front_desc` | `text` | Y |  |
| `mark_back_desc` | `text` | Y |  |
| `mark_front_img_url` | `text` | Y |  |
| `mark_back_img_url` | `text` | Y |  |
| `mark_front_code` | `text` | Y |  |
| `mark_back_code` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `image_regist_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |

#### `gold.v_drug_ingredients` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `role` | `character varying(10)` | Y |  |
| `raw_code` | `character varying(20)` | Y |  |
| `ingr_name` | `text` | Y |  |
| `display_order` | `smallint` | Y |  |

#### `gold.v_drug_main_ingrs` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `ingr_key` | `character varying(32)` | Y |  |
| `item_seq` | `character varying(20)` | Y |  |
| `total_amount_seq` | `character varying(20)` | Y |  |
| `material_seq` | `character varying(20)` | Y |  |
| `material_code` | `character varying(30)` | Y |  |
| `material_name` | `text` | Y |  |
| `quantity` | `text` | Y |  |
| `unit_name` | `character varying(50)` | Y |  |
| `main_ingr_eng` | `text` | Y |  |
| `active_content_note` | `text` | Y |  |

#### `gold.v_drug_master` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `item_name` | `text` | Y |  |
| `item_eng_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `entp_eng_name` | `text` | Y |  |
| `etc_otc_name` | `text` | Y |  |
| `cancel_status` | `character varying(20)` | Y |  |
| `is_active_permit` | `boolean` | Y |  |
| `permit_date` | `date` | Y |  |
| `cancel_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |
| `is_rare_drug` | `boolean` | Y |  |
| `appearance` | `text` | Y |  |
| `package_unit` | `text` | Y |  |
| `storage_method` | `text` | Y |  |
| `validity_period` | `text` | Y |  |
| `main_ingr_kor` | `text` | Y |  |
| `main_ingr_eng` | `text` | Y |  |
| `main_ingr_count` | `integer` | Y |  |
| `edi_code` | `character varying(9)` | Y |  |
| `pay_type` | `character varying(20)` | Y |  |
| `max_price` | `bigint` | Y |  |
| `price_apply_date` | `date` | Y |  |
| `hira_spec` | `character varying(50)` | Y |  |
| `hira_unit` | `character varying(30)` | Y |  |
| `subst_possible_type` | `character varying(30)` | Y |  |
| `edi_count` | `integer` | Y |  |
| `barcode_count` | `integer` | Y |  |
| `ingr_code` | `character varying` | Y |  |
| `ingr_base_code` | `text` | Y |  |
| `kfdc_class_no` | `text` | Y |  |
| `meft_div_no` | `text` | Y |  |
| `class_name` | `text` | Y |  |
| `route` | `character varying` | Y |  |
| `form_name` | `text` | Y |  |
| `hira_ingr_summary` | `text` | Y |  |
| `atc_code` | `character varying` | Y |  |
| `atc_lvl4` | `text` | Y |  |
| `atc_name` | `text` | Y |  |
| `item_image` | `text` | Y |  |
| `has_pill_ident` | `boolean` | Y |  |
| `drug_shape` | `text` | Y |  |
| `color_front` | `text` | Y |  |
| `color_back` | `text` | Y |  |
| `print_front` | `text` | Y |  |
| `print_back` | `text` | Y |  |
| `line_front` | `text` | Y |  |
| `line_back` | `text` | Y |  |
| `length_long` | `text` | Y |  |
| `length_short` | `text` | Y |  |
| `thickness` | `text` | Y |  |
| `has_easy_guide` | `boolean` | Y |  |
| `is_bioeq` | `boolean` | Y |  |
| `is_comp_drug` | `boolean` | Y |  |
| `consign_manufacturer` | `text` | Y |  |
| `permit_kind_name` | `character varying(50)` | Y |  |
| `product_category` | `character varying(50)` | Y |  |
| `industry_type` | `character varying(100)` | Y |  |
| `new_drug_class` | `character varying(100)` | Y |  |
| `narcotic_kind` | `character varying(100)` | Y |  |
| `is_narcotic` | `boolean` | Y |  |
| `is_new_drug` | `boolean` | Y |  |
| `is_imported` | `boolean` | Y |  |
| `has_pn_doc` | `boolean` | Y |  |
| `dur_rule_count` | `integer` | Y |  |
| `dur_type_codes` | `text[]` | Y |  |
| `dur_type_names` | `text[]` | Y |  |
| `has_dur_pregnancy` | `boolean` | Y |  |
| `has_dur_age` | `boolean` | Y |  |
| `has_dur_elderly` | `boolean` | Y |  |
| `has_dur_dosage` | `boolean` | Y |  |
| `has_dur_duration` | `boolean` | Y |  |
| `has_dur_efficacy_dup` | `boolean` | Y |  |
| `has_dur_split` | `boolean` | Y |  |
| `recall_count` | `integer` | Y |  |
| `has_active_recall` | `boolean` | Y |  |
| `latest_recall_date` | `date` | Y |  |
| `has_renal_info` | `boolean` | Y |  |
| `has_hepatic_info` | `boolean` | Y |  |
| `parsed_main_ingr_count` | `integer` | Y |  |
| `additive_count` | `integer` | Y |  |
| `dur_combo_count` | `integer` | Y |  |
| `disease_link_count` | `integer` | Y |  |
| `monograph_count` | `integer` | Y |  |
| `has_monograph` | `boolean` | Y |  |

#### `gold.v_drug_materials` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `seq_no` | `smallint` | Y |  |
| `total_qty` | `text` | Y |  |
| `ingr_name` | `text` | Y |  |
| `amount` | `character varying(100)` | Y |  |
| `unit` | `character varying(100)` | Y |  |
| `standard` | `character varying(100)` | Y |  |
| `ingr_info` | `text` | Y |  |

#### `gold.v_drug_monographs` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `display_order` | `smallint` | Y |  |
| `raw_ingr_norm` | `character varying(255)` | Y |  |
| `monograph_key` | `character varying(255)` | Y |  |
| `unii` | `character varying(20)` | Y |  |
| `rxcui` | `character varying(20)` | Y |  |
| `canonical_name` | `text` | Y |  |
| `synonyms` | `jsonb` | Y |  |
| `pharm_class_epc` | `jsonb` | Y |  |
| `pharm_class_moa` | `jsonb` | Y |  |
| `pharm_class_cs` | `jsonb` | Y |  |
| `fda_set_id` | `character varying(64)` | Y |  |
| `fda_effective_date` | `date` | Y |  |
| `fda_product_type` | `character varying(60)` | Y |  |
| `fda_brand_name` | `text` | Y |  |
| `fda_generic_name` | `text` | Y |  |
| `fda_route` | `jsonb` | Y |  |
| `is_single_ingredient_label` | `boolean` | Y |  |
| `section_score` | `smallint` | Y |  |
| `boxed_warning` | `text` | Y |  |
| `description` | `text` | Y |  |
| `indications_and_usage` | `text` | Y |  |
| `dosage_and_administration` | `text` | Y |  |
| `contraindications` | `text` | Y |  |
| `warnings_and_cautions` | `text` | Y |  |
| `adverse_reactions` | `text` | Y |  |
| `drug_interactions` | `text` | Y |  |
| `use_in_specific_populations` | `text` | Y |  |
| `pregnancy` | `text` | Y |  |
| `pediatric_use` | `text` | Y |  |
| `geriatric_use` | `text` | Y |  |
| `overdosage` | `text` | Y |  |
| `clinical_pharmacology` | `text` | Y |  |
| `mechanism_of_action` | `text` | Y |  |
| `pharmacodynamics` | `text` | Y |  |
| `pharmacokinetics` | `text` | Y |  |
| `nonclinical_toxicology` | `text` | Y |  |
| `clinical_studies` | `text` | Y |  |
| `recent_major_changes` | `text` | Y |  |
| `summary_kor` | `jsonb` | Y |  |
| `summary_model_name` | `character varying(64)` | Y |  |

#### `gold.v_drug_organ_dosing` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `doc_type` | `character varying(10)` | Y |  |
| `section_seq` | `smallint` | Y |  |
| `section_code` | `character varying(30)` | Y |  |
| `section_title` | `text` | Y |  |
| `has_renal_info` | `boolean` | Y |  |
| `renal_snippet` | `text` | Y |  |
| `has_hepatic_info` | `boolean` | Y |  |
| `hepatic_snippet` | `text` | Y |  |

#### `gold.v_drug_price_history` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `edi_code` | `character varying(9)` | Y |  |
| `apply_start_date` | `date` | Y |  |
| `pay_type` | `character varying(20)` | Y |  |
| `max_price` | `bigint` | Y |  |
| `spec` | `character varying(50)` | Y |  |
| `unit` | `character varying(30)` | Y |  |
| `etc_otc` | `character varying(20)` | Y |  |
| `subst_possible_type` | `character varying(30)` | Y |  |
| `prev_edi_code` | `character varying(20)` | Y |  |
| `next_edi_code` | `character varying(20)` | Y |  |
| `hira_item_name` | `text` | Y |  |
| `sell_expect_date` | `date` | Y |  |
| `low_price_ess_type` | `character varying(30)` | Y |  |
| `low_price_ess_add_price` | `bigint` | Y |  |

#### `gold.v_drug_recalls` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `recall_key` | `character varying(32)` | Y |  |
| `item_seq` | `character varying(20)` | Y |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `recall_reason` | `text` | Y |  |
| `lot_no` | `text` | Y |  |
| `manufacture_date_raw` | `character varying(50)` | Y |  |
| `shelf_life_raw` | `text` | Y |  |
| `package_unit` | `text` | Y |  |
| `command_date` | `date` | Y |  |
| `open_end_date` | `date` | Y |  |
| `is_active` | `boolean` | Y |  |
| `remark` | `text` | Y |  |

#### `gold.v_drug_sections` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `item_seq` | `character varying(20)` | Y |  |
| `doc_type` | `character varying(10)` | Y |  |
| `section_seq` | `smallint` | Y |  |
| `section_code` | `character varying(30)` | Y |  |
| `section_group` | `character varying(10)` | Y |  |
| `section_title` | `text` | Y |  |
| `content` | `text` | Y |  |
| `has_renal_info` | `boolean` | Y |  |
| `has_hepatic_info` | `boolean` | Y |  |

#### `gold.v_dur_combo_bidirectional` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `combo_key` | `character varying(32)` | Y |  |
| `base_ingr_code` | `character varying(20)` | Y |  |
| `base_ingr_kor_name` | `text` | Y |  |
| `base_ingr_eng_name` | `text` | Y |  |
| `base_origin_raw` | `text` | Y |  |
| `base_class` | `text` | Y |  |
| `target_ingr_code` | `character varying(20)` | Y |  |
| `target_ingr_kor_name` | `text` | Y |  |
| `target_ingr_eng_name` | `text` | Y |  |
| `target_origin_raw` | `text` | Y |  |
| `target_class` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `notice_date` | `date` | Y |  |
| `base_mix_type` | `text` | Y |  |
| `base_mix_ingr` | `text` | Y |  |
| `target_mix_type` | `text` | Y |  |
| `target_mix_ingr` | `text` | Y |  |

#### `gold.v_dur_rules_all` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `rule_key` | `character varying(32)` | Y |  |
| `dur_type` | `text` | Y |  |
| `item_seq` | `character varying(20)` | Y |  |
| `type_name` | `text` | Y |  |
| `ingr_code` | `text` | Y |  |
| `ingr_name` | `text` | Y |  |
| `ingr_eng_name` | `text` | Y |  |
| `mix_type` | `text` | Y |  |
| `mix_ingr` | `text` | Y |  |
| `main_ingr` | `text` | Y |  |
| `effect_group_name` | `text` | Y |  |
| `series_name` | `text` | Y |  |
| `prohibit_content` | `text` | Y |  |
| `remark` | `text` | Y |  |
| `permit_date` | `date` | Y |  |
| `notice_date` | `date` | Y |  |
| `change_date` | `date` | Y |  |

#### `gold.v_hira_dgamt_latest` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `edi_code` | `character varying(9)` | Y |  |
| `apply_start_date` | `date` | Y |  |
| `item_name` | `text` | Y |  |
| `entp_name` | `text` | Y |  |
| `ingr_code` | `character varying(20)` | Y |  |
| `meft_div_no` | `character varying(10)` | Y |  |
| `route` | `character varying(20)` | Y |  |
| `spec` | `character varying(50)` | Y |  |
| `unit` | `character varying(30)` | Y |  |
| `max_price` | `bigint` | Y |  |
| `pay_type` | `character varying(20)` | Y |  |
| `etc_otc` | `character varying(20)` | Y |  |
| `subst_possible_type` | `character varying(30)` | Y |  |
| `low_price_ess_type` | `character varying(30)` | Y |  |
| `low_price_ess_add_price` | `bigint` | Y |  |
| `opt_compound_type` | `character varying(50)` | Y |  |
| `prev_edi_code` | `character varying(20)` | Y |  |
| `next_edi_code` | `character varying(20)` | Y |  |
| `sell_expect_date` | `date` | Y |  |

#### `gold.v_kpis_latest_codes` (View, 건수: -)

| 컬럼 | 타입 | NULL | 기본값 |
| :--- | :--- | :---: | :--- |
| `kd_barcode` | `character varying(13)` | Y |  |
| `apply_start_date` | `date` | Y |  |
| `apply_end_date` | `date` | Y |  |
| `edi_code` | `character varying(9)` | Y |  |
| `item_seq` | `character varying(20)` | Y |  |
| `std_name` | `text` | Y |  |
| `transfer_start_date` | `date` | Y |  |
| `transfer_end_date` | `date` | Y |  |
| `pack_total_qty` | `integer` | Y |  |
| `max_price` | `bigint` | Y |  |
| `pay_type_code` | `character varying(2)` | Y |  |
| `is_safety_otc` | `boolean` | Y |  |
| `etc_otc_code` | `character varying(2)` | Y |  |
| `is_special_drug` | `boolean` | Y |  |
| `mfds_cancel_date` | `date` | Y |  |
| `serial_excl_code` | `character varying(2)` | Y |  |
| `serial_excl_reason_code` | `character varying(4)` | Y |  |
| `reader_type_code` | `character varying(2)` | Y |  |

---

## 3. 운영 갱신 파이프라인 요약

| 주기 | 명령어 | 범위 및 핵심 보완 |
| :--- | :--- | :--- |
| 일간 | `uv run yak sync daily` | 변경일자 2일 + 허가일자 최소 7일 조회, 변경 품목 주성분 단건 조회, 회수·폐기 전량, `core` 부분 재파싱, `gold` 무중단 갱신 |
| 주간 | `uv run yak sync weekly` | 허가목록 전량 + 목록↔상세 `List-Diff` 단건 보정(지연 신약·취소 드리프트·검증 후 Soft Delete) + 최근 30일 주성분 0건 백필 + 부가 4종 + DUR 8종 + 회수 |
| 월간 | `uv run yak sync monthly` | 심평원 약가(SCD2)·성분약효·ATC·상병 + KPIS CSV + 전체 상병 재매핑 + `gold` 무중단 갱신 |
| 해외 | `uv run yak sync external` | 신규 영문 주성분 RxNorm/OpenFDA 증분 수집 + `core.drug_monograph_links` 재구축 + `gold` 무중단 갱신 |
