# yak 운영 데이터 갱신계획서 (Refresh Plan)

> **최종 동기화:** 2026-12-18 22:28:51 KST · 물리 테이블 42종 + 마트 5종 = 47종 무중단 배치 검증 완료

## 1. 정기 무인 배치 스케줄

| 계층 | CLI 명령어 | 권장 시각 (KST) | 수집 · 갱신 범위 |
| --- | --- | --- | --- |
| 일간 (`daily`) | `uv run yak sync daily` | 매일 03:00 | 허가 변경·신규 증분 + 단건 주성분 + 회수·판매중지 + 공급부족 보고 + 안전성 서한(+브리지) + 부분 파싱/매핑 + `gold` 마트 갱신 |
| 주간 (`weekly`) | `uv run yak sync weekly` | 매주 일 04:00 | 허가목록 `List-Diff` + 부가 4종 + 품목 DUR 7종 + 성분 병용금기 + 성분 DUR 정량규칙 6종 + 회수·공급부족·행정처분(+브리지)·서한·묶음·특허·재평가 + `gold` 마트 갱신 |
| 월간 (`monthly`) | `uv run yak sync monthly` | 매월 2일 05:00 | 심평원 약가(SCD2) + 성분약효 + ATC + 상병마스터 + 의약품표준코드 + 생산·수입·공급중단 보고대상(odcloud 최신 UDDI 자동 탐색) + 전체 상병 재매핑 + `gold` 마트 갱신 |
| 해외 (`external`) | `uv run yak sync external --workers 4 --refresh-days 180` | 매월 첫 토 02:00 | NIH RxNorm(비독점) + FDA openFDA 19섹션 모노그래프 증분/재검증 + `gold` 마트 갱신 |
| 파생 재구축 (`core`) | `uv run yak sync core` | 로직 변경 시 | 비정형 허가 파싱 + KCD-8 상병 매핑 + 안전성 서한·모노그래프 링크 + `gold` 마트 갱신 |

## 2. 데이터 무결성 4중 가드 & 마트 갱신 규칙

- **WAP 급감 가드:** `ops.etl_watermarks` 직전 성공 건수 대비 비정상 급감 시 적재·삭제를 차단합니다.
- **Zero-Transform 가드:** API 응답이 0건이거나 파싱 결과가 0건이면 기존 데이터를 보호합니다.
- **주간 List-Diff 안전장치:** 삭제 후보 상한(500건) + 단건 허가 상세 API 재확인 후 Soft Delete 처리합니다.
- **2단계 무중단 마트 갱신:** `flock` 상호 배타 실행 하에 Step 1(`mv_drug_master`, `mv_drug_dur_combo`, `mv_drug_code_packages`) → Step 2(`mv_dur_ingr_drugs`, `mv_drug_flags`) 순으로 `REFRESH MATERIALIZED VIEW CONCURRENTLY` 수행 후 Redis `yak:cache:ver`를 `INCR`합니다.

## 3. 최근 성공 배치 스냅샷 (`ops.etl_run_logs` 기준 · 39개 소스)

| 스키마 | 소스명 | 모드 | 최근 완료 시각 (KST) | 수집 | 신규 | 갱신 |
| --- | --- | --- | --- | ---: | ---: | ---: |
| `core` | `drug_admin_disposition_links` | `full` | 2026-12-18 22:11 | 101 | 101 | 0 |
| `core` | `drug_monograph_links` | `daily` | 2026-12-18 22:15 | 69 | 11 | 0 |
| `core` | `drug_safety_letter_links` | `daily` | 2026-12-18 22:15 | 20,696 | 0 | 35 |
| `core` | `link_drug_diseases` | `daily` | 2026-12-18 22:15 | 250 | 58 | 192 |
| `core` | `parse_mfds_text` | `daily` | 2026-12-18 22:15 | 1,718 | 343 | 327 |
| `src` | `ext_atc_classes` | `full` | 2026-12-14 23:24 | 5,330 | 0 | 0 |
| `src` | `ext_ingr_monographs` | `full` | 2026-12-11 00:35 | 1,511 | 1,234 | 55 |
| `src` | `hira_atc_master` | `full` | 2026-12-10 19:34 | 21,967 | 21,967 | 0 |
| `src` | `hira_dgamt` | `full` | 2026-12-10 20:15 | 94,433 | 10,433 | 0 |
| `src` | `hira_disease_master` | `full` | 2026-12-10 19:34 | 44,846 | 44,846 | 0 |
| `src` | `hira_ingr_master` | `full` | 2026-12-10 21:00 | 60,910 | 60,901 | 0 |
| `src` | `hira_std_code_master` | `monthly` | 2026-12-15 23:12 | 312,086 | 312,086 | 0 |
| `src` | `hira_supply_report_targets` | `full` | 2026-12-18 22:11 | 3,194 | 3,194 | 0 |
| `src` | `kpis_standard_codes` | `full` | 2026-12-10 19:36 | 513,841 | 513,841 | 0 |
| `src` | `mfds_admin_dispositions` | `full` | 2026-12-18 22:11 | 513 | 513 | 0 |
| `src` | `mfds_drug_bioeq` | `weekly` | 2026-12-14 19:16 | 12,053 | 0 | 1 |
| `src` | `mfds_drug_bundles` | `full` | 2026-12-16 00:20 | 16,271 | 16,271 | 0 |
| `src` | `mfds_drug_comp` | `weekly` | 2026-12-14 19:16 | 3,345 | 0 | 0 |
| `src` | `mfds_drug_domestic_patents` | `full` | 2026-12-16 00:20 | 8,221 | 6,038 | 1 |
| `src` | `mfds_drug_guides` | `weekly` | 2026-12-14 19:15 | 4,755 | 0 | 28 |
| `src` | `mfds_drug_idents` | `weekly` | 2026-12-14 19:15 | 25,551 | 13 | 150 |
| `src` | `mfds_drug_main_ingrs` | `daily` | 2026-12-18 22:15 | 127 | 55 | 6 |
| `src` | `mfds_drug_patents` | `full` | 2026-12-16 00:25 | 196,720 | 188,972 | 7 |
| `src` | `mfds_drug_prmsn_list` | `weekly` | 2026-12-14 19:12 | 42,670 | 12 | 51 |
| `src` | `mfds_drug_recalls` | `daily` | 2026-12-18 22:15 | 956 | 5 | 0 |
| `src` | `mfds_drug_revaluations` | `full` | 2026-12-16 00:25 | 64,974 | 55,847 | 0 |
| `src` | `mfds_drugs` | `daily` | 2026-12-18 22:14 | 76 | 14 | 62 |
| `src` | `mfds_dur_age` | `weekly` | 2026-12-14 19:16 | 2,770 | 3 | 0 |
| `src` | `mfds_dur_dosage` | `weekly` | 2026-12-14 19:18 | 6,395 | 4 | 3 |
| `src` | `mfds_dur_duration` | `weekly` | 2026-12-14 19:18 | 525 | 0 | 1 |
| `src` | `mfds_dur_efficacy_dup` | `weekly` | 2026-12-14 19:19 | 7,092 | 2 | 11 |
| `src` | `mfds_dur_elderly` | `weekly` | 2026-12-14 19:18 | 2,299 | 0 | 0 |
| `src` | `mfds_dur_ingr_combo` | `weekly` | 2026-12-14 19:19 | 1,840 | 0 | 0 |
| `src` | `mfds_dur_ingr_rules` | `full` | 2026-12-18 22:11 | 3,136 | 3,136 | 0 |
| `src` | `mfds_dur_pregnancy` | `weekly` | 2026-12-14 19:17 | 16,103 | 2 | 125 |
| `src` | `mfds_dur_split` | `weekly` | 2026-12-14 19:19 | 2,193 | 0 | 5 |
| `src` | `mfds_safety_letters` | `daily` | 2026-12-18 22:15 | 322 | 0 | 0 |
| `src` | `mfds_supply_shortages` | `daily` | 2026-12-18 22:15 | 721 | 0 | 0 |
| `src` | `nedrug_item_enrichment` | `daily` | 2026-12-14 19:21 | 2 | 2 | 0 |
