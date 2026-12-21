# yak 운영 데이터 갱신계획서 (Refresh Plan & Runbook)

<!-- SYNC:META:START -->
> **최종 동기화:** 2026-12-21 22:06:43 KST · 물리 테이블 42종 + 마트 5종 = 47종 무중단 배치 검증 완료
<!-- SYNC:META:END -->

---

## 1. 정기 무인 배치 스케줄 및 실행 흐름

```mermaid
flowchart LR
    LOCK["PG Advisory Lock<br/>pg_try_advisory_lock"] --> FETCH["공공 API 수집<br/>Bronze JSONL.gz 저장"]
    FETCH --> GUARD["4중 무결성 가드<br/>WAP · 95% 완수 · 50% 변환 · List-Diff"]
    GUARD --> UPSERT["src Hash-Diff Upsert<br/>Zero-WAL · Soft Delete"]
    UPSERT --> CORE["core 파생 5단계<br/>파싱 · KCD · 서한 · 처분 · FDA"]
    CORE --> MV1["gold Step 1 CONCURRENTLY<br/>master · dur_combo · packages"]
    MV1 --> MV2["gold Step 2 CONCURRENTLY<br/>dur_ingr_drugs · flags"]
    MV2 --> CACHE["Redis yak:cache:ver INCR<br/>O(1) 캐시 무효화"]
```

| 계층 | CLI 명령어 | 권장 시각 (KST) | 수집 · 갱신 범위 |
| --- | --- | --- | --- |
| 일간 (`daily`) | `uv run yak sync daily` | 매일 03:00 | 허가 변경·신규 증분(`lookback=2일`) + 단건 주성분 + 회수·판매중지 + 공급부족 보고 + 안전성 서한(+브리지) + 변경 품목 부분 파싱/매핑 + `gold` 마트 갱신 |
| 주간 (`weekly`) | `uv run yak sync weekly` | 매주 일 04:00 | 허가목록 `List-Diff` + 주성분 30일 누락 백필 + 부가 4종 + 품목 DUR 7종 + 성분 병용금기 + 성분 DUR 정량규칙 6종 + 회수·공급부족·행정처분(+브리지)·서한·묶음·특허·재평가 + `gold` 마트 갱신 |
| 월간 (`monthly`) | `uv run yak sync monthly` | 매월 2일 05:00 | 심평원 약가(SCD2) + 성분약효 + ATC + 상병마스터 + 의약품표준코드 + 생산·수입·공급중단 보고대상(`odcloud` 최신 UDDI 자동 탐색) + 전체 상병 재매핑 + `gold` 마트 갱신 |
| 해외 (`external`) | `uv run yak sync external --workers 4 --refresh-days 180` | 매월 첫 토 02:00 | NIH RxNorm(비독점) + FDA openFDA 19섹션 모노그래프 증분/재검증 + `gold` 마트 갱신 |
| 파생 재구축 (`core`) | `uv run yak sync core` | 로직 변경 시 | 비정형 허가 파싱 + KCD-8 상병 매핑 + 안전성 서한·행정처분·모노그래프 링크 5단계 전체 재구축 + `gold` 마트 갱신 |

---

## 2. 데이터 무결성 4중 가드 & 동시 실행 차단

| 보호 계층 | 적용 위치 | 동작 기준 및 차단 효과 |
| --- | --- | --- |
| **1. WAP 급감 가드** | `yak.ops.RunContext.assert_wap_safe` | `ops.etl_watermarks.last_api_total` 대비 허용치(`wap_max_drop_ratio`) 초과 급감 시 `ROLLED_BACK` 기록 후 적재·삭제 즉시 중단 |
| **2. 수집 완수율 · Zero-Transform 가드** | `yak.etl.runner.run_datagokr_full` | API `totalCount` 대비 실수집 95% 미만 또는 원본 대비 변환 통과 50% 미만(응답 스키마 변경 의심) 시 Soft Delete 차단 |
| **3. 주간 List-Diff 안전장치** | `yak.etl.mfds_permit.sync_drugs_list_diff` | 삭제 후보 상한(500건) 검증 + 단건 허가 상세 API 재확인 후 확정된 품목만 Soft Delete |
| **4. Advisory Lock + 2단계 무중단 갱신** | `yak.ops.pipeline_lock` · `yak.cli.refresh_matviews` | PostgreSQL 세션 단위 `pg_try_advisory_lock`(동일 프로세스 재진입 허용, 외부 프로세스 동시 실행 즉시 `PipelineLockError` 차단) 하에 Step 1 → Step 2 `CONCURRENTLY` 갱신 후 Redis `yak:cache:ver` `INCR` |

---

## 3. 운영 · 장애 복구 런북 (Runbook)

```bash
# 1) 현재 적재 상태 및 최근 배치 이상 여부 확인
uv run yak status

# 2) 특정 원천만 재수집하거나 특정 소스를 제외하고 국내 전량 실행
uv run yak sync full-domestic --only mfds_drug_recalls,mfds_admin_dispositions
uv run yak sync full-domestic --skip mfds_drugs,mfds_drug_patents

# 3) 파싱·매핑 로직 변경 후 core 5단계만 재구축 (+ gold 자동 갱신)
uv run yak sync core

# 4) gold DDL 수정 반영 후 권한 복원 및 캐시 무효화
uv run yak init-db
uv run yak refresh --quiet

# 5) 외부 API 일시 오류(ERROR) 상태의 해외 모노그래프 토큰만 재시도
uv run yak sync external --retry-errors --workers 4
```

> **장애 대응 원칙:** `WapViolationError`가 발생하면 기존 `src`/`gold` 데이터는 그대로 보호됩니다. `ops.etl_run_logs`의 `error_message`와 `data/bronze/` 원본 JSONL.gz를 먼저 확인해 공공 API 장애인지 스키마 변경인지 판별한 뒤 재실행합니다.

### 무인 스케줄러 & 장애 알림 연동
- **공용 실행 래퍼:** `scripts/run_batch.sh <daily|weekly|monthly|external>` — `logs/batch_<mode>_YYYYMMDD_HHMMSS.log` 기록 및 30일 초과 로그 자동 정리.
- **스케줄러 템플릿:**
  - `systemd timer`: `deploy/systemd/yak-sync@.service` + `yak-sync-{daily,weekly,monthly}.timer`
  - `cron`: `deploy/cron.example`
- **실패 / WAP 차단 알림 (옵션):** `.env`에 `ALERT_WEBHOOK_URL`(Slack · Discord · 범용 JSON Webhook)을 설정하면 `etl_run`이 `ROLLED_BACK`(WAP 급감 차단) 또는 `FAILED` 발생 시 자동 알림을 발송합니다(미설정·네트워크 장애 시 Fail-Open).

---

<!-- SYNC:BATCH_SNAPSHOT:START -->
## 4. 최근 성공 배치 스냅샷 (`ops.etl_run_logs` 기준 · 36개 활성 소스)

| 스키마 | 소스명 | 모드 | 최근 완료 시각 (KST) | 수집 | 신규 | 갱신 |
| --- | --- | --- | --- | ---: | ---: | ---: |
| `core` | `drug_admin_disposition_links` | `weekly` | 2026-12-20 21:29 | 101 | 0 | 0 |
| `core` | `drug_monograph_links` | `weekly` | 2026-12-20 21:29 | 16 | 0 | 0 |
| `core` | `drug_safety_letter_links` | `weekly` | 2026-12-20 21:29 | 20,682 | 2 | 164 |
| `core` | `link_drug_diseases` | `weekly` | 2026-12-20 21:29 | 42 | 6 | 36 |
| `core` | `parse_mfds_text` | `weekly` | 2026-12-20 21:29 | 510 | 0 | 88 |
| `src` | `ext_ingr_monographs` | `full` | 2026-12-11 00:35 | 1,511 | 1,234 | 55 |
| `src` | `hira_atc_master` | `full` | 2026-12-10 19:34 | 21,967 | 21,967 | 0 |
| `src` | `hira_dgamt` | `full` | 2026-12-10 20:15 | 94,433 | 10,433 | 0 |
| `src` | `hira_disease_master` | `full` | 2026-12-10 19:34 | 44,846 | 44,846 | 0 |
| `src` | `hira_ingr_master` | `full` | 2026-12-10 21:00 | 60,910 | 60,901 | 0 |
| `src` | `hira_std_code_master` | `monthly` | 2026-12-15 23:12 | 312,086 | 312,086 | 0 |
| `src` | `hira_supply_report_targets` | `full` | 2026-12-18 22:11 | 3,194 | 3,194 | 0 |
| `src` | `mfds_admin_dispositions` | `weekly` | 2026-12-20 21:25 | 511 | 1 | 0 |
| `src` | `mfds_drug_bioeq` | `weekly` | 2026-12-20 21:22 | 12,053 | 0 | 5 |
| `src` | `mfds_drug_bundles` | `weekly` | 2026-12-20 21:25 | 16,265 | 9 | 14 |
| `src` | `mfds_drug_comp` | `weekly` | 2026-12-20 21:22 | 3,345 | 0 | 1 |
| `src` | `mfds_drug_domestic_patents` | `weekly` | 2026-12-20 21:25 | 6,034 | 7 | 1,303 |
| `src` | `mfds_drug_guides` | `weekly` | 2026-12-20 21:21 | 4,751 | 0 | 13 |
| `src` | `mfds_drug_idents` | `weekly` | 2026-12-20 21:21 | 25,555 | 4 | 75 |
| `src` | `mfds_drug_main_ingrs` | `weekly` | 2026-12-20 21:19 | 64 | 32 | 0 |
| `src` | `mfds_drug_patents` | `weekly` | 2026-12-20 21:28 | 188,972 | 0 | 2,289 |
| `src` | `mfds_drug_prmsn_list` | `weekly` | 2026-12-20 21:17 | 42,653 | 15 | 67 |
| `src` | `mfds_drug_recalls` | `weekly` | 2026-12-20 21:25 | 958 | 0 | 0 |
| `src` | `mfds_drug_revaluations` | `weekly` | 2026-12-20 21:29 | 55,848 | 5 | 28 |
| `src` | `mfds_drugs` | `weekly` | 2026-12-20 21:18 | 23 | 0 | 23 |
| `src` | `mfds_dur_age` | `weekly` | 2026-12-20 21:22 | 2,784 | 129 | 6 |
| `src` | `mfds_dur_dosage` | `weekly` | 2026-12-20 21:24 | 6,397 | 36 | 8 |
| `src` | `mfds_dur_duration` | `weekly` | 2026-12-20 21:24 | 525 | 0 | 1 |
| `src` | `mfds_dur_efficacy_dup` | `weekly` | 2026-12-20 21:24 | 7,094 | 5 | 17 |
| `src` | `mfds_dur_elderly` | `weekly` | 2026-12-20 21:23 | 2,298 | 0 | 3 |
| `src` | `mfds_dur_ingr_combo` | `weekly` | 2026-12-20 21:24 | 2,162 | 350 | 9 |
| `src` | `mfds_dur_ingr_rules` | `weekly` | 2026-12-20 21:25 | 3,136 | 13 | 0 |
| `src` | `mfds_dur_pregnancy` | `weekly` | 2026-12-20 21:23 | 16,108 | 6,451 | 89 |
| `src` | `mfds_dur_split` | `weekly` | 2026-12-20 21:24 | 2,192 | 1 | 3 |
| `src` | `mfds_safety_letters` | `weekly` | 2026-12-20 21:25 | 322 | 0 | 0 |
| `src` | `mfds_supply_shortages` | `weekly` | 2026-12-20 21:25 | 722 | 0 | 0 |
<!-- SYNC:BATCH_SNAPSHOT:END -->
