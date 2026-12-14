# yak 운영 데이터 갱신계획서 (Refresh Plan)

> **최종 동기화:** 2026-12-14 23:30:38 KST · `src/yak/cli.py` 및 PostgreSQL 18 실DB(물리 테이블 35 + 마트 5 = 40종) 검증 완료
> **한 줄 요약:** 국내 공공 원천 21종 · 의약품안전나라(`nedrug`) 보강 3종 · 해외 모노그래프 2종 · 파생 `core` 6종 · `gold` 마트 5종을 **일간(증분) · 주간(정합성 대조) · 월간(약가/마스터) · 해외(모노그래프) · 안전나라(독립 증분)** 5계층 주기로 무중단 갱신합니다.
> **설계 원칙:** 매일 4.2만 건 전체를 긁지 않고 **바뀐 데이터만 차등 적재(`row_hash` Zero-WAL · `cache_update_ts` 스킵)**하며, API 등록 시차와 장애 오삭제를 이중 가드로 차단합니다.

---

## 1. 5계층 갱신 아키텍처 한눈에 보기

```mermaid
flowchart LR
    subgraph SCHEDULE["5계층 정기 배치 (flock 단독 실행)"]
        D["① 일간 (매일 03:00 · ~2분)<br/>변경 2일 + 허가 7일 증분<br/>긴급 회수 전량 · core 부분 재파싱"]
        W["② 주간 (일요일 04:00 · ~10분)<br/>허가목록 전량 → 목록↔상세 List-Diff<br/>최근 30일 주성분 백필 · 부가 4 · DUR 8"]
        M["③ 월간 (매월 2일 05:00 · ~45분)<br/>심평원 약가(SCD2) · 성분 · ATC · 상병<br/>KPIS CSV 적재 · 전체 상병 재매핑"]
        E["④ 해외 (매월 첫 토 02:00 · 수 분)<br/>미매핑 신규 영문 성분만<br/>RxNorm · OpenFDA 증분 수집"]
        N["⑤ 안전나라 (매일 01:00 · 독립 증분)<br/>미수집·90일 경과 품목 순환<br/>updateTs 캐시 스킵 · 서킷브레이커"]
    end

    subgraph GOLD["gold 5개 마트 무중단 갱신 (CONCURRENTLY)"]
        G1["Step 1 (독립 선행)<br/>mv_drug_master<br/>mv_drug_dur_combo<br/>mv_drug_code_packages"]
        G2["Step 2 (후행 의존)<br/>mv_dur_ingr_drugs<br/>mv_drug_flags"]
    end

    CACHE["Redis 8.2<br/>INCR yak:cache:ver (O(1) 무효화)"]
    API["FastAPI 서빙<br/>(갱신 중에도 무중단 조회)"]

    D & W & M & E & N --> G1 --> G2 --> CACHE --> API
```

| 계층 | CLI 명령어 | 권장 시각 (KST) | 예상 소요 | 핵심 목적 | 삭제 · 폐지 방식 |
| --- | --- | --- | --- | --- | --- |
| 일간 (`daily`) | `uv run yak sync daily` | 매일 03:00 | ~2분 | 신규·개정·취소 + 긴급 회수 당일 반영 + `CURRENT_DATE` 스냅샷 최신화 | `recalls` 전량 Soft Delete (`mfds_drugs` 미수행) |
| 주간 (`weekly`) | `uv run yak sync weekly` | 매주 일 04:00 | ~10분 | 지연 신약·변경일 누락 취소·물리 삭제 보정 + 주성분 백필 + 부가/DUR 전량 | `List-Diff` 단건 재확인 후 Soft Delete + 전량 WAP 가드 |
| 월간 (`monthly`) | `uv run yak sync monthly` | 매월 2일 05:00 | ~45분 | 매월 1일 고시되는 심평원 약가·성분·ATC·상병 + KPIS CSV 반영 | `hira_dgamt`는 SCD Type 2 이력 누적, 마스터 4종은 Soft Delete |
| 해외 (`external`) | `uv run yak sync external --workers 4` | 매월 첫 토 02:00 | 수 분 (증분) | 새로 허가된 영문 주성분만 RxNorm · OpenFDA 모노그래프 추가 수집 | `ext_ingr_global_map` 캐시 누적 (기처리 성분 스킵) |
| 안전나라 (`nedrug`) | `uv run yak sync nedrug --limit 300 --delay 0.8 --refresh-days 90` | 매일 01:00 | ~5분 (증분) | 살균 허가원문 HTML(표 보존)·연도별 생산실적·변경이력·RMP 독립 증분 수집 | `cache_update_ts` 동일 시 본문 스킵 · `ERROR`/`PARSE_WARN` 격리 |

> **배치 간격 원칙:** 안전나라(01:00) → 해외(토 02:00) → 일간(03:00) → 주간(일 04:00) → 월간(2일 05:00)으로 최소 1시간 간격을 두고, 리눅스 `flock` 락을 걸어 두 배치가 동시에 `REFRESH MATERIALIZED VIEW CONCURRENTLY` 경합을 일으키지 않도록 막습니다. `yak sync nedrug` 종료 후에는 `uv run yak refresh`로 `gold` 5개 마트와 Redis 캐시 버전(`yak:cache:ver`)을 반영합니다.

---

## 2. 실전 시나리오로 이해하는 4가지 핵심 메커니즘

### 시나리오 1. 식약처 API 등록 시차가 있는 신약이 누락 없이 들어오는 과정

식약처는 **허가목록 → 허가상세 → 주성분 API** 순으로 반영 시점이 1~10일씩 벌어집니다. 실제로 12월 9일 허가된 신약(가칭 `202609999`)이 **허가상세에는 3일 뒤(12/12)**, **주성분 API에는 10일 뒤(12/19)** 올라온다고 가정해 보겠습니다.

```mermaid
flowchart LR
    T1["12/09 허가 승인<br/>허가목록 O<br/>허가상세 X · 주성분 X"]
    T2["12/12 상세 반영<br/>허가일=12/09 고정<br/>변경일=공란"]
    T3["12/13 03:00 일간 배치<br/>허가일 최근 7일 조회<br/>(12/06~12/13)로 즉시 포착"]
    T4["12/19 주성분 반영<br/>신규 품목 주성분 등록"]
    T5["12/20 04:00 주간 배치<br/>최근 30일 주성분 0건 탐지<br/>→ 단건 백필 완료"]

    T1 --> T2 --> T3 --> T4 --> T5
```

| 시점 | 식약처 API 상태 | 실행 배치 | DB 반영 결과 |
| --- | --- | --- | --- |
| 12/09 (허가 당일) | 허가목록에만 등재, 상세 API는 0건 | 12/10 03:00 `daily` | 아직 미반영이라 대기 (오류 없음) |
| 12/12 (3일 지연) | 허가상세 API에 등록 (`permit_date=12/09`, `change_date=NULL`) | 12/13 03:00 `daily` | `permit_date` 7일 조회 구간(12/06~12/13)에 걸려 `mfds_drugs` · `core` · `gold` 자동 적재 |
| 12/13 (주간 대조) | 만약 7일 이상 지연되었거나 `change_date` 없이 취하된 경우 | 일요일 04:00 `weekly` | `mfds_drug_prmsn_list` ↔ `mfds_drugs` `List-Diff`가 차집합을 잡아 `item_seq` 단건 재조회로 100% 보정 |
| 12/19 (10일 지연) | 주성분 API(`getDrugPrdtMcpnDtlInq08`)에 뒤늦게 등록 | 12/20 04:00 `weekly` | `find_missing_main_ingr_items(30일)`이 주성분 0건 신약을 자동 추려 단건 백필 |

---

### 시나리오 2. 긴급 위해의약품 회수 · 판매중지가 당일 서비스에 뜨는 과정

오후 2시에 특정 혈압약 제조번호(`LOT-26A`)에 식약처 회수 명령이 내려진 경우입니다.

1. **03:00 `yak sync daily` 실행:** `src.mfds_drug_recalls`는 전체가 약 960건(소요 ~3초)뿐이므로 매일 **전량 스캔 + Soft Delete**로 동기화합니다. 신규 회수 명령 1건이 즉시 `INSERT`됩니다.
2. **03:01 `gold` 5개 마트 무중단 갱신 + `INCR yak:cache:ver`:** `gold.mv_drug_flags`가 `CONCURRENTLY`로 갱신되면서 해당 품목의 `recall_count + 1`, `has_active_recall = TRUE`가 반영되고 Redis 구버전 캐시가 O(1) 무효화됩니다.
3. **서비스 노출:** 검색 목록(`v_drug_master`)에는 즉시 **회수 진행 중** 경고 배지가 켜지고, 상세 회수 탭(`v_drug_recalls`)에서는 `is_active`가 조회 시점의 `CURRENT_DATE` 기준으로 실시간 판정되어 노출됩니다.

---

### 시나리오 3. 매월 1일 약가 인하 고시 — 리피토정 10mg SCD Type 2 이력 보존

매월 1일 심평원 고시로 **리피토정 10mg(`edi_code = 073400340`)**의 상한가가 인하된 경우입니다. 과거 약가를 덮어쓰지 않고 **시계열 이력(SCD Type 2)**으로 보존합니다.

```mermaid
flowchart TD
    OLD["기존 행 유지 (덮어쓰기 금지)<br/>edi_code: 073400340<br/>apply_start_date: 2026-01-01<br/>pay_type: 급여 · 기존 상한가"]
    NEW["신규 행 INSERT (매월 2일 monthly)<br/>edi_code: 073400340<br/>apply_start_date: 2027-01-01<br/>pay_type: 급여 · 인하 상한가"]

    HIST["gold.v_drug_price_history<br/>약가 변동 시계열 전부 노출"]
    LATEST["gold.v_hira_dgamt_latest → mv_drug_master · mv_drug_code_packages<br/>최신 고시일 1건만 자동 승격"]

    OLD & NEW --> HIST
    OLD & NEW --> LATEST
```

---

### 시나리오 4. 공공 API 장애 · HTML 구조 변경 시 DB 오삭제/오염을 막는 다중 가드

```mermaid
flowchart TD
    ERR["API 장애 또는 HTML 구조 변경 발생"]
    G1["1차 가드: WAP 급감 가드<br/>ops.etl_watermarks 직전 건수와 비교<br/>비정상 급감 감지 → Soft Delete 전면 차단"]
    G2["2차 가드: List-Diff 삭제 상한<br/>삭제 후보 500건 초과 시 즉시 중단<br/>500건 이하라도 단건 API 재확인 필수"]
    G3["3차 가드: nedrug 서킷브레이커 · 구조 WAP 가드<br/>연속 실패 시 회로 차단 · PARSE_WARN 비율 초과 시 중단"]
    SAFE["운영 DB 무손실 보호<br/>ops.etl_run_logs에 FAILED 기록"]

    ERR --> G1 --> SAFE
    ERR --> G2 --> SAFE
    ERR --> G3 --> SAFE
```

| 장애 유형 | 가드 장치 | 작동 조건 | DB 보호 결과 |
| --- | --- | --- | --- |
| 전량 원천 API 건수 급감 | WAP 급감 가드 (`ops.etl_watermarks`) | 직전 성공 적재 건수 대비 비정상 급감 시 | Soft Delete 차단 및 배치 `FAILED` 기록 |
| 변환 결과 0건 드롭 | Zero-Transform 가드 (`runner.py`) | API 응답은 있는데 변환 유효 행이 0건일 때 | 빈 스냅샷 커밋 및 오삭제 전면 차단 |
| 허가목록 이상으로 대량 삭제 후보 발생 | `List-Diff` 상한 (`max_delete_candidates=500`) | 삭제 후보가 500건 초과 시 | Soft Delete 단계 자동 스킵 및 경고 출력 |
| 단건 API 일시 타임아웃 | 삭제 단건 재확인 (`sync_drugs_list_diff`) | `item_seq` 단건 조회에서 예외 발생 시 | 안전상 삭제 보류 (확정 0건일 때만 Soft Delete) |
| 의약품안전나라 차단 · 마크업 개편 | 서킷브레이커 + 구조 WAP 가드 (`nedrug`) | 연속 HTTP 실패 또는 `PARSE_WARN` 비율 임계치 초과 | 배치 즉시 중단 및 기존 정상 HTML·생산실적 보존 |

---

## 3. 주기별 상세 실행 순서

### 3-1. 일간 배치 (`uv run yak sync daily`) — 매일 03:00

1. **`src.mfds_drugs` 증분 수집 (`sync_drugs_daily`):** 변경일자 최근 2일 + 허가일자 최근 7일 합집합(`touched_seqs`)만 Upsert (Soft Delete 미수행)
2. **`src.mfds_drug_main_ingrs` 단건 동기화:** `touched_seqs` 품목만 `Prduct`/`Entrps` 특수문자 안전 필터로 조회
3. **`src.mfds_drug_recalls` 전량 수집:** 약 960건(~3초) 전량 스캔 + Soft Delete
4. **`core` 3종 부분 재구축 (`item_seqs=touched_seqs`):** 원문 파싱(`drug_sections` · `drug_ingredients` · `drug_materials`), 상병 매핑(`drug_disease_links`), 모노그래프 연결(`drug_monograph_links`)에 Stale Pruning 적용
5. **`gold` 5개 마트 무중단 갱신 (`CONCURRENTLY`) + `INCR yak:cache:ver`:** Step 1(`mv_drug_master`, `mv_drug_dur_combo`, `mv_drug_code_packages`) → Step 2(`mv_dur_ingr_drugs`, `mv_drug_flags`)

### 3-2. 주간 배치 (`uv run yak sync weekly`) — 매주 일요일 04:00

1. **`src.mfds_drug_prmsn_list` 전량 수집 (~3분):** 경량 허가목록 4.2만 건 전량 대조 + WAP 가드 Soft Delete
2. **목록 ↔ 상세 차집합 보정 (`sync_drugs_list_diff`):** 누락 신약 보정, `cancel_status`/`cancel_date` 드리프트 보정, 삭제 후보(500건 이하) 단건 재확인 후 Soft Delete
3. **주성분 백필 (`find_missing_main_ingr_items`):** 최근 30일 이내 허가 품목 중 주성분 0건 + `List-Diff` 변경 품목 합집합 단건 조회
4. **식약처 부가 4종 + DUR 8종 + 회수 전량 대조:** `idents`, `guides`, `bioeq`, `comp`, DUR 8종(`ingr_combo` 포함), `recalls`
5. **`core` 3종 부분 재구축 (`diff_seqs` 대상) → `gold` 5개 마트 무중단 갱신 + `INCR yak:cache:ver`**

### 3-3. 월간 배치 (`uv run yak sync monthly`) — 매월 2일 05:00

- **사전 준비:** 매월 1~2일 KPIS 포털에서 최신 `StdCdList.csv`를 내려받아 `data/raw/StdCdList.csv`에 교체합니다. 파일이 없으면 KPIS 단계만 건너뛰고 나머지는 정상 실행됩니다.
- **실행 순서:** `hira_dgamt`(약가 SCD2) → `hira_ingr_master`(성분약효, `gnlNmCd=%`) → `hira_atc_master`(ATC) → `hira_disease_master`(KCD-8) → `kpis_standard_codes`(CSV 스트리밍) → `core.drug_disease_links` 전체 재매핑(~25초) → `gold` 5개 마트 무중단 갱신 + `INCR yak:cache:ver`
- **심평원 서버 팁:** `hira_dgamt`와 `hira_ingr_master`는 낮 시간대 `[99] ResourceLimitException`이 잦으므로 반드시 새벽(04:00~06:00) 또는 주말에 실행합니다.

### 3-4. 해외 모노그래프 배치 (`uv run yak sync external --workers 4`) — 매월 첫째 토요일 02:00

- `src.ext_ingr_global_map`에 아직 없는 **신규 영문 주성분만** RxNorm · OpenFDA API를 호출하므로 초기 적재 이후 월간 증분은 수 분 내 종료됩니다.
- 일시 네트워크 오류(`ERROR`)로 남은 성분 재시도는 `--retry-errors --workers 2` 옵션을 사용합니다.

### 3-5. 의약품안전나라 보강 배치 (`uv run yak sync nedrug`) — 매일 01:00 (독립 증분)

- **수집 대상 3종:** `src.nedrug_item_enrichment`(살균 HTML 표·RMP·동영상/PDF), `src.nedrug_production_records`(연도별 생산실적), `src.nedrug_change_history`(문서별 허가 변경이력)
- **증분 전략:** 미수집 품목 우선 + `last_checked_at`이 `--refresh-days 90`을 경과한 품목 순환. 서버 응답의 `cache_update_ts`가 DB와 같으면 본문 파싱·쓰기를 스킵합니다.
- **주요 CLI 옵션:** `--limit`(배치당 상한, 기본 100), `--delay`(요청 최소 간격 초, 기본 0.8), `--refresh-days`(재검증 주기 일, 기본 90), `--item-seqs`(특정 품목 지정), `--retry-errors`(`ERROR`/`PARSE_WARN` 재시도), `--force`(`updateTs` 스킵 무시 강제 재수집)
- **마트 반영:** 배치 완료 후 `uv run yak refresh`를 이어서 실행해 `mv_drug_master`(생산실적 랭킹)와 `mv_drug_flags`(RMP·HTML표·변경이력 건수) 및 Redis 캐시 버전을 갱신합니다.

---

## 4. 전체 39개 물리 테이블 · 마트별 갱신 매트릭스

| 스키마 | 테이블 / 마트 (총 40종) | 갱신 주기 | 수집 방식 | 삭제 · 폐지 정책 | 비고 |
| --- | --- | --- | --- | --- | --- |
| `ops` | `etl_run_logs`, `etl_watermarks` (2) | 매 배치 | 실행 시 자동 기록 | 영구 보관 (감사 이력) | WAP 가드 및 장애 추적 기준 |
| `src` | `mfds_drugs` (1) | 일간 + 주간 | 일간(변경2d+허가7d) + 주간 `List-Diff` | 주간 단건 재확인 후 Soft Delete (상한 500) | 반기 1회 `full-domestic` 권장 |
| `src` | `mfds_drug_prmsn_list` (1) | 주간 | 전량 스캔 | 전량 대조 Soft Delete + WAP 가드 | `List-Diff` 기준 마스터 |
| `src` | `mfds_drug_main_ingrs` (1) | 일간 + 주간 | 일간 변경분 + 주간 30일 0건 백필 | 업서트 누적 (반기 전량 시 Soft Delete) | 특수문자 제거·폴백 쿼리 적용 |
| `src` | `mfds_drug_recalls` (1) | 일간 + 주간 | 전량 스캔 (~3초) | 전량 대조 Soft Delete | 긴급 안전 정보 당일 반영 |
| `src` | `mfds_drug_idents`, `mfds_drug_guides`, `mfds_drug_bioeq`, `mfds_drug_comp` (4) | 주간 | 전량 스캔 | 전량 대조 Soft Delete + WAP 가드 | 식약처 부가 4종 |
| `src` | `mfds_dur_age`, `mfds_dur_pregnancy`, `mfds_dur_elderly`, `mfds_dur_dosage`, `mfds_dur_duration`, `mfds_dur_efficacy_dup`, `mfds_dur_split`, `mfds_dur_ingr_combo` (8) | 주간 | 전량 스캔 | 전량 대조 Soft Delete + WAP 가드 | 식약처 DUR 8종 (병용금기 포함) |
| `src` | `nedrug_item_enrichment`, `nedrug_production_records`, `nedrug_change_history` (3) | 일간(독립 증분) | 미수집 + 90일 재검증 (`updateTs` 스킵) | 품목별 상태 관리 (`OK`/`ERROR`/`PARSE_WARN`) | `yak sync nedrug` + `yak refresh` |
| `src` | `hira_dgamt` (1) | 월간 | 월간 증분 / 분기 전량 (`itmNm=%`) | Soft Delete 미사용 (SCD Type 2 이력 보존) | `pay_type='삭제'` 신규 행 누적 |
| `src` | `hira_ingr_master` (1) | 월간 | 전량 스캔 (`gnlNmCd=%`) | 전량 대조 Soft Delete + WAP 가드 | 심평원 XML 커넥션 풀 주의 |
| `src` | `hira_atc_master`, `hira_disease_master` (2) | 월간 | 전량 스캔 (odcloud JSON) | 전량 대조 Soft Delete + WAP 가드 | |
| `src` | `kpis_standard_codes` (1) | 월간 | 로컬 CSV 스트리밍 전량 | 전량 대조 Soft Delete + WAP 가드 | `data/raw/StdCdList.csv` 수동 갱신 |
| `src` | `ext_ingr_global_map`, `ext_ingr_monographs` (2) | 월간 (해외) | 미매핑 신규 성분 증분 | 캐시 누적 (`--retry-errors` 재시도) | OpenFDA 키 유무로 `--workers` 조절 |
| `src` | `ext_atc_classes` (1) | 월간 / 연 1회 개정 (`yak sync atc` · `external` 통합) | 전량 Hash-Diff UPSERT (NLM RxClass L1~4 + Wikidata CC0 L5) | WAP 가드 통과 후 미등장 코드 Soft Delete | `gold.v_atc_hierarchy` 즉시 반영 (마트 재갱신 불필요) |
| `core` | `drug_sections`, `drug_ingredients`, `drug_materials` (3) | 일간 + 주간 | 대상 `item_seq` 부분 재파싱 | `pg_temp` 대조 Stale Pruning | 변경 품목만 정밀 삭제·갱신 |
| `core` | `drug_disease_links` (1) | 일간 + 주간 + 월간 | 일/주 부분 + 월간 전량 재매핑 | Stale Pruning | KCD 상병 사전 갱신 시 전량 반영 |
| `core` | `drug_monograph_links` (1) | 일간 + 주간 + 해외 | 일/주 부분 + 해외 전량 재구축 | Stale Pruning | |
| `core` | `ingr_monograph_summaries` (1) | 온디맨드 | 신규 모노그래프 LLM 요약 | 선택적 캐시 (`LEFT JOIN`) | 0건이어도 서빙 뷰 정상 동작 |
| `gold` | `mv_drug_master`, `mv_drug_dur_combo`, `mv_drug_code_packages` (3) | 매 배치 종료 시 | `REFRESH ... CONCURRENTLY` | 원자적 스냅샷 교체 | Step 1 (독립 선행) |
| `gold` | `mv_dur_ingr_drugs`, `mv_drug_flags` (2) | 매 배치 종료 시 | `REFRESH ... CONCURRENTLY` | 원자적 스냅샷 교체 | Step 2 (`combo` 후행 의존) + `INCR yak:cache:ver` |

---

## 5. 권장 운영 스케줄 (Linux Cron 예시)

중복 실행 방지를 위해 `/tmp/yak_sync.lock`에 `flock -n`을 걸고, 월별 로그를 `logs/cron/`에 남깁니다.

```cron
SHELL=/bin/bash
PATH=/usr/local/bin:/usr/bin:/bin
YAK_DIR=/path/to/yak
UV=/usr/local/bin/uv

# 1) 의약품안전나라 독립 증분: 매일 01:00 (약 5분, 완료 후 마트/캐시 갱신)
0 1 * * * cd "$YAK_DIR" && mkdir -p logs/cron && flock -n /tmp/yak_sync.lock bash -lc '"$UV" run yak sync nedrug --limit 300 --delay 0.8 --refresh-days 90 && "$UV" run yak refresh' >> logs/cron/nedrug_$(date +\%Y\%m).log 2>&1

# 2) 일간 증분: 매일 03:00 (약 2분)
0 3 * * * cd "$YAK_DIR" && mkdir -p logs/cron && flock -n /tmp/yak_sync.lock "$UV" run yak sync daily >> logs/cron/daily_$(date +\%Y\%m).log 2>&1

# 3) 주간 정합성 대조 (List-Diff + 주성분 백필 + 부가 4 + DUR 8): 매주 일요일 04:00 (약 10분)
0 4 * * 0 cd "$YAK_DIR" && mkdir -p logs/cron && flock -n /tmp/yak_sync.lock "$UV" run yak sync weekly >> logs/cron/weekly_$(date +\%Y\%m).log 2>&1

# 4) 월간 심평원 · KPIS 갱신: 매월 2일 05:00 (약 45분)
0 5 2 * * cd "$YAK_DIR" && mkdir -p logs/cron && flock -n /tmp/yak_sync.lock "$UV" run yak sync monthly >> logs/cron/monthly_$(date +\%Y\%m).log 2>&1

# 5) 해외 FDA 모노그래프 증분: 매월 첫째 토요일 02:00 (신규 성분만 처리)
0 2 1-7 * 6 cd "$YAK_DIR" && mkdir -p logs/cron && flock -n /tmp/yak_sync.lock "$UV" run yak sync external --workers 4 >> logs/cron/external_$(date +\%Y\%m).log 2>&1

# 6) 주간 DB 백업 (pg_dump 압축): 매주 월요일 02:00 (최근 30일 보관)
0 2 * * 1 cd "$YAK_DIR" && mkdir -p backups && docker compose exec -T postgres pg_dump -U yak -d yak -Fc -Z 6 > "backups/yak_$(date +\%Y\%m\%d).dump" && find backups -name "yak_*.dump" -mtime +30 -delete
```

---

## 6. 운영 모니터링 · 장애 복구 Runbook

### 6-1. 배치 상태 및 정합성 점검 SQL

```sql
-- 1) 최근 배치 실행 이력 20건
SELECT *
FROM ops.etl_run_logs
ORDER BY run_id DESC
LIMIT 20;

-- 2) 실패 · 비정상 종료 배치만 확인
SELECT *
FROM ops.etl_run_logs
WHERE status <> 'SUCCESS'
ORDER BY run_id DESC
LIMIT 20;

-- 3) 의약품안전나라(nedrug) 보강 상태별 누적 현황
SELECT status, COUNT(*) AS cnt, MAX(last_checked_at) AS latest_checked
FROM src.nedrug_item_enrichment
GROUP BY status
ORDER BY cnt DESC;

-- 4) 목록 ↔ 상세 불일치 및 최근 30일 주성분 0건 잔여 현황 점검
SELECT 'missing_in_drugs' AS check_name, COUNT(*) AS cnt
FROM src.mfds_drug_prmsn_list pl
LEFT JOIN src.mfds_drugs d ON d.item_seq = pl.item_seq
WHERE NOT pl.is_deleted AND (d.item_seq IS NULL OR d.is_deleted)
UNION ALL
SELECT 'cancel_drift', COUNT(*)
FROM src.mfds_drug_prmsn_list pl
JOIN src.mfds_drugs d ON d.item_seq = pl.item_seq AND NOT d.is_deleted
WHERE NOT pl.is_deleted
  AND (pl.cancel_status IS DISTINCT FROM d.cancel_status
       OR pl.cancel_date IS DISTINCT FROM d.cancel_date)
UNION ALL
SELECT 'recent_30d_zero_main_ingrs', COUNT(*)
FROM src.mfds_drugs d
WHERE NOT d.is_deleted
  AND COALESCE(d.permit_date, d.first_seen_at::DATE) >= (CURRENT_DATE - INTERVAL '30 days')::DATE
  AND NOT EXISTS (
      SELECT 1 FROM src.mfds_drug_main_ingrs mi
      WHERE mi.item_seq = d.item_seq AND NOT mi.is_deleted
  );
```

### 6-2. 장애 유형별 즉시 복구 절차

| 장애 상황 | 원인 | 복구 명령 |
| --- | --- | --- |
| `hira_dgamt` / `hira_ingr_master` `[99]` 중단 | 심평원 WebLogic DB 풀 일시 포화 | 새벽/주말에 단독 재실행: `uv run yak sync full-domestic --only hira_dgamt --no-core --no-refresh` 후 `uv run yak refresh` |
| 일간 배치 1~2일 누락 실행 | 서버 점검 · 네트워크 장애 | 조회 구간 확대 재실행: `uv run yak sync daily --lookback 5` |
| 특정 원천 1종만 재수집 필요 | 개별 공공 API 일시 오류 | `uv run yak sync full-domestic --only <source_name> --no-core --no-refresh` 후 `uv run yak refresh` |
| Gold 마트 갱신만 실패 (락 타임아웃) | 장기 조회 세션 점유 | `pg_stat_activity`에서 블로킹 세션 정리 후 `uv run yak refresh` |
| 해외 모노그래프 일시 네트워크 오류 | OpenFDA · RxNorm 429 · 타임아웃 | `uv run yak sync external --retry-errors --workers 2` |
| 의약품안전나라 일시 실패·파싱 경고 | 네트워크 지연 · 일시 응답 이상 | `uv run yak sync nedrug --retry-errors --limit 200 --delay 1.0` 후 `uv run yak refresh` |

### 6-3. 브론즈(`data/bronze`) · 백업 보관 및 복원 정책

- **`data/bronze/full/`:** 직전 2회분(또는 최근 60일) 유지 후 정리 (`mfds_drugs.jsonl.gz` 단건 약 610MB)
- **`data/bronze/delta/`:** 최근 90일 일간 · 주간 증분 아카이브 보관 후 정리
- **`backups/*.dump`:** 주간 압축 덤프 최근 4주(30일) 보관, 복원 명령:

```bash
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U yak -d yak   -c "DROP SCHEMA IF EXISTS gold, core, src, ops CASCADE;"
docker compose exec -T postgres pg_restore -U yak -d yak --no-owner --no-privileges   < backups/yak_YYYYMMDD.dump
```
