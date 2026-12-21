# yak 데이터베이스 테이블 구조 가이드

<!-- SYNC:META:START -->
> **최종 동기화:** 2026-12-21 14:06:50 KST · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 검증 완료
> **구성 요약:** **4개 스키마(`ops` 2 · `src` 32 · `core` 8 · `gold` 36) — 총 78개 오브젝트(물리 테이블 42 + Materialized View 5 + 일반 뷰 31)**
<!-- SYNC:META:END -->

---

## 1. 4계층 Medallion 아키텍처

```mermaid
flowchart TD
    OPS["ops (2)<br/>etl_run_logs · etl_watermarks<br/>감사 로그 · 워터마크 · WAP 기준"]
    SRC["src (32)<br/>MFDS 24 · HIRA 6 · External 2<br/>SHA-256 Hash-Diff Upsert · Soft Delete · SCD2"]
    CORE["core (8)<br/>허가 XML 파싱 · 성분/분량 · KCD-8 Trie<br/>FDA/안전성서한/행정처분 브리지"]
    GOLD_MV["gold 마트 (5)<br/>Step 1: mv_drug_master · mv_drug_dur_combo · mv_drug_code_packages<br/>Step 2: mv_dur_ingr_drugs · mv_drug_flags"]
    GOLD_V["gold 서빙 뷰 (31)<br/>v_drug_* · v_disease_master · v_admin_* · v_safety_*"]
    API["FastAPI (yak_api 읽기 전용 Role)<br/>gold SELECT 한정 · statement_timeout 10s"]

    OPS -.->|실행 제어 · WAP 게이트| SRC
    SRC --> CORE
    SRC --> GOLD_MV
    CORE --> GOLD_MV
    GOLD_MV --> GOLD_V
    SRC --> GOLD_V
    CORE --> GOLD_V
    GOLD_V --> API
```

| 계층 | 오브젝트 수 | 역할 | 적재 · 갱신 정책 |
| --- | :---: | --- | --- |
| `ops` | 2 (Table) | ETL 실행 감사(`etl_run_logs`), 증분 워터마크·WAP 기준(`etl_watermarks`) | 파이프라인 컨텍스트(`yak.ops.etl_run`) 자동 기록 |
| `src` | 32 (Table) | 식약처·심평원·해외(RxNorm/openFDA) 원천 1:1 정형 저장 | SHA-256 `row_hash` 차등 Upsert(무변경 Zero-WAL), 일반 마스터 Soft Delete, `hira_dgamt` SCD Type 2 이력 누적 |
| `core` | 8 (Table) | 비정형 허가 XML 파싱, KCD-8 최장일치 Trie 상병 매핑, 안전성 서한·행정처분·FDA 모노그래프 브리지 | `pg_temp` 대조 Stale Pruning(변경 품목/전량 정합성 동기화) |
| `gold` | 36 (MV 5 · View 31) | 보조 정규화 뷰(5) + 5대 Materialized View + `yak_api` 읽기 전용 서빙 뷰(26) | `pg_try_advisory_lock` 하에 2단계 `CONCURRENTLY` 무중단 갱신 + Redis `yak:cache:ver` O(1) 무효화 |

### 스키마별 도메인 구성 요약

| 스키마 · 그룹 | 테이블 구성 | 주요 역할 |
| --- | --- | --- |
| `src` — **MFDS 허가 · 부가 (7)** | `mfds_drug_prmsn_list`, `mfds_drugs`, `mfds_drug_main_ingrs`, `mfds_drug_idents`, `mfds_drug_guides`, `mfds_drug_bioeq`, `mfds_drug_comp` | 허가 원문(EE/UD/NB/PN XML), 공식 주성분, 낱알식별, e약은요, 생동성·대조약 |
| `src` — **MFDS DUR (9)** | `mfds_dur_age`, `mfds_dur_pregnancy`, `mfds_dur_elderly`, `mfds_dur_dosage`, `mfds_dur_duration`, `mfds_dur_efficacy_dup`, `mfds_dur_split`, `mfds_dur_ingr_combo`, `mfds_dur_ingr_rules` | 품목 7대 DUR 규칙 + 성분 병용금기 + 성분 6종 정량 기준(임부등급·1일최대용량·최대투여기간·연령기준) |
| `src` — **MFDS 안전 · 규제 · 특허 · 묶음 (8)** | `mfds_drug_recalls`, `mfds_supply_shortages`, `mfds_admin_dispositions`, `mfds_safety_letters`, `mfds_drug_bundles`, `mfds_drug_patents`, `mfds_drug_domestic_patents`, `mfds_drug_revaluations` | 회수·공급부족·행정처분·안전성 서한, 위수탁 묶음의약품(CMO), 특허 존속만료, 재평가 |
| `src` — **HIRA 심평원 (6)** | `hira_std_code_master`, `hira_dgamt`, `hira_ingr_master`, `hira_atc_master`, `hira_disease_master`, `hira_supply_report_targets` | 표준바코드(KD)↔보험코드(EDI) 공식 브리지, 약가 SCD2, 주성분·약효, ATC, KCD-8, 공급중단 보고대상 |
| `src` — **해외 비독점 (2)** | `ext_ingr_global_map`, `ext_ingr_monographs` | 국내 영문 성분 ↔ NIH RxNorm/UNII 매핑 + FDA openFDA 19섹션 모노그래프 |
| `core` — **파생 · 브리지 (8)** | `drug_sections`, `drug_ingredients`, `drug_materials`, `drug_disease_links`, `drug_monograph_links`, `drug_safety_letter_links`, `drug_admin_disposition_links`, `ingr_monograph_summaries` | 허가 문단/신·간장애 스니펫, 성분·첨가제·분량 분리, KCD-8/FDA/서한/행정처분 매핑 (국문 요약은 확장 예정) |

---

## 2. 이기종 조인 키 허브 (Join Chain)

국내외 공공 데이터는 기관마다 고유 식별자가 다르므로 `item_seq`를 최상위 허브로 삼아 6개 키 체인을 정형화합니다.

```mermaid
flowchart LR
    ITEM["item_seq<br/>식약처 9자리 품목기준코드"]
    STD["hira_std_code_master<br/>kd_barcode(13) · edi_code(9)"]
    DGAMT["hira_dgamt (SCD2)<br/>edi_code · prev_edi_code"]
    INGR["ingr_code (9)<br/>hira_ingr_master · ATC"]
    DUR["Dxxxxxx / Mxxxxxx<br/>DUR 성분 · 원료코드"]
    KCD["disease_code<br/>KCD-8 상병코드"]
    FDA["monograph_key<br/>UNII / RxNorm"]
    BIZ["biz_reg_no / entp_no<br/>법인 통합 제약사 키"]

    ITEM <--> STD
    STD <--> DGAMT
    DGAMT <--> INGR
    ITEM <--> DUR
    ITEM <--> KCD
    ITEM <--> FDA
    ITEM <--> BIZ
```

---

## 3. 서빙 최적화 · 5대 마트 설계 원칙

### 5대 Materialized View 역할 및 2단계 갱신 순서

| 단계 | Materialized View | 행 단위 | 핵심 역할 및 주요 인덱스 전략 |
| :---: | --- | --- | --- |
| **Step 1** | `gold.mv_drug_master` | 1행 = 1품목 (`item_seq`) | 허가·업체(`entp_no`, `biz_reg_no`)·자료보호·대표 약가·ATC·제형·이미지·DUR 요약 통합. PK/EDI/성분/ATC/날짜(`permit_date`, `cancel_date`, `change_date`, `price_apply_date`, `data_protect_end_date`)/`BTRIM(entp_name)` B-tree + 10종 `GIN(gin_trgm_ops)` 트라이그램 인덱스 |
| **Step 1** | `gold.mv_drug_dur_combo` | 1행 = 품목×병용금기 성분 쌍 | 단일/복합제 교차 오염을 차단한 양방향 전개(`remark` 우선). `item_seq`, `base_ingr_code`, `target_ingr_code` B-tree |
| **Step 1** | `gold.mv_drug_code_packages` | 1행 = 1표준바코드 (`kd_barcode`) | 포장 단위 바코드·보험코드·최신 약가·안전상비약 결합. `kd_barcode`(PK), `item_seq`, `edi_code` B-tree |
| **Step 2** | `gold.mv_dur_ingr_drugs` | 1행 = DUR성분×정상품목 | 다제 DUR 점검 및 병용금기 상대 의약품 고속 역매핑(`mv_drug_dur_combo` 의존) |
| **Step 2** | `gold.mv_drug_flags` | 1행 = 1품목 (`item_seq`) | 1:N 하위 보유 건수·임상 플래그 및 **식약처 주의 첨가제 8종(`caution_additive_codes`)** 사전 집계 — 조회 시 조인 팬아웃 원천 차단 |

### 핵심 설계 및 쿼리 최적화 규칙

1. **팬아웃 차단 & 1:1 보장:** 1:N 하위 건수·플래그·주의 첨가제 배열은 `gold.mv_drug_flags`에 사전 집계하고, 상세 1:1 결합(`v_drug_detail`)은 `LATERAL ... LIMIT 1` 또는 `DISTINCT ON`으로 행 증폭을 방지합니다.
2. **안심 대체조제 · 묶음 리스크 직결:** `gold.v_drug_alternatives`와 `gold.v_drug_bundles`는 `gold.mv_drug_flags`와 결합되어 활성 회수·최근 1년 공급부족·대체조제 구분·첨가제 등재 건수 및 주의 첨가제 배열을 즉시 필터링합니다.
3. **약가 이력 인덱스 푸시다운:** `gold.v_drug_price_history`는 `NOT MATERIALIZED` CTE + `CROSS JOIN LATERAL` 구조로 `WHERE item_seq = :seq` 조건을 원천 인덱스로 즉시 푸시다운합니다.
4. **Phase 2 집계·변동 쿼리 마트 승격:** 제약사·CMO 집계(`/companies/*`) 및 독점권·변동 현황(`/updates/*`)이 1GB 원문 테이블 조인 뷰(`v_drug_detail`)를 풀스캔하지 않도록 `entp_no`, `biz_reg_no`, `data_protect_start_date`, `data_protect_end_date`를 `gold.mv_drug_master`에 승격하고 날짜·업체명 B-tree 인덱스를 구성합니다.
5. **보안 격리 (`yak_api` Role):** FastAPI는 `ops`/`src`/`core` 접근 권한이 전면 회수된 `yak_api` 계정으로 `gold` 스키마 `SELECT`만 수행하며, 계정 레벨에서 `default_transaction_read_only = on` 및 `statement_timeout = '10s'`를 강제합니다.
6. **무중단 2단계 마트 갱신:** PostgreSQL Advisory Lock(`pg_try_advisory_lock`) 하에 Step 1 완료 후 Step 2를 `REFRESH MATERIALIZED VIEW CONCURRENTLY`로 순차 실행하고 Redis `yak:cache:ver`를 `INCR`합니다.

---

<!-- SYNC:GOLD_DEPS:START -->
## 4. `gold` 계층 실DB 의존성 매트릭스 (`pg_depend` 자동 추출 · 36개 오브젝트)

| 대상 오브젝트 (`gold.*`) | 유형 | 직접 참조 원천 (`pg_depend`) |
| --- | --- | --- |
| `gold.mv_drug_code_packages` | MATVIEW | `gold.v_hira_dgamt_latest`, `gold.v_hira_std_latest_codes` |
| `gold.mv_drug_dur_combo` | MATVIEW | `gold.v_dur_combo_bidirectional`, `src.mfds_drug_main_ingrs`, `src.mfds_drugs` |
| `gold.mv_drug_flags` | MATVIEW | `core.drug_admin_disposition_links`, `core.drug_disease_links`, `core.drug_ingredients`, `core.drug_monograph_links`, `core.drug_safety_letter_links`, `core.drug_sections`, `gold.mv_drug_dur_combo`, `src.hira_std_code_master`, `src.hira_supply_report_targets`, `src.mfds_admin_dispositions`, `src.mfds_drug_bundles`, `src.mfds_drug_domestic_patents`, `src.mfds_drug_patents`, `src.mfds_drug_recalls`, `src.mfds_drug_revaluations`, `src.mfds_drugs`, `src.mfds_safety_letters`, `src.mfds_supply_shortages` |
| `gold.mv_drug_master` | MATVIEW | `gold.v_dur_rules_all`, `gold.v_hira_dgamt_latest`, `gold.v_hira_std_latest_codes`, `src.hira_atc_master`, `src.hira_ingr_master`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_guides`, `src.mfds_drug_idents`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs` |
| `gold.mv_dur_ingr_drugs` | MATVIEW | `gold.mv_drug_dur_combo` |
| `gold.v_admin_dispositions` | VIEW | `core.drug_admin_disposition_links`, `src.mfds_admin_dispositions`, `src.mfds_drugs` |
| `gold.v_disease_master` | VIEW | `src.hira_disease_master` |
| `gold.v_drug_admin_dispositions` | VIEW | `core.drug_admin_disposition_links`, `src.mfds_admin_dispositions` |
| `gold.v_drug_alternatives` | VIEW | `gold.mv_drug_flags`, `gold.mv_drug_master`, `src.mfds_drug_bundles` |
| `gold.v_drug_bundles` | VIEW | `gold.mv_drug_flags`, `gold.mv_drug_master`, `src.mfds_drug_bundles` |
| `gold.v_drug_code_packages` | VIEW | `gold.mv_drug_code_packages` |
| `gold.v_drug_detail` | VIEW | `gold.v_drug_master`, `gold.v_hira_dgamt_latest`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs` |
| `gold.v_drug_diseases` | VIEW | `core.drug_disease_links`, `src.hira_disease_master` |
| `gold.v_drug_dur_combo` | VIEW | `gold.mv_drug_dur_combo` |
| `gold.v_drug_dur_combo_drugs` | VIEW | `gold.mv_drug_dur_combo`, `gold.mv_drug_master`, `gold.mv_dur_ingr_drugs` |
| `gold.v_drug_dur_details` | VIEW | `gold.v_dur_rules_all`, `src.mfds_dur_ingr_rules` |
| `gold.v_drug_easy_guide` | VIEW | `src.mfds_drug_guides` |
| `gold.v_drug_ident` | VIEW | `src.mfds_drug_idents` |
| `gold.v_drug_ingredients` | VIEW | `core.drug_ingredients` |
| `gold.v_drug_main_ingrs` | VIEW | `src.mfds_drug_main_ingrs`, `src.mfds_drugs` |
| `gold.v_drug_master` | VIEW | `gold.mv_drug_flags`, `gold.mv_drug_master` |
| `gold.v_drug_materials` | VIEW | `core.drug_materials` |
| `gold.v_drug_monographs` | VIEW | `core.drug_monograph_links`, `core.ingr_monograph_summaries`, `src.ext_ingr_monographs` |
| `gold.v_drug_organ_dosing` | VIEW | `core.drug_sections` |
| `gold.v_drug_patents` | VIEW | `src.mfds_drug_domestic_patents`, `src.mfds_drug_patents` |
| `gold.v_drug_price_history` | VIEW | `src.hira_dgamt`, `src.hira_std_code_master`, `src.mfds_drugs` |
| `gold.v_drug_recalls` | VIEW | `src.mfds_drug_recalls` |
| `gold.v_drug_revaluations` | VIEW | `src.mfds_drug_revaluations` |
| `gold.v_drug_safety_letters` | VIEW | `core.drug_safety_letter_links`, `src.mfds_safety_letters` |
| `gold.v_drug_sections` | VIEW | `core.drug_sections` |
| `gold.v_drug_supply_shortages` | VIEW | `gold.v_drug_master`, `src.mfds_supply_shortages` |
| `gold.v_dur_combo_bidirectional` | VIEW | `src.mfds_dur_ingr_combo` |
| `gold.v_dur_rules_all` | VIEW | `src.mfds_dur_age`, `src.mfds_dur_dosage`, `src.mfds_dur_duration`, `src.mfds_dur_efficacy_dup`, `src.mfds_dur_elderly`, `src.mfds_dur_pregnancy`, `src.mfds_dur_split` |
| `gold.v_hira_dgamt_latest` | VIEW | `src.hira_dgamt` |
| `gold.v_hira_std_latest_codes` | VIEW | `src.hira_std_code_master` |
| `gold.v_safety_letters` | VIEW | `src.mfds_safety_letters` |
<!-- SYNC:GOLD_DEPS:END -->
