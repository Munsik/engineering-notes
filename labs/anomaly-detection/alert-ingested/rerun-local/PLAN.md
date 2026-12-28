# 로컬 9.6.0 반복 계획 (실행 전 작성, 2026-12-26)

[ml/anomaly-detection/06](../../../../src/content/docs/ml/anomaly-detection/06-operations.md)의 규칙 실행 사례는 두 가지다. 2026-12-14 Elastic Cloud Hosted 9.6.0 실습 한 번([요약](../results/ech-9.6.0.json))과, 한 로컬 클러스터에서 두 job(`timed-1`, `timed-2`)에 같은 입력을 넣은 replay([timing.json](../../../replay/results/timing.json))다. 서로 독립인 로컬 환경 두 개(매번 새 컨테이너와 빈 데이터, Elasticsearch·Kibana 9.6.0 이미지, trial 라이선스)에서 각각 한 번씩 반복한다. 각 회차의 원 응답(`.ml-anomalies-*` bucket 결과, `.kibana-event-log-*`의 규칙 실행 기록, 규칙 조회)을 보존한다. 원본 `labs/replay/results/timing.json`은 덮어쓰지 않는다.

## A. ECH 실습 반복 (`gen_ad.py`, `03-rules.console`)

ECH 조작 시각(생성기 now 기준): job 생성·open·datafeed 시작 +9:50, rule1 생성 +12:42, ML saved object 초기화와 rule2 생성 +21:00, spike2·spike3 입력 +45:00, rule3 생성 +66:52, rule4 생성 +72:41, 수집 +97:00. ECH에서 spike 입력 시각은 기록되지 않아 spike2 시작(+57분 전후) 전으로 정했다.

기대값(행동 수준):

1. ES API로 만든 job은 Kibana ML saved object 초기화 전까지 규칙 실행이 `No known job with id`로 실패하고, 초기화 뒤 다음 실행부터 성공한다.
2. 처음 성공한 실행은 lookback으로 과거 이상 버킷(severity 50 이상)에 경보를 열고, 다음 실행에서 그 경보가 `recovered`가 된다. 같은 버킷이 lookback 안에 있어도 다시 열리지 않는다.
3. spike2 버킷 결과가 기록된(`event.ingested`) 뒤 첫 실행에서 경보가 열리고 다음 실행에서 `recovered`가 된다.
4. 재정규화로 과거 버킷 점수가 바뀌어도 그 버킷의 `event.ingested`는 바뀌지 않는다.
5. alert delay 2인 1분 규칙(rule3)과 5분 규칙(rule4)은 연속 이상 버킷에 대해 다르게 반응할 수 있다. ECH에서는 rule4만 spike3로 경보를 열었다. 이 항목은 실행 시점에 민감하므로 결과가 ECH와 다르면 편차로 기록하고 본문의 해당 설명을 다시 심사한다.

점수와 시각은 ECH와 같지 않을 수 있다(입력은 같은 seed지만 시각 기준이 다르다). 점수는 편차로 적는다.

## B. replay 반복 (`timing.py`와 같은 입력과 규칙)

1,440건(1분 간격, 15분 900 ms)을 두 job에 넣고 job마다 alert delay 1·2 규칙을 둔다. 기대값: 세 버킷(급증 구간)이 기준 25 이상이고, delay 1 규칙은 첫 `event.ingested` 뒤 1분 안팎에 경보를 열며, delay 2 규칙은 경보를 열지 않는다.

## 철회 기준

A의 1~4, B의 기대값 중 하나라도 두 로컬 회차 중 한 번이라도 반대로 나오면 본문의 해당 문장을 "ECH 9.6.0 한 번의 관측" 또는 관측 범위로 좁히고 로컬 결과를 함께 적는다. 두 로컬 회차끼리 엇갈리면 결론을 보류하고 C12를 P로 둔다.
