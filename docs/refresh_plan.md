# yak 운영 데이터 갱신계획서 (Refresh Plan)

> **최종 동기화:** 2026-12-17 09:51:07 KST · `src/yak/cli.py` 및 PostgreSQL 18 실DB(물리 테이블 37 + 마트 5 = 42종) 검증 완료
> **개요:** 국내 정식 Open API 원천 26종 · 해외 비독점 모노그래프 2종 · 파생 `core` 7종 · `gold` 마트 5종을 **수동 파일 다운로드 없이 4계층 주기(일간·주간·월간·해외)**로 무중단 갱신합니다.

---

## 1. 4계층 무인 갱신 스케줄 요약

| 계층 | CLI 명령어 | 권장 시각 (KST) | 수집 · 갱신 범위 |
| --- | --- | --- | --- |
| 일간 (`daily`) | `uv run yak sync daily` | 매일 03:00 | 허가 변경(2일)+신규(7일) 증분 + 단건 주성분 + 긴급 회수·안전성 서한 전량 + 변경 품목 `core` 부분 재파싱/재매핑 + `gold` 마트 무중단 갱신 |
| 주간 (`weekly`) | `uv run yak sync weekly` | 매주 일 04:00 | 허가목록 전량(`List-Diff` 취소 보정) + 주성분 30일 백필 + 식약처 부가 4종 + DUR 8종 + 묶음·특허·국내특허·재평가·안전성 서한 + `gold` 마트 갱신 |
| 월간 (`monthly`) | `uv run yak sync monthly` | 매월 2일 05:00 | 심평원 약가(SCD2) + 성분약효 + ATC 매핑 + KCD 상병마스터 + 약가마스터 의약품표준코드 API(최신 UDDI 자동 탐색) + 전체 상병 계층 재매핑 + `gold` 마트 갱신 |
| 해외 (`external`) | `uv run yak sync external --workers 4 --refresh-days 180` | 매월 첫 토 02:00 | 신규 영문 주성분 + 180일 경과 기매칭 성분의 NIH RxNorm(비독점) · FDA openFDA 라벨 재검증 + 브리지 재구축 + `gold` 마트 갱신 |

---

## 2. 전체 42개 물리 테이블 · 마트 갱신 매트릭스

| 스키마 | 테이블 / 마트 (총 42종) | 주기 | 수집 · 반영 정책 | 비고 |
| --- | --- | --- | --- | --- |
| `ops` | `etl_run_logs`, `etl_watermarks` (2) | 매 배치 | 실행 감사 기록 및 증분 워터마크 갱신 | WAP 건수 급감(15%) 차단 기준 |
| `src` | `mfds_drugs` (1) | 일간 + 주간 | 일간 증분 + 주간 `List-Diff` 단건 재확인 Soft Delete | XML `<table>` 살균 보존 + PDF URL 현행화 |
| `src` | `mfds_drug_prmsn_list` (1) | 주간 | 전량 스캔 + Soft Delete + WAP 가드 | `List-Diff` 대조 마스터 |
| `src` | `mfds_drug_main_ingrs` (1) | 일간 + 주간 | 변경분 단건 수집 + 최근 30일 누락 백필 | 특수문자 안전 폴백 쿼리 |
| `src` | `mfds_drug_recalls`, `mfds_safety_letters` (2) | 일간 + 주간 | 전량 스캔 + Soft Delete | 긴급 회수 및 안전성 서한·속보 당일 반영 |
| `src` | `mfds_drug_idents`, `mfds_drug_guides`, `mfds_drug_bioeq`, `mfds_drug_comp` (4) | 주간 | 전량 스캔 + Soft Delete + WAP 가드 | 낱알식별 · e약은요 · 생동성 · 대조약 |
| `src` | `mfds_dur_*` (8) | 주간 | 전량 스캔 + Soft Delete + WAP 가드 | 품목 DUR 7종 + 성분 병용금기 |
| `src` | `mfds_drug_bundles`, `mfds_drug_patents`, `mfds_drug_domestic_patents`, `mfds_drug_revaluations` (4) | 주간 | 병렬 전량 스캔 + Soft Delete + WAP 가드 | 위수탁 묶음 · 등재특허 · 국내특허 · 재평가 |
| `src` | `hira_dgamt` (1) | 월간 | 월간 증분 / 분기 전량 업서트 | SCD Type 2 약가·급여 시계열 보존 |
| `src` | `hira_ingr_master`, `hira_atc_master`, `hira_disease_master`, `hira_std_code_master` (4) | 월간 | 전량 스캔(odcloud 최신 UDDI 자동 탐색) + Soft Delete | 표준코드 `remark` 기반 안전상비약 추출 포함 |
| `src` | `ext_ingr_global_map`, `ext_ingr_monographs` (2) | 월간(해외) | 신규 토큰 + `--refresh-days` 순환 재검증 | `/proprietary` · `/rxclass` 차단 |
| `core` | `drug_sections`, `drug_ingredients`, `drug_materials` (3) | 일간 + 주간 | 변경 품목 부분 재파싱 + Stale Pruning | `content_html` 표 보존 |
| `core` | `drug_disease_links` (1) | 일/주/월 | 부분 재매핑 + 월간 전량 재매핑 | 식약처 허가 관용어 복원 + 중복 `.9`/제외문맥 차단 |
| `core` | `drug_safety_letter_links`, `drug_monograph_links`, `ingr_monograph_summaries` (3) | 일/주/해외 | 역색인 브리지 재구축 + 선택적 요약 캐시 | 요약 테이블 0건 시에도 서빙 뷰 정상 동작 |
| `gold` | `mv_drug_master`, `mv_drug_dur_combo`, `mv_drug_code_packages` (3) | 매 배치 종료 | `REFRESH MATERIALIZED VIEW CONCURRENTLY` | Step 1 (독립 선행 갱신) |
| `gold` | `mv_dur_ingr_drugs`, `mv_drug_flags` (2) | 매 배치 종료 | `REFRESH MATERIALIZED VIEW CONCURRENTLY` | Step 2 (후행 의존 갱신) + `INCR yak:cache:ver` |

---

## 3. 권장 운영 Cron (`flock -w 1800` 순차 대기 + 아카이브/백업 보관 주기)

```cron
SHELL=/bin/bash
PATH=/usr/local/bin:/usr/bin:/bin
YAK_DIR=/path/to/yak
UV=/usr/local/bin/uv

# 1) 해외 FDA 모노그래프 증분 및 180일 경과 라벨 재검증 (매월 첫째 토요일 02:00)
0 2 1-7 * 6 cd "$YAK_DIR" && mkdir -p logs/cron && flock -w 1800 /tmp/yak_sync.lock "$UV" run yak sync external --workers 4 --refresh-days 180 >> logs/cron/external.log 2>&1

# 2) 일간 증분 동기화 (매일 03:00)
0 3 * * *   cd "$YAK_DIR" && mkdir -p logs/cron && flock -w 1800 /tmp/yak_sync.lock "$UV" run yak sync daily >> logs/cron/daily.log 2>&1

# 3) 주간 정합성 대조 및 확장 공공데이터 동기화 (매주 일요일 04:00)
0 4 * * 0   cd "$YAK_DIR" && mkdir -p logs/cron && flock -w 1800 /tmp/yak_sync.lock "$UV" run yak sync weekly >> logs/cron/weekly.log 2>&1

# 4) 월간 심평원 약가·표준코드·상병마스터 동기화 (매월 2일 05:00)
0 5 2 * *   cd "$YAK_DIR" && mkdir -p logs/cron && flock -w 1800 /tmp/yak_sync.lock "$UV" run yak sync monthly >> logs/cron/monthly.log 2>&1

# 5) 주간 PostgreSQL 압축 덤프 백업(30일 보관) 및 로컬 브론즈 아카이브 정리(90일 보관) (매주 월요일 02:00)
0 2 * * 1   cd "$YAK_DIR" && mkdir -p backups && docker compose -f compose.yaml exec -T postgres pg_dump -U yak -d yak -Fc -Z 6 > "backups/yak_$(date +\%Y\%m\%d).dump" && find backups -name "yak_*.dump" -mtime +30 -delete && find data/bronze -type f -name "*.jsonl.gz" -mtime +90 -delete
```
