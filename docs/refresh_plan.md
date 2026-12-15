# yak 운영 데이터 갱신계획서 (Refresh Plan)

> **최종 동기화:** 2026-12-16 00:35:31 KST · `src/yak/cli.py` 및 PostgreSQL 18 실DB(물리 테이블 37 + 마트 5 = 42종) 검증 완료
> **한 줄 요약:** 국내 정식 Open API 원천 26종 · 해외 비독점 모노그래프 2종 · 파생 `core` 7종 · `gold` 마트 5종을 **수동 CSV 다운로드 없이 100% 무인 REST API 4계층 주기(일간·주간·월간·해외)**로 갱신합니다.

---

## 1. 4계층 완전 무인 갱신 스케줄

| 계층 | CLI 명령어 | 권장 시각 (KST) | 수집 · 갱신 범위 |
| --- | --- | --- | --- |
| 일간 (`daily`) | `uv run yak sync daily` | 매일 03:00 | 허가 변경(2일)+신규(7일) 증분 + 단건 주성분 + **긴급 회수 & 안전성 서한 전량** + `core` 부분 재파싱 + 마트 갱신 |
| 주간 (`weekly`) | `uv run yak sync weekly` | 매주 일 04:00 | 허가목록 전량(`List-Diff`) + 주성분 30일 백필 + 부가 4종 + DUR 8종 + **묶음의약품 · 등재특허 2종 · 재평가 · 안전성 서한 전량** + 마트 갱신 |
| 월간 (`monthly`) | `uv run yak sync monthly` | 매월 2일 05:00 | 심평원 약가(SCD2) + 성분약효 + ATC 매핑 + KCD-8 상병마스터 + **심평원 약가마스터 의약품표준코드 API(최신 UDDI 자동 탐색)** + 전체 상병 재매핑 + 마트 갱신 |
| 해외 (`external`) | `uv run yak sync external --workers 4 --refresh-days 180` | 매월 첫 토 02:00 | 신규 영문 주성분 + 180일 경과 성분의 비독점 NIH RxNorm · FDA openFDA 모노그래프 갱신 |

---

## 2. 권장 운영 Cron (`flock -w 1800` 순차 대기)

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
