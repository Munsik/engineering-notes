# 원본으로 확인할 수 있는 범위 / Limits of the trial records

2026-12-20 KST · [기존 원본과 재현 절차 / Existing evidence](../../../planning/reviews/evidence-103/technical.tsv) · [검산 / Checks](verify.py)

## 보안 탐지 01 / Detection design

[사례 20건 / Cases](../../security-detection/results.csv) · [검색 1 / Query 1](../../replay/results/kql1.json) · [검색 2 / Query 2](../../replay/results/kql2.json) · [예약 룰 / Scheduled alerts](../../replay/results/siem.json)

피해 10건과 나머지 10건에 같은 조건을 적용했다. 승인 범위 불일치만 보면 정탐 7건, 오탐 1건이다. 15분 안에 같은 파일을 읽어야 한다는 조건을 더하면 정탐이 3건으로 줄고 오탐은 1건이다. 승인 불일치 또는 개인 저장소 반출 금지 위반을 조사하면 정탐 8건, 오탐 1건이다. 정밀도는 8/9, 재현율은 8/10이다.

I5는 승인 조회 장애로 기본 실습에서는 추가 확인 대상이다. 예외 없는 금지 조건을 적용한 예약 룰에서는 즉시 조사한다. 9.6.0 Trial의 두 새 인덱스에 같은 20건을 넣었다. 1분 주기, 최근 15분 조회, 외부 동작 없는 룰 4개가 만든 경보의 원본 문서 ID를 두 검색 결과의 원본 ID와 대조했다. 두 회차 모두 즉시 조사 9건과 추가 확인 2건의 ID가 일치했다. 알림 수신과 실제 피해 예방은 검증하지 않았다.

With ten losses and ten other attempts, approval mismatch caught seven losses and produced one false alarm. Requiring a linked read within 15 minutes reduced that to three detections with the same false alarm. Adding the unconditional ban as an alternative to mismatch caught eight losses, with precision 8/9 and recall 8/10. The original exercise sends I5 to review when approvals are unavailable. The scheduled rule with the ban investigates I5 immediately. Four one-minute rules with 15-minute lookbacks and no actions ran on two fresh 9.6.0 Trial indices. Both runs matched the nine immediate and two review IDs from KQL. This cannot establish notification receipt or loss prevention.

## 합계에서 복원할 수 없는 값 / Missing observations

| 원고 / Article | 남은 원본 / Surviving evidence | 다시 계산할 수 없는 값 / Missing detail |
| --- | --- | --- |
| [탐지 02 / Notifications](../../detection/silencing/results/ech-9.6.0.json) | rep1 서비스·분 조합 90개, 통지 호출 97회 / 90 occupied bins, 97 calls | 호출별 수신 시각과 중복 여부 / Receipt time and duplication per call |
| [검색 06 / Retrieval](../../search/retrieval-layer/results/ech-9.5.5.json) | 36회 중 정렬한 19번째 / 19th sorted time out of 36 | 18번째 값 및 두 값의 평균 / 18th observation and midpoint |
| [검색 11 / Traces](../../search/agent-traces/results/ech-9.6.0.json) | 대화 150건의 대시보드 집계 / Dashboard summary of 150 conversations | 대화별 지연과 p95 재계산 / Durations needed to recompute p95 |

[알림 반례 / Notification counterexample](../notifications.py) · [새 검색 수집기 / Updated collector](../../search/retrieval-layer/run_in_kibana.js) · [기록 재조회 / Trace recheck](../../search/agent-traces/results/recheck-9.6.0.json)

## 이번에 별도로 실행한 비교 / Separate local observations

Rancher Desktop에서 Elasticsearch 9.6.0 Basic 노드를 한 대씩 새로 띄워 두 번 실행했다. 회차마다 CPU 2개, 메모리 2,160 MiB, 힙 768 MiB, 외부 연결과 공개 포트 없이 시작 확인 후 요청 83개를 기록했다. 아래는 결과 요약이다. [1회차](../observations/run1.jsonl), [2회차](../observations/run2.jsonl), [입력과 재실행 방법](../observations/README.ko.md), [검산](../observations/check.py)을 함께 공개한다. 이전 실행 자료를 대신하거나 원본 확인 조건을 닫는 데 사용하지 않는다.

Two clean Elasticsearch 9.6.0 Basic runs on Rancher Desktop used two CPUs, 2,160 MiB RAM, 768 MiB heap, no external network or published ports and 83 requests each after startup. These are summaries. See [run 1](../observations/run1.jsonl), [run 2](../observations/run2.jsonl), [inputs and instructions](../observations/README.md) and [recalculation](../observations/check.py). They cannot replace the historical records or close the raw evidence requirement.

- [검색 입력 / Corpus](../../search/retrieval-layer/corpus.json) · Nori, 65 sections, 36 questions, one primary, no replica. Alternate heading boosts 1 and 2, reversing the order between runs. Top one increased from 30 to 31 and MRR@10 from 0.8912 to 0.9014 both times. Question 19 rose from 2 to 1, while 20 fell from 4 to 5 and 23 from 3 to 4. Both server medians were 3 ms. Client medians including Docker exec and curl were 53.405 vs 54.547 ms and 51.704 vs 51.458 ms. The faster setting changed. No EIS inference ran.
- [알림 집계 / Notifications](../notifications.py) · Moving seven synthetic records by a minute leaves 97 rows and 90 service-minute combinations in both histories. Minute 54 held eight rows in one history and four in the other. Both runs agreed. No messages were sent.
- 대화별 지연 / Duration · Assign 100 synthetic conversations durations of 100 to 10,000 ms in 100 ms steps. Record the longest duration on 20 rows. Both runs gave a nearest-rank p95 of 9,500 ms for 100 conversations and 10,000 ms for 119 rows. Elasticsearch returned buckets. Python selected the sorted value at the ceiling of 95% of the count, starting at one. This does not identify the dashboard algorithm.
