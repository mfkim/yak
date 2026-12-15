# yak 운영 데이터 갱신계획서 (Refresh Plan)

> **최종 동기화:** 2026-12-15 22:46:00 KST · `src/yak/cli.py` 및 PostgreSQL 18 실DB(물리 테이블 31 + 마트 5 = 36종) 검증 완료
> **한 줄 요약:** 국내 공공 원천 21종 · 해외 비독점 모노그래프 2종 · 파생 `core` 6종 · `gold` 마트 5종을 **일간 · 주간 · 월간 · 해외** 4계층 주기로 무중단 갱신합니다.

---

## 1. 4계층 갱신 아키텍처

```mermaid
flowchart LR
    D["① 일간 (매일 03:00)<br/>변경 2일 + 허가 7일 증분<br/>회수 전량 · core 부분 재파싱"]
    W["② 주간 (일요일 04:00)<br/>허가목록 전량 · List-Diff<br/>주성분 백필 · 부가 4 · DUR 8"]
    M["③ 월간 (매월 2일 05:00)<br/>심평원 약가(SCD2) · 성분 · ATC · 상병<br/>표준코드 · 전체 상병 재매핑"]
    E["④ 해외 (매월 첫 토 02:00)<br/>신규 성분 + 180일 경과 라벨<br/>RxNorm(비독점) · OpenFDA"]
    G1["gold Step 1<br/>mv_drug_master<br/>mv_drug_dur_combo<br/>mv_drug_code_packages"]
    G2["gold Step 2<br/>mv_dur_ingr_drugs<br/>mv_drug_flags"]
    CACHE["Redis 8.2<br/>INCR yak:cache:ver"]
    D & W & M & E --> G1 --> G2 --> CACHE
```

| 계층 | CLI 명령어 | 권장 시각 (KST) | 핵심 목적 | 삭제 · 폐지 방식 |
| --- | --- | --- | --- | --- |
| 일간 (`daily`) | `uv run yak sync daily` | 매일 03:00 | 신규·개정·취소 + 긴급 회수 당일 반영 | `recalls` 전량 Soft Delete |
| 주간 (`weekly`) | `uv run yak sync weekly` | 매주 일 04:00 | 지연 신약·취소 보정(`List-Diff`) + 주성분 백필 + 부가/DUR 전량 | 단건 재확인 Soft Delete + WAP 가드 |
| 월간 (`monthly`) | `uv run yak sync monthly` | 매월 2일 05:00 | 심평원 약가·성분·ATC·상병 + 표준코드 + 전체 상병 재매핑 | `hira_dgamt` SCD2 누적, 마스터 Soft Delete |
| 해외 (`external`) | `uv run yak sync external --workers 4 --refresh-days 180` | 매월 첫 토 02:00 | 신규 영문 주성분 수집 + 180일 경과 FDA 라벨 개정 재검증 | `ERROR` 상태 분리 및 캐시 누적 |

---

## 2. 전체 36개 물리 테이블 · 마트별 갱신 매트릭스

| 스키마 | 테이블 / 마트 (총 36종) | 갱신 주기 | 수집 · 갱신 방식 | 비고 |
| --- | --- | --- | --- | --- |
| `ops` | `etl_run_logs`, `etl_watermarks` (2) | 매 배치 | 자동 실행 감사 기록 | WAP 급감 가드 기준 |
| `src` | `mfds_drugs` (1) | 일간 + 주간 | 일간 증분 + 주간 `List-Diff` | 공식 XML `<table>` 보존 + PDF URL 정규화 |
| `src` | `mfds_drug_prmsn_list` (1) | 주간 | 전량 스캔 + Soft Delete | `List-Diff` 기준 마스터 |
| `src` | `mfds_drug_main_ingrs` (1) | 일간 + 주간 | 변경분 단건 + 30일 0건 백필 | 특수문자 안전 폴백 |
| `src` | `mfds_drug_recalls` (1) | 일간 + 주간 | 전량 스캔 (~3초) + Soft Delete | 긴급 회수 당일 반영 |
| `src` | `mfds_drug_idents`, `mfds_drug_guides`, `mfds_drug_bioeq`, `mfds_drug_comp` (4) | 주간 | 전량 스캔 + Soft Delete | 식약처 부가 4종 |
| `src` | `mfds_dur_*` (8) | 주간 | 전량 스캔 + Soft Delete | 식약처 DUR 8종 (병용금기 포함) |
| `src` | `hira_dgamt` (1) | 월간 | 월간 증분 / 분기 전량 | SCD Type 2 약가 시계열 보존 |
| `src` | `hira_ingr_master`, `hira_atc_master`, `hira_disease_master` (3) | 월간 | 전량 스캔 + Soft Delete | 심평원 마스터 3종 |
| `src` | `kpis_standard_codes` (1) | 월간 | 스트리밍 전량 + Soft Delete | UTF-8/CP949 자동 감지 + 미갱신 파일 경고 |
| `src` | `ext_ingr_global_map`, `ext_ingr_monographs` (2) | 월간 (해외) | 신규 + `--refresh-days` 재검증 | 비독점 RxNorm + OpenFDA |
| `core` | `drug_sections`, `drug_ingredients`, `drug_materials` (3) | 일간 + 주간 | 변경 품목 부분 재파싱 + Stale Pruning | `content_html` 살균 표 포함 |
| `core` | `drug_disease_links` (1) | 일/주/월 | 부분 + 월간 전량 재매핑 | 형태소·부정 접두어 가드 적용 |
| `core` | `drug_monograph_links`, `ingr_monograph_summaries` (2) | 일/주/해외 | 브리지 재구축 + 선택적 국문 요약 | |
| `gold` | `mv_drug_master`, `mv_drug_dur_combo`, `mv_drug_code_packages` (3) | 매 배치 종료 | `REFRESH CONCURRENTLY` | Step 1 (독립 선행) |
| `gold` | `mv_dur_ingr_drugs`, `mv_drug_flags` (2) | 매 배치 종료 | `REFRESH CONCURRENTLY` | Step 2 (후행 의존) + `INCR yak:cache:ver` |

---

## 3. 권장 운영 Cron (`flock -w 1800` 순차 대기)

```cron
SHELL=/bin/bash
PATH=/usr/local/bin:/usr/bin:/bin
YAK_DIR=/path/to/yak
UV=/usr/local/bin/uv

0 2 1-7 * 6 cd "$YAK_DIR" && mkdir -p logs/cron && flock -w 1800 /tmp/yak_sync.lock "$UV" run yak sync external --workers 4 --refresh-days 180 --limit 400 >> logs/cron/external_$(date +\%Y\%m).log 2>&1
0 3 * * *   cd "$YAK_DIR" && mkdir -p logs/cron && flock -w 1800 /tmp/yak_sync.lock "$UV" run yak sync daily >> logs/cron/daily_$(date +\%Y\%m).log 2>&1
0 4 * * 0   cd "$YAK_DIR" && mkdir -p logs/cron && flock -w 1800 /tmp/yak_sync.lock "$UV" run yak sync weekly >> logs/cron/weekly_$(date +\%Y\%m).log 2>&1
0 5 2 * *   cd "$YAK_DIR" && mkdir -p logs/cron && flock -w 1800 /tmp/yak_sync.lock "$UV" run yak sync monthly >> logs/cron/monthly_$(date +\%Y\%m).log 2>&1
```
