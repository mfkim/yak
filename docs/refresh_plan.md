# yak 운영 데이터 갱신계획서 (Refresh Plan)

> **최종 동기화:** 2026-12-17 16:51:07 KST · 물리 테이블 42종 + 마트 5종 = 47종 무중단 배치 검증 완료

| 계층 | CLI 명령어 | 권장 시각 (KST) | 수집 · 갱신 범위 |
| --- | --- | --- | --- |
| 일간 (`daily`) | `uv run yak sync daily` | 매일 03:00 | 허가 변경·신규 증분 + 단건 주성분 + 회수·판매중지 + **공급부족 보고** + 안전성 서한 + 부분 파싱/매핑 + `gold` 마트 갱신 |
| 주간 (`weekly`) | `uv run yak sync weekly` | 매주 일 04:00 | 허가목록 `List-Diff` + 부가 4종 + 품목 DUR 7종 + 성분 병용금기 + **성분 DUR 정량규칙 6종** + 회수·**공급부족**·**행정처분(+브리지)**·서한·묶음·특허·재평가 + `gold` 마트 갱신 |
| 월간 (`monthly`) | `uv run yak sync monthly` | 매월 2일 05:00 | 심평원 약가(SCD2) + 성분약효 + ATC + 상병마스터 + 의약품표준코드 + **생산·수입·공급중단 보고대상(odcloud 최신 UDDI 자동 탐색)** + 전체 상병 재매핑 + `gold` 마트 갱신 |
| 해외 (`external`) | `uv run yak sync external --workers 4 --refresh-days 180` | 매월 첫 토 02:00 | NIH RxNorm(비독점) + FDA openFDA 19섹션 모노그래프 증분/재검증 + `gold` 마트 갱신 |
