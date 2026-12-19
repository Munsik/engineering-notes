# Elasticsearch 9.6.0 · 표시값과 실제 결과 / Response checks

[실행 코드 / Requests](cases.py) · [1회 / Run 1](run1.ndjson) · [2회 / Run 2](run2.ndjson) · [환경과 명령 / Reproduction](../README.md#repeat)

| 행 / Lines | 확인한 조건 | Both runs |
|---|---|---|
| 4–5 | 프로세서 2개, 노드 및 클러스터 설정 | Search 4 threads / queue 4,000. Write and write coordination 2 / 10,000 each. Ingest limits 10,000 / 1mb / 25mb. Maximum open jobs 512. |
| 6–7 | 15분 count, bucket당 host 500, 전체 host 500 → 5,000 | Model memory estimate 26mb → 167mb. No training or native memory measurement. |
| 8–17 | 기본 pipeline, 하위 pipeline, ID 누락, 형식 오류 | Substituting the parent wrote new to the simulated marker. Substituting its child left original. All four simulations returned 200. Two carried document errors. No documents persisted until the control write. |
| 18–26 | 동시각 3건, 페이지당 1건, PIT 유지 | First page returned [1764000000000, 0]. Full cursor returned ID 2. Timestamp alone returned zero hits on the page, HTTP 200 and total matches 3. |

처음에는 시각만 넘기면 HTTP 400이 올 것으로 예상했습니다. 준비 실행에서 200과 빈 페이지를 관측한 뒤 이 동작이 반복되는지 확인했습니다. 새로운 환경에서 두 번 확인한 결과를 위에 기록했습니다. PIT 식별자는 이미 폐기된 단일 노드의 값입니다.

The first probe contradicted our expected HTTP 400. The two recorded runs test repeatability of that observation. The offline verifier checks observed settings and estimates as regression values. PIT IDs expired with the isolated nodes. Never hard-code a cursor from an example.
