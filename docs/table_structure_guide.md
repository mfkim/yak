# yak 데이터베이스 테이블 구조 완벽 가이드

> **최종 동기화:** 2026-12-14 14:02:31 KST · PostgreSQL 18 실DB 카탈로그(`pg_catalog` · `pg_depend`) 검증 완료
> **한 줄 요약:** PostgreSQL 18 기반, **4개 스키마(`ops` · `src` · `core` · `gold`)** 아래 **물리 테이블 35개 · Materialized View 5개 · 일반 뷰 26개(보조 4 + 서빙 22) — 총 66개 오브젝트**로 구성됩니다.
> **설계 원칙:** 식당에 비유하면 `ops`는 **운영 일지**, `src`는 **식재료 창고**, `core`는 **손질된 재료**, `gold`는 **손님(FastAPI)에게 바로 나가는 완성 요리**입니다. 백엔드 API(`yak_api`)는 오직 `gold` 스키마의 서빙 뷰 21개만 읽기 전용으로 조회합니다.

---

## 1. 전체 4계층 아키텍처

```mermaid
flowchart LR
    subgraph EXT["외부 데이터 원천 (26종)"]
        A1["식약처 MFDS (16종)<br/>허가 · 낱알 · DUR · 회수"]
        A2["의약품안전나라 nedrug (3종)<br/>원문 HTML 표 · 생산실적 · 변경이력 · RMP"]
        A3["심평원 · KPIS (5종)<br/>바코드 · 약가 · 성분 · ATC · 상병"]
        A4["해외 RxNorm · OpenFDA (2종)<br/>임상 모노그래프 19섹션"]
    end

    subgraph DB["PostgreSQL 18 (yak · 66개 오브젝트)"]
        OPS["ops (2종)<br/>실행 로그 · 워터마크<br/>오삭제 방지 가드"]
        SRC["src (26종)<br/>원천 정형 적재<br/>row_hash · Soft Delete"]
        CORE["core (6종)<br/>원문 파싱 · 상병/FDA 매핑<br/>Stale Pruning"]
        GOLD["gold (30종)<br/>보조 뷰 4 → 마트(MV) 5<br/>→ 서빙 뷰 21"]
    end

    API["FastAPI 백엔드 (yak_api)<br/>gold.v_* 22개 뷰 · 28개 v1 API"]

    A1 & A2 & A3 & A4 --> SRC
    OPS -. "감사 · 증분 기준일" .-> SRC
    OPS -. "감사 · 증분 기준일" .-> CORE
    SRC --> CORE
    SRC --> GOLD
    CORE --> GOLD
    GOLD --> API
```

| 스키마 | 오브젝트 수 | 역할 | 핵심 동작 방식 |
| --- | --- | --- | --- |
| `ops` | 테이블 2 | 파이프라인 제어 · 감사 | 모든 배치의 실행 이력, 증분 기준일(워터마크), WAP 급감 가드 관리 |
| `src` | 테이블 26 | 원천 데이터 정형 보관 | `row_hash`(SHA-256)로 바뀐 행만 수정, 사라진 행은 물리 삭제 대신 `is_deleted=TRUE` 처리 |
| `core` | 테이블 6 | 비정형 텍스트 분해 · 외부 매핑 | 긴 허가 원문을 문단·성분·분량 표로 쪼개고, KCD 상병·FDA 모노그래프와 연결 |
| `gold` | 보조 4 + 마트 5 + 서빙 22 | FastAPI 전용 고속 서빙 | 무거운 조인·검색·생산실적 랭킹을 마트 5개에 사전 계산해 두고, 화면별 서빙 뷰 22개로 제공 |

---

## 2. 4개 기관을 하나로 엮는 5대 조인 키

한국 의약품 공공데이터는 기관마다 쓰는 코드가 달라 바로 조인되지 않습니다. 이 문제를 해결하는 연결고리가 아래 5개 키입니다.

```mermaid
flowchart TB
    K1["① item_seq (식약처 품목기준코드)<br/>예: 200410090<br/>식약처 16종 + 안전나라 3종 + core 5종의 중심 허브"]
    K2["② kd_barcode ↔ edi_code (KPIS 표준코드)<br/>식약처(item_seq)와 심평원(edi_code)을 잇는 유일한 다리"]
    K3["③ edi_code (심평원 보험코드 9자리)<br/>예: 073400340<br/>약가(hira_dgamt) · WHO ATC(hira_atc_master)"]
    K4["④ ingr_code / M코드 / D코드<br/>심평원 주성분(111501ATB) · 원료(Mxxxxxx) · DUR 성분(Dxxxxxx)"]
    K5["⑤ disease_code / monograph_key<br/>KCD-8 상병코드 · FDA 모노그래프(UNII/RxCUI)"]

    K1 -- "1:N (포장별 바코드)" --> K2
    K2 -- "N:1 (대표 보험코드)" --> K3
    K3 -- "N:1 (주성분 매핑)" --> K4
    K1 -- "원료코드(M) ↔ DUR성분(D)" --> K4
    K1 -- "효능 텍스트 매칭 · 영문성분 매핑" --> K5
```

- **왜 `kpis_standard_codes`가 필수인가?** 식약처는 `item_seq`만 알고 심평원은 `edi_code`만 압니다. 두 코드를 연결해 주는 공식 브리지가 `kpis_standard_codes`입니다.
- **왜 병용금기(`mfds_dur_ingr_combo`)만 별도 마트가 필요한가?** 다른 DUR 7종은 품목코드(`item_seq`)가 바로 들어있지만, 병용금기는 성분코드(`Dxxxxxx`) 쌍으로만 제공됩니다. 품목의 원료코드(`[Mxxxxxx]`)를 중간 다리로 써서 품목에 역매핑하고, 단일제·복합제 교차오염까지 미리 걸러 `gold.mv_drug_dur_combo`에 저장합니다.
- **왜 의약품안전나라(`nedrug_*` 3종)를 분리 적재하는가?** 식약처 Open API XML은 복잡한 `<table>` 구조가 평문화되고 연도별 생산실적·RMP·문서별 변경이력이 빠져 있습니다. `item_seq` 1:1/1:N으로 별도 정규화해 `nh3` 살균 HTML 원문(`v_drug_nedrug_docs`), 생산실적 랭킹(`mv_drug_master.prod_rank_score`), RMP/변경이력 플래그(`mv_drug_flags`)로 연결합니다.

---

## 3. 실전 예시: '리피토정 10mg' · '게보린정'이 테이블을 타고 흐르는 과정

```mermaid
flowchart TD
    M["src.mfds_drugs<br/>item_seq: 200410090<br/>리피토정10밀리그램 / 전문의약품"]

    KP["src.kpis_standard_codes<br/>200410090 → edi_code: 073400340"]
    DG["src.hira_dgamt<br/>073400340 → 급여 · 638원<br/>ingr_code: 111501ATB"]
    IG["src.hira_ingr_master<br/>111501ATB → 앞4자리 1115"]
    ATC["src.hira_atc_master<br/>073400340 → C10AA05"]
    ND["src.nedrug_* (3종)<br/>표 보존 HTML · RMP · 생산실적 · 변경이력"]

    C1["core.drug_sections<br/>신장애 · 간장애 문단 발췌"]
    C2["core.drug_disease_links<br/>KCD 상병 14건 연결"]
    C3["core.drug_monograph_links<br/>FDA 모노그래프 1건 연결"]

    G1["gold.mv_drug_master + mv_drug_flags<br/>품목 1행으로 사전 합체<br/>(약가 · 생산실적 랭킹 · DUR 2+6건 · RMP)"]
    G2["gold.v_drug_detail / v_drug_nedrug_docs / v_drug_production / v_drug_change_history<br/>FastAPI 28개 v1 엔드포인트에서 밀리초 단위 응답"]

    M --> KP --> DG --> IG
    KP --> ATC
    M --> ND
    M --> C1 & C2 & C3
    M & DG & IG & ATC & ND & C1 & C2 & C3 --> G1 --> G2
```

| 단계 | 거치는 테이블 | 실측 적재 데이터 (`200410090` 리피토정10mg / `197900277` 게보린정) | 최종 화면 활용 |
| --- | --- | --- | --- |
| 1. 허가 원천 | `src.mfds_drugs`, `mfds_drug_prmsn_list`, `mfds_drug_idents` | 리피토정10mg: 전문의약품, 비아트리스코리아(주), 낱알 이미지·각인 | 기본 헤더 · 낱알 사진 |
| 2. 코드·약가 | `src.kpis_standard_codes` → `src.hira_dgamt` | 대표 보험코드 `073400340`, 급여 / 638원 | 보험코드 · 약가 탭 · 약가 이력 |
| 3. 성분·대체약 | `src.hira_ingr_master`, `src.hira_atc_master` | 심평원 주성분 `111501ATB`(앞 4자리 `1115`), ATC `C10AA05` | 동일성분·동일약효 4단계 대체약 비교 |
| 4. 안전나라 보강 | `src.nedrug_item_enrichment`, `nedrug_production_records`, `nedrug_change_history` | 게보린정(`197900277`): 2025년 17,709,180천원, HTML 표 보유(`TRUE`), 변경이력 28건 | 표 보존 허가원문 · 생산실적 추이 · 변경이력 · 검색 랭킹 |
| 5. DUR 안전 | `src.mfds_dur_*` (7종) + `mv_drug_dur_combo` | 리피토정: 품목 DUR 2건 + 병용금기 6개 성분 | 안전성 경고 배지 · 병용금기 품목 조회 |
| 6. 파생 가공 | `core.drug_sections`, `drug_disease_links`, `drug_monograph_links` | 리피토정: KCD 상병 14건, OpenFDA 모노그래프 1건 | 신/간장애 카드 · 질환 역검색 · FDA 전문정보 |

---

## 4. 전체 테이블 · 뷰 상세 사전 (총 66개 오브젝트)

### 4-1. `ops` 스키마 — 파이프라인 감사 · 제어 (2개 테이블)

| 테이블명 (`ops.*`) | 적재 건수 | PK | 담는 내용 및 역할 |
| --- | ---: | --- | --- |
| `etl_run_logs` | 129 | `run_id` | 모든 배치 실행 이력. 시작/종료 시각, 성공 여부, API 전체 건수, `ins/upd/unchg/del` 건수, 브론즈 파일 경로, 에러 메시지 기록 |
| `etl_watermarks` | 26 | `source_name` | 원천별 마지막 성공 실행 ID, 증분 기준일(`last_watermark`), 직전 건수(`last_api_total`) 저장. WAP 급감 가드 비교 기준 |

---

### 4-2. `src` 스키마 — 원천 정형 계층 (26개 테이블)

> **공통 감사 컬럼:** 모든 `src` 테이블은 `row_hash`(변경 감지용 SHA-256), `first_seen_at`, `loaded_at`, `updated_at`, `is_deleted`, `deleted_at`을 가집니다. (단, `hira_dgamt`는 과거 약가 이력을 보존하는 SCD Type 2 구조라 Soft Delete를 쓰지 않습니다.)

#### ① 식약처 허가 · 부가 · 안전 회수 (8개 테이블)

| 테이블명 (`src.*`) | 적재 건수 | PK / 조인 키 | 담는 내용 및 역할 |
| --- | ---: | --- | --- |
| `mfds_drugs` | 42,670 | `item_seq` | 전체 DB의 중심 허브. 품목명·업체·허가/취소일·성상·저장·유효기간·마약/신약 구분·효능(`ee`)/용법(`ud`)/주의(`nb`)/전문가(`pn`) 원문 및 문서 URL |
| `mfds_drug_prmsn_list` | 42,670 | `item_seq` | 경량 허가 목록. 전문/일반 구분(`etc_otc_name`), 약효분류(`product_type`), 큰 이미지 URL, 취소상태. 주간 `List-Diff` 대조 기준표 |
| `mfds_drug_main_ingrs` | 125,189 | `ingr_key` / `item_seq` | 식약처 공식 1:N 주성분 상세. 원료코드(`material_code`, `Mxxxxxx`), 성분명, 함량, 단위, 영문 주성분 |
| `mfds_drug_idents` | 25,534 | `item_seq` | 낱알식별 정보. 정제 이미지 URL, 모양, 앞/뒤 색상·각인·분할선, 장축·단축·두께, 마크 |
| `mfds_drug_guides` | 4,739 | `item_seq` | e약은요. 일반 환자용 쉬운 복약안내 7개 항목(효능·용법·경고·주의·상호작용·부작용·보관) |
| `mfds_drug_bioeq` | 12,053 | `item_seq` / `item_seq` | 생물학적동등성(생동성) 인정 품목 및 공고일 (`is_bioeq` 배지 원천) |
| `mfds_drug_comp` | 3,345 | `item_seq` / `item_seq` | 식약처 지정 대조약 구분 및 공고일 (`is_comp_drug` 배지 원천) |
| `mfds_drug_recalls` | 954 | `recall_key` / `item_seq` | 위해의약품 회수·판매중지 명령 이력, 제조번호(`lot_no`), 사유, 명령일/공개종료일 |

#### ② 의약품안전나라(`nedrug`) 보강 · 생산실적 · 변경이력 (3개 테이블)

| 테이블명 (`src.*`) | 적재 건수 | PK / 조인 키 | 담는 내용 및 역할 |
| --- | ---: | --- | --- |
| `nedrug_item_enrichment` | 41,155 | `item_seq` | 품목별 `nh3` 살균 허가원문 HTML(`ee_html`·`ud_html`·`nb_html`, 표 보존), RMP 대상/요약, 단위총중량·세부포장, e약은요 동영상/첨부문서 PDF URL, `cache_update_ts` 증분 스킵 키 |
| `nedrug_production_records` | 148,441 | `(item_seq, prod_year)` | 연도별 완제의약품 생산실적 금액(단위: 천원). 검색 정확도(`relevance`)·대체약 랭킹 가중치(`prod_rank_score`) 및 연도별 추이 차트 원천 |
| `nedrug_change_history` | 259,377 | `change_key` / `item_seq` | 품목별·문서구분(`ALL`/`EE`/`UD`/`NB`) 허가 변경일자·유형·요약·원문 링크 타임라인 |

#### ③ 식약처 DUR 안전성 (8개 테이블)

| 테이블명 (`src.*`) | 적재 건수 | 매핑 단위 | 담는 내용 및 역할 |
| --- | ---: | --- | --- |
| `mfds_dur_age` | 2,769 | `item_seq` | 특정연령대 금기 (소아 등) |
| `mfds_dur_pregnancy` | 15,787 | `item_seq` | 임부 금기 (1등급/2등급) |
| `mfds_dur_elderly` | 2,299 | `item_seq` | 노인 주의 |
| `mfds_dur_dosage` | 6,394 | `item_seq` | 1일 최대 용량 주의 |
| `mfds_dur_duration` | 461 | `item_seq` | 최대 투여기간 주의 |
| `mfds_dur_efficacy_dup` | 7,092 | `item_seq` | 효능군 중복 주의 (`effect_group_name`, `series_name` 포함) |
| `mfds_dur_split` | 2,193 | `item_seq` | 분할 투여 주의 (서방정·장용정 등 쪼개 먹으면 안 되는 약) |
| `mfds_dur_ingr_combo` | 1,838 | `combo_key` (성분 단위) | 병용금기 성분 쌍(`Dxxxxxx` ↔ `Dxxxxxx`). `origin_raw`의 `[Mxxxxxx]`와 단일/복합 조건으로 `gold.mv_drug_dur_combo`에서 품목에 역매핑 |

#### ④ 심평원 · KPIS 약가 · 코드 · 상병 (5개 테이블)

| 테이블명 (`src.*`) | 적재 건수 | PK / 조인 키 | 담는 내용 및 역할 |
| --- | ---: | --- | --- |
| `kpis_standard_codes` | 513,841 | `(kd_barcode, apply_start_date)` / `item_seq`, `edi_code` | 식약처(`item_seq`) ↔ 심평원(`edi_code`) 브리지. 포장단위, KD 바코드, 적용시작/종료일, 안전상비약·특수약품 구분 |
| `hira_dgamt` | 94,433 | `(edi_code, apply_start_date)` | SCD Type 2 약가 이력. 급여구분(`급여`/`비급여`/`삭제` 등), 상한가(`max_price`), 규격·단위, 심평원 주성분코드(`ingr_code`), 대체조제 가능 여부, 변경전후 EDI |
| `hira_ingr_master` | 60,901 | `(ingr_code, ingr_name, quantity_text, unit_name)` / `ingr_code` | 심평원 주성분 9자리 마스터. 앞 4자리(`ingr_base_code` 자동 생성), 약효분류명, 투여경로, 제형. 대체약 1·2단계의 근거 |
| `hira_atc_master` | 21,967 | `(edi_code, atc_code)` | 보험코드별 WHO ATC 7자리 분류 코드 및 약효군명. 대체약 3·4단계의 근거 |
| `hira_disease_master` | 44,846 | `disease_code` | KCD-8 한국표준질병사인분류 사전(한글명·영문명·완전코드·주상병·법정감염병 구분) |

#### ⑤ 해외 임상 모노그래프 (2개 테이블)

| 테이블명 (`src.*`) | 적재 건수 | PK / 조인 키 | 담는 내용 및 역할 |
| --- | ---: | --- | --- |
| `ext_ingr_global_map` | 3,872 | `raw_ingr_norm` | 국내 영문 주성분 → RxNorm(`rxcui`) / FDA(`unii`) 매핑 캐시 및 실패 상태. 재실행 시 기처리 성분 API 중복 호출 방지 |
| `ext_ingr_monographs` | 1,248 | `monograph_key` | OpenFDA 공식 라벨 원문 19개 임상 섹션(블랙박스 경고·작용기전·약동학·약력학·임상시험·특수집단 등) |
| `ext_atc_classes` | 5,330 | `atc_code` | WHO ATC 계층 분류 사전 (Level 1~4: NIH NLM RxClass, Level 5 보강: Wikidata CC0 1.0) |

---

### 4-3. `core` 스키마 — 파생 가공 · 매핑 계층 (6개 테이블)

> **Stale Pruning:** 허가 변경으로 원문에서 빠진 문단·성분·상병만 `pg_temp` 임시 테이블과 대조해 정밀 삭제하고, 바뀐 행만 갱신합니다.

| 테이블명 (`core.*`) | 적재 건수 | 원천 → 가공 방식 | 서비스 활용처 |
| --- | ---: | --- | --- |
| `drug_sections` | 458,787 | `mfds_drugs`의 `ee/ud/nb/pn` 텍스트를 문단 단위로 분해 + 신장애·간장애 키워드 및 발췌문 추출 | 상세 페이지 효능·용법·주의 탭, [+α] 신·간장애 투여 주의 발췌 |
| `drug_ingredients` | 391,539 | `main_ingr_kor`·`additives_raw`를 분해해 역할(`MAIN`/`ADDITIVE`)·원료코드·순서 정규화 | 주성분/첨가제 칩 UI, 특정 첨가제(유당·타르색소 등) 제외 검색 |
| `drug_materials` | 94,069 | `material_raw`의 `총량 / 성분명 / 분량 / 단위 / 규격` 반정형 문자열을 행 단위 표로 분해 | 상세 페이지 원료약품 및 분량 테이블 |
| `drug_disease_links` | 170,592 | `hira_disease_master` 최장일치 Trie로 효능(`ee_doc_text`) 스캔 (세균명·범용 궤양 오매칭 차단 적용) | [+α] 질환명·KCD 코드로 치료약 역검색 |
| `drug_monograph_links` | 46,926 | 국내 품목의 영문 주성분을 `ext_ingr_global_map` 경유로 `ext_ingr_monographs`에 1:N 연결 | [+α] 품목별 해외 FDA 전문 모노그래프 조회 |
| `ingr_monograph_summaries` | 0 | `ext_ingr_monographs`를 추후 LLM으로 국문 JSON 요약(`summary_kor`) 캐싱 | 해외 모노그래프 한국어 요약 카드 (0건이어도 `LEFT JOIN`으로 정상 동작) |

---

### 4-4. `gold` 스키마 — 고속 서빙 계층 (보조 4 + 마트 5 + 서빙 22 = 31개)

```mermaid
flowchart LR
    subgraph H["① 보조 뷰 (4종)"]
        H1["v_kpis_latest_codes"]
        H2["v_hira_dgamt_latest"]
        H3["v_dur_rules_all"]
        H4["v_dur_combo_bidirectional"]
    end

    subgraph MV1["② 마트 Step 1 (독립 갱신)"]
        M1["mv_drug_master (42,670)<br/>허가·약가·DUR·생산실적 랭킹<br/>인덱스 21개"]
        M2["mv_drug_dur_combo (280,827)<br/>병용금기 교차오염 차단"]
        M5["mv_drug_code_packages (330,813)<br/>포장 바코드·EDI·약가 사전 조인"]
    end

    subgraph MV2["③ 마트 Step 2 (의존 갱신)"]
        M3["mv_dur_ingr_drugs (15,674)<br/>성분→품목 역인덱스"]
        M4["mv_drug_flags (42,670)<br/>배지·카운트·RMP·안전나라 집계"]
    end

    subgraph SV["④ FastAPI 서빙 뷰 (21종)"]
        S1["검색·상세 (4종)"]
        S2["성분·문서·안전 (7종)"]
        S3["약가·포장·생산·이력·대체약 (5종)"]
        S4["DUR 안전성 (3종)"]
        S5["상병·FDA 확장 (2종)"]
    end

    H1 & H2 & H3 --> M1
    H1 & H2 --> M5
    H4 --> M2
    M2 --> M3 & M4
    M1 & M4 --> S1
    M1 & M5 --> S3
    M2 & M3 --> S4
    M1 --> S2 & S5
```

#### ① 보조 뷰 (4종 — 마트와 서빙 뷰가 가져다 쓰는 내부 재료)

| 뷰명 (`gold.*`) | 역할 |
| --- | --- |
| `v_kpis_latest_codes` | KPIS 바코드 이력에서 `kd_barcode`별 최신 적용분 1건만 추출 |
| `v_hira_dgamt_latest` | 심평원 약가 이력에서 `edi_code`별 최신 급여·약가 1건만 추출 (`급여 > 보훈급여 > 비급여 > 삭제` 우선) |
| `v_dur_rules_all` | 품목 단위 DUR 7개 테이블을 표준 컬럼으로 `UNION ALL` 통합 |
| `v_dur_combo_bidirectional` | 정상 병용금기(`A↔B`)를 양방향 전개하고 `(A,B)`·`(B,A)` 중복을 정방향 우선으로 제거 |

#### ② Materialized View 마트 (5종 — 무거운 조인·검색 인덱스를 사전 계산)

> **무중단 갱신:** 5개 마트 모두 `UNIQUE INDEX`를 가지고 있어 API 조회를 막지 않고 `REFRESH MATERIALIZED VIEW CONCURRENTLY`로 Step 1(3종) → Step 2(2종) 순서대로 갱신됩니다.

| 갱신 순서 | 마트명 (`gold.*`) | 적재 건수 | 1행의 단위 | 담는 내용 및 성능 포인트 |
| --- | --- | ---: | --- | --- |
| Step 1 | `mv_drug_master` | 42,670 | 1품목 | 허가 + 대표 EDI/약가 + 심평원 성분 + ATC + 3단 이미지 폴백 + 낱알 + DUR 7종 요약 + **생산실적 랭킹(`prod_rank_score`)**. 인덱스 총 21개 (BTREE 11개 + GIN 10개) |
| Step 1 | `mv_drug_dur_combo` | 280,827 | 1품목 × 1규칙 | `[Mxxxxxx]` 매핑 + 단일/복합제 교차오염 차단 + `TEXT[]` 포함 연산(`<@`)으로 품목별 병용금기 사전 확정 |
| Step 1 | `mv_drug_code_packages` | 330,813 | 1바코드 | `v_kpis_latest_codes` × `v_hira_dgamt_latest` 사전 조인. 13자리 바코드/9자리 EDI 역조회 및 포장 탭 고속화 |
| Step 2 | `mv_dur_ingr_drugs` | 15,674 | DUR성분 × 품목 | 병용금기 상대 성분(`Dxxxxxx`)이 들어 있는 국내 의약품 목록을 즉시 찾기 위한 역인덱스 |
| Step 2 | `mv_drug_flags` | 42,670 | 1품목 | 1:N 테이블 건수·배지 불린값(회수·신/간장애·성분/첨가제·병용금기·상병·모노그래프) + **안전나라 RMP·HTML표·변경이력 집계** |

#### ③ FastAPI 서빙 뷰 (21종 — 화면별 1:1 API 계약)

| 도메인 | 서빙 뷰명 (`gold.*`) | 화면 용도 및 주요 컬럼 / 주의사항 |
| --- | --- | --- |
| 검색 · 상세 (4) | `v_drug_master` | 검색·목록·필터 전용 (`mv_drug_master` + `mv_drug_flags` 결합, 95개 컬럼, 생산실적·RMP 포함) |
| 검색 · 상세 (4) | `v_drug_detail` | 상세 페이지 상단 종합 (`LATERAL LIMIT 1`로 1품목 = 1행 엄격 보장, 104개 컬럼, RMP 요약·단위총중량·동영상/PDF 링크 포함, 대용량 HTML 분리) |
| 검색 · 상세 (4) | `v_drug_ident` | 낱알식별 탭 (정제 이미지, 모양·색상·각인·분할선·크기·마크) |
| 검색 · 상세 (4) | `v_drug_easy_guide` | 환자용 쉬운 복약안내 e약은요 탭 |
| 성분 · 문서 · 안전 (7) | `v_drug_main_ingrs` | 식약처 공식 1:N 주성분·원료코드·함량 |
| 성분 · 문서 · 안전 (7) | `v_drug_ingredients` | 파싱 정규화 주성분(`MAIN`) · 첨가제(`ADDITIVE`) |
| 성분 · 문서 · 안전 (7) | `v_drug_materials` | 원료약품 및 분량 표 |
| 성분 · 문서 · 안전 (7) | `v_drug_sections` | 허가사항 효능·용법·주의사항·전문가용 구조화 문단 목록 |
| 성분 · 문서 · 안전 (7) | `v_drug_organ_dosing` | [+α] 신장애·간장애 투여 주의 발췌 전용 뷰 |
| 성분 · 문서 · 안전 (7) | `v_drug_nedrug_docs` | **[신규]** 의약품안전나라 `nh3` 살균 허가원문 HTML(`ee`/`ud`/`nb`, 표 보존) 및 보강 메타 |
| 성분 · 문서 · 안전 (7) | `v_drug_recalls` | 위해의약품 회수·판매중지 이력 (`is_active` 실시간 판정) |
| 약가 · 코드 · 생산 · 이력 · 대체 (5) | `v_drug_code_packages` | 포장단위별 표준코드(바코드)·EDI·급여·약가 목록 (`mv_drug_code_packages` 조회) |
| 약가 · 코드 · 생산 · 이력 · 대체 (5) | `v_drug_price_history` | 보험코드별 약가·급여 변동 시계열 (SCD Type 2 이력) |
| 약가 · 코드 · 생산 · 이력 · 대체 (5) | `v_drug_production` | **[신규]** 연도별 완제의약품 생산실적 시계열 (`prod_amount_thousand`) |
| 약가 · 코드 · 생산 · 이력 · 대체 (5) | `v_drug_change_history` | **[신규]** 품목별·문서별(`ALL`/`EE`/`UD`/`NB`) 허가 변경이력 타임라인 |
| 코드 · 계층 탐색 (1) | `v_atc_hierarchy` | **[신규]** WHO ATC 1~5단계 통합 계층 조회 뷰 (1~4단계 RxClass + 5단계 HIRA 우선 / Wikidata CC0 폴백) |
| 약가 · 코드 · 생산 · 이력 · 대체 (5) | `v_drug_alternatives` | 4단계 상호배타 대체약(심평원 9자리 → 4자리 → ATC 7자리 → 5자리 + 생산실적 랭킹). ※ API에서 `WHERE source_item_seq = :seq` + `LIMIT` 필수 |
| DUR 안전성 (3) | `v_drug_dur_details` | 품목 단위 DUR 7종 상세 규칙 |
| DUR 안전성 (3) | `v_drug_dur_combo` | 품목별 병용금기 상대 성분 목록 |
| DUR 안전성 (3) | `v_drug_dur_combo_drugs` | 병용금기 상대 성분을 포함한 실제 의약품 목록. ※ API에서 `WHERE source_item_seq = :seq` + `LIMIT` 필수 |
| 임상 확장 (2) | `v_drug_diseases` | [+α] KCD-8 연관 상병코드 및 질환 역검색 |
| 임상 확장 (2) | `v_drug_monographs` | [+α] OpenFDA 19섹션 원문 + 국문 요약(`LEFT JOIN`) |

---

## 5. `gold` 계층 실DB 의존성 매트릭스 (`pg_depend` 74개 리니지 엣지)

PostgreSQL 18 `pg_depend` 시스템 카탈로그에서 직접 추출한 `gold` 30개 오브젝트의 실제 참조 원천입니다.

| 대상 오브젝트 (`gold.*`) | 유형 | 직접 참조 원천 (`pg_depend`) |
| --- | --- | --- |
| `gold.mv_drug_code_packages` | MATVIEW | `gold.v_hira_dgamt_latest`, `gold.v_kpis_latest_codes` |
| `gold.mv_drug_dur_combo` | MATVIEW | `gold.v_dur_combo_bidirectional`, `src.mfds_drug_main_ingrs`, `src.mfds_drugs` |
| `gold.mv_drug_flags` | MATVIEW | `core.drug_disease_links`, `core.drug_ingredients`, `core.drug_monograph_links`, `core.drug_sections`, `gold.mv_drug_dur_combo`, `src.mfds_drug_recalls`, `src.mfds_drugs`, `src.nedrug_change_history`, `src.nedrug_item_enrichment` |
| `gold.mv_drug_master` | MATVIEW | `gold.v_dur_rules_all`, `gold.v_hira_dgamt_latest`, `src.hira_atc_master`, `src.hira_ingr_master`, `src.kpis_standard_codes`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_guides`, `src.mfds_drug_idents`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs`, `src.nedrug_production_records` |
| `gold.mv_dur_ingr_drugs` | MATVIEW | `gold.mv_drug_dur_combo` |
| `gold.v_drug_alternatives` | VIEW | `gold.mv_drug_master` |
| `gold.v_drug_change_history` | VIEW | `src.nedrug_change_history` |
| `gold.v_atc_hierarchy` | VIEW | `src.ext_atc_classes`, `src.hira_atc_master` |
| `gold.v_drug_code_packages` | VIEW | `gold.mv_drug_code_packages` |
| `gold.v_drug_detail` | VIEW | `gold.v_drug_master`, `gold.v_hira_dgamt_latest`, `src.mfds_drug_bioeq`, `src.mfds_drug_comp`, `src.mfds_drug_prmsn_list`, `src.mfds_drugs`, `src.nedrug_item_enrichment` |
| `gold.v_drug_diseases` | VIEW | `core.drug_disease_links`, `src.hira_disease_master` |
| `gold.v_drug_dur_combo` | VIEW | `gold.mv_drug_dur_combo` |
| `gold.v_drug_dur_combo_drugs` | VIEW | `gold.mv_drug_dur_combo`, `gold.mv_drug_master`, `gold.mv_dur_ingr_drugs` |
| `gold.v_drug_dur_details` | VIEW | `gold.v_dur_rules_all` |
| `gold.v_drug_easy_guide` | VIEW | `src.mfds_drug_guides` |
| `gold.v_drug_ident` | VIEW | `src.mfds_drug_idents` |
| `gold.v_drug_ingredients` | VIEW | `core.drug_ingredients` |
| `gold.v_drug_main_ingrs` | VIEW | `src.mfds_drug_main_ingrs`, `src.mfds_drugs` |
| `gold.v_drug_master` | VIEW | `gold.mv_drug_flags`, `gold.mv_drug_master` |
| `gold.v_drug_materials` | VIEW | `core.drug_materials` |
| `gold.v_drug_monographs` | VIEW | `core.drug_monograph_links`, `core.ingr_monograph_summaries`, `src.ext_ingr_monographs` |
| `gold.v_drug_nedrug_docs` | VIEW | `src.nedrug_item_enrichment` |
| `gold.v_drug_organ_dosing` | VIEW | `core.drug_sections` |
| `gold.v_drug_price_history` | VIEW | `src.hira_dgamt`, `src.kpis_standard_codes` |
| `gold.v_drug_production` | VIEW | `src.nedrug_production_records` |
| `gold.v_drug_recalls` | VIEW | `src.mfds_drug_recalls` |
| `gold.v_drug_sections` | VIEW | `core.drug_sections` |
| `gold.v_dur_combo_bidirectional` | VIEW | `src.mfds_dur_ingr_combo` |
| `gold.v_dur_rules_all` | VIEW | `src.mfds_dur_age`, `src.mfds_dur_dosage`, `src.mfds_dur_duration`, `src.mfds_dur_efficacy_dup`, `src.mfds_dur_elderly`, `src.mfds_dur_pregnancy`, `src.mfds_dur_split` |
| `gold.v_hira_dgamt_latest` | VIEW | `src.hira_dgamt` |
| `gold.v_kpis_latest_codes` | VIEW | `src.kpis_standard_codes` |
