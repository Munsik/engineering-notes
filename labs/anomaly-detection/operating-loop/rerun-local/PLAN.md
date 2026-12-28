# 로컬 9.6.0 반복 계획 (실행 전 작성, 2026-12-27)

[ml/anomaly-detection/10](../../../../src/content/docs/ml/anomaly-detection/10-operating-loop.md)의 실행 사례는 Elastic Cloud Hosted 9.5.5 한 번의 요약([ech-9.5.5.json](../results/ech-9.5.5.json), 원 응답 없음)과, 한 로컬 노드에서 두 번 돌린 판정 집계([labs/replay/verdict.py](../../../replay/verdict.py))다. 9.5.5 Elasticsearch 이미지가 없어 같은 버전으로는 반복할 수 없다. 서로 독립인 로컬 9.6.0 환경 두 곳(매번 새 컨테이너와 빈 데이터, 로컬에 있던 Elasticsearch·Kibana 9.6.0 이미지, trial, 보안 켬, 루프백)에서 각각 한 번씩 실행하고 **다른 버전의 반복**으로 기록한다. 원래 결과 파일은 덮어쓰지 않는다. 원 응답을 모두 보존한다.

## 입력

`gen_metrics.py`의 `samples(start, now)`를 그대로 쓴다(seed 42, host 50대, 14일, 5분). 두 회차 모두 `now = 2026-12-27T01:10:00Z`로 고정해 입력이 같다. ECH는 `now = 2026-11-30T06:10:00Z`였다. 15분 위상(:10)은 같고 하루 중 시각(KST 10:10 대 15:10)은 다르다. 이 차이로 일중 변동 위치와 h12 장애 시각(KST 04:10~05:10)이 ECH와 다르다. 점수는 편차로만 적는다. 첫 구간 끝은 `now - 24h`이고 h07 배치 밤(KST 02:00~02:30) 셋 중 둘이 그 앞, 하나가 뒤에 있다(ECH와 같은 구조).

## A. 변경 반영 시점 (job 네 개)

`operating-loop.console` 정의를 그대로 쓰고 대조 job 둘을 더한다.

| job | 처음 | 첫 구간 뒤 변경 |
| --- | --- | --- |
| J0 `lab-loop-control` (추가) | custom rule 없음 | 없음 |
| J1 `lab-loop-latency` | filter scope custom rule(목록 h99) | filter에 h07 추가, h99 제거(공유 filter) |
| J2 `lab-loop-latency-rule` | custom rule 없음 | `_update`로 scope + `actual > 0` (본문 예시 그대로) |
| J3 `lab-loop-scope-only` (추가) | custom rule 없음 | `_update`로 scope만 |

h99는 입력에 없는 host라 제거는 결과에 영향이 없다. filter 변경은 본문 예시와 같은 요청 하나로 한다.

비교(설정 하나씩):
- C-a J0 대 J1: 예외 유무만 다르다(J1의 rule은 변경 전 아무 host에도 맞지 않는다).
- C-b J1 대 J2: 본문 표 "두 job 같음"의 재현.
- C-c J2 대 J3: `actual > 0` 조건만 다르다.
- C-d J1 대 J3: rule을 처음부터 두었는지, 중간에 넣었는지만 다르다.

기대값(행동):
1. 변경 전 두 밤(02:00, 02:15 KST)의 h07 record가 네 job 모두에 있고 job끼리 점수가 같다.
2. 변경 뒤 셋째 밤 02:00·02:15에 J1·J2·J3은 h07 record가 없다.
3. J0에는 셋째 밤 h07 record가 하나 이상 있다(점수는 낮을 수 있다).
4. 변경 직후 `.ml-notifications-*`에 filter 변경 메시지(`added items: ['h07'], removed items: ['h99']`)와 J2·J3의 `Job updated: [detectors]`가 있다.
5. h12 장애 구간 record가 네 job 모두에 있다(예외 목록 밖 host는 영향 없음).

## B. triage 쿼리

console #9를 J1 결과에 대해 실행하되 `NOW()`를 고정 `now`로 바꾼다. 기대: 첫 행이 h12, criticality high, 최고 점수 90 이상, buckets 5 이상. 다른 행은 criticality가 비어 있다. h27 같은 개별 잡음 행의 재현은 기대하지 않는다.

## C. 경보 규칙과 ILM (Kibana)

원 규칙 본문은 보존되지 않아 요약 값으로 재구성한다: `xpack.ml.anomaly_detection_alert`, job J1, severity 75, resultType record, lookbackInterval 12h, topNBuckets 48, includeInterim false, 1분 간격. 같은 설정에서 topNBuckets만 비운 규칙을 하나 더 둔다(요약 메모의 "기본값으로는 경보 없음"을 한 변수로 시험).

기대: 48 규칙은 h12 경보를 연다. 경보 문서의 `kibana.alert.anomaly_score` 값 개수와 h12의 75 이상 record 수를 각각 적는다. 두 수가 다를 수 있다는 것만 확인 대상이고 "4 대 5"의 재현은 기대하지 않는다. topNBuckets 기본 규칙은 결과를 그대로 적는다(사전 기대 없음, 본문 문장 근거로 쓰지 않음). `GET _ilm/policy/.alerts-ilm-policy`: hot 롤오버(30d 또는 primary 50gb), delete 단계 없음.

## D. 판정 집계 (verdict.py 입력과 쿼리)

`verdict.py`와 같은 입력·매핑·쿼리(console #10, 조회 시각 고정)를 쓰되 연결만 일회용 컨테이너로 바꾼다. 비교마다 index를 새로 만든다.

- V0 원 입력. 기대: `mix` 5·3·2·2.0·60.0·66.7·40.0, `pending` 2·0·0·null·0.0·null·100.0 (alerts, decided, tp, median_wait_min, decided_ratio, tp_ratio, undecided_ratio).
- V1 `mix3`의 unknown 판정만 지움. 기대: V0과 같다.
- V2 `mix4`(판정 없음)에 unknown만 추가. 기대: V0과 같다.
- V3 `mix0`의 true_positive를 planned로만 바꿈. 기대: `mix` decided 3, tp 1, tp_ratio 33.3.
- V4 `pending`에 true_positive 한 건(decided_at 00:01)만 추가. 기대: `pending` alerts 3, decided 1, median 1.0, tp_ratio 100.0.

## 철회 기준

- A의 2가 한 회차라도 반대(J1·J2에 셋째 밤 h07 record)면 본문 변경 반영 문장과 핵심 판단을 "9.5.5 한 번의 관측"으로 좁히고 9.6.0 결과를 함께 적는다.
- A의 3이 반대(J0에도 셋째 밤 record 없음)면 "예외 적용 뒤 결과가 없었다"를 "이 입력에서는 예외와 학습 효과를 구분하지 못했다"로 좁힌다.
- D의 V0~V2가 기대와 다르면 "unknown과 누락은 미완료"와 분모 문장을 다시 심사한다.
- 두 회차끼리 행동이 엇갈리면 결론을 보류하고 C12를 P로 둔다. 점수·건수·경보 값 개수의 차이는 버전·시각 위상 편차로 적는다.
