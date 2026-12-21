# 이상 탐지 10 운영 루프 검토

## 2026-12-22 수정 전 계획

대상은 야간 배치 예외를 승인할 당직 책임자 한 명이다. 기준은 b91346b098efa45b38031f8f301ee0a7832d1a11의 한영 원고·색인, 05 컬렉션 5-1-10, 공통 체크리스트와 보완 기준이다.

1. 새벽 배치 경보만 빼려다 낮 장애도 숨기지 않을까?
2. 처리율이 올랐는데 당직자가 실제로 더 많은 경보를 판정했을까?
3. 조사 중인 경보를 어떻게 세고 언제 변경을 철회할까?

05는 예외 수단을 고르고 06은 수집·통지와 알려진 사건을 대조한다. 09의 승인 결과를 받아 10에서 변경을 유지·보류·철회한다. 규모와 배정 문제가 확인되면 11로 넘어간다. 기존 10편의 판단 기준을 고친다.

입력은 ECH 9.5.5의 합성 배치·장애와 9.6.0의 합성 경보·판정이다. 같은 기간과 UUID를 고정하고 판정 한 건만 복제했을 때 완료 경보 수가 그대로여야 한다. 별도로 예외 적용 시간 밖의 동일 호스트 장애와 판정 누락을 반례로 둔다. 출력은 담당자, 기간, 예외 범위, 유효 판정 수, 누락 사건과 철회 사유를 적은 변경 기록이다. 이 검토는 기존 공개 자료 대조다. 운영 사고 감소율, 실제 대응 시간, 다른 배포의 동작이나 새 실행 결과를 추정하지 않는다.

## 공개 근거와 재검토 · 2026-12-22

- [자체 구축](https://www.elastic.co/subscriptions) 각주 5와 [ECH](https://www.elastic.co/subscriptions/cloud) 각주 4는 이상 탐지 기반 경보 규칙의 Platinum·Enterprise 조건을 명시한다. [Troubleshoot workflows](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting)의 Workflows 메뉴 조건은 Enterprise다. Serverless로 확대하지 않았다.
- [Update a job](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)의 custom_rules.actions와 scope, [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)의 Calendars and scheduled events를 대조했다. [기존 실험](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/operating-loop)의 gen_metrics.py, console과 ech-9.5.5.json에서 h07의 02:00 점수 100, 71, 결과 없음과 h12 최고 99.27, h27 최고 94.47을 확인했다. 11월 30일 02:15와 변경 직후 첫 구간은 표에 없다. 서로 다른 설정의 두 작업을 독립 반복으로 세지 않았다.
- [waitForInput](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input)의 response와 respondedBy, [Index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)의 op_type, [LOOKUP JOIN](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join)의 복수 일치 행을 대조했다. [중복 실험](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting)의 두 응답에서 행·판정·ID는 (3,2,3)에서 (4,3,3)이다. [판정 실험](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)의 verdict1과 verdict2는 각각 완료 3/5, 완료 중 정탐 2/3, 중앙값 2분이고 pending은 완료 0건이다. 기존 결과 재검산이며 실제 응답 시간이나 효과 연구가 아니다.
- [Alerts](https://www.elastic.co/docs/explore-analyze/alerting/alerts/view-alerts)의 목록 필터와 화면 표시를 구분했다. [Agent Builder](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder)의 사전 설정과 시험 그룹을 확인했다. 12월 20일 조회 0건은 과거 시험의 처리량 근거에서 제외했다.

## 반증과 미결 · 2026-12-22

- 시니어 운영자 관점에서 24시간 합계만으로 연속성을 판단할 수 없다. 두 판 모두 시각 간격과 임계값 확인을 추가했다. 09의 조치와 10의 판정도 분리했다. 재시도 순서가 모호하면 집계를 보류한다.
- 당직 책임자는 다른 호스트에서 장애를 잡았다는 이유로 예외를 승인할 수 있다. 양쪽 모두 승인 범위 밖 같은 호스트와 범위 안 다른 호스트를 각각 점검하고 필수 경보가 사라지면 철회하도록 바꿨다. 이 반례와 저장 재시도, 계획 작업 분모는 새 실행으로 검증하지 않았다.
- 한영 기존 외부 URL과 코드 블록, 핵심 판단 한 곳과 진입점 두 곳을 대조했다. 시리즈 색인의 다음 bucket 표현도 관측 범위로 좁혀야 한다. 새 실행, 별도 독해, 최종 화면·출판 검사는 남는다.

## 통합 검토 · 2026-12-22

- V01 ml/anomaly-detection/10-operating-loop.md main 8261b4a과 PR b91346b, 열린 #101·102와 별도 작업 중인 경로를 대조했다. 한영 색인과 본문, 컬렉션 기획, 출처와 양 언어 문체·용어, 권리 고지를 확인했다. [추가 기준](project-v1.md)의 49개와 54개 차이를 유지한다. 본문 CC BY 4.0과 코드 MIT, 제3자 자료 범위를 공개 시점에 다시 대조한다.
- V02 ml/anomaly-detection/10-operating-loop.md 당직 책임자가 새벽 예외의 적용 범위를 정한다. 위 계획의 세 질문과 05·06·09의 역할을 색인과 대조했다. 기존 10의 변경 기록에 마감과 중복 여부를 더했다.
- V06 ml/anomaly-detection/10-operating-loop.md 승인 범위가 야간뿐이라면 낮 결과까지 건너뛸 수 있는 두 설정을 보류한다. h07의 새벽 결과가 없고 h12의 장애가 보였다는 사실만으로 낮 h07은 검증되지 않는다. 확인되지 않은 낮 장애에 탐지 성공이나 미탐 판정을 붙이지 않았다.
- V10 ml/anomaly-detection/10-operating-loop.md 책임자는 줄어든 조사량을 성과로 볼 수 있다. 현장 검토자는 예외 때문에 경보 자체가 사라지면 판정 원장에서도 빠진다고 반론할 수 있다. 별도 장애 원장이나 승인 시간이 빠지면 보류한다. 같은 입력의 승인 범위 안팎에서 필수 경보가 보존될 때만 재검토한다.

### 기록을 다시 열어 본 결과

[탐지 개요](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection)에서 작업과 이상 결과의 범위를, [시작 안내](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)에서 시간 구간의 주석과 사용자가 남길 설명을 확인했다. [규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 검사 주기와 결과 조건은 담당자 판정과 별개다. 나머지 두 기획 출처는 위 custom rules의 범위·조건과 Agent Builder의 실험 기능이다. [Kibana 9.6.0](https://www.elastic.co/docs/release-notes/kibana)의 #286656과 기능 문서의 고급 설정을 대조했다. 화면 표시나 단일 API의 상태를 전체 워크플로의 제공 조건으로 쓰지 않았다.

과거 ECH 기록에서 h12의 점수 여섯 개는 99 네 개와 81, 53이다. 최초 검산에서 75 이상을 네 개로 가정해 실패했다. 81을 포함하면 다섯 개다. 경보 문서에 값이 네 개였다는 별개 관측을 버킷 수로 쓰지 않는다. 최초 두 밤과 변경 후 02시만 남긴 h07 결과에 따라 색인의 ‘다음 bucket’ 보장도 거뒀다. 두 과거 판정 응답에서는 완료 세 건의 중앙값 2분과 미완료 그룹의 null을 입력에서 재계산했다.

새 비교에서는 마감을 포함하는 [CASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/conditional-functions-and-expressions/case)를 켜고 끄는 것만 바꿨다. 한 건씩의 고정 판정을 둔 A와 B, 판정 없는 C에 대해 최신 판정은 2/3, 1,000ms 이하는 1/3이었다. B가 1ms 늦고 C가 미판정이어서 마감 때 둘 다 보류다. 행 수는 모두 세 개였다. 두 실행에서 ID와 결과 편차는 0이다. 삭제된 작업의 통계나 최초 응답 시각은 복원하지 않았다.

[AlertPro](https://www.sciencedirect.com/science/article/pii/S0167404823004935)는 공격 탐지 경보 우선순위 연구다. 이번 호스트의 야간 예외 적용이나 마감 이후 판정의 효과를 검증하지 않아 수치를 옮기지 않았다. C12·13은 전체 탐지·예약·재시도 원본과 독립 반복이 부족하다.

### 독해와 판정

[처음 응답](batch-loop-first.jsonl)은 010ed6f의 자유 답변, 단답, 설명 순이다. 최초 설명은 한국어 N, 영어 U였다. 판정 기록과 오탐 감소의 관계가 빠져 두 언어의 첫 조치에 당직자 판정과 장애 원장을 명시했다. 재심 자유 답변은 두 언어 모두 대조할 원장을 짚었고 설명은 N·N이었지만 단답은 두 차례 모두 한국어 Y, 영어 N이었다. 경보 감소만으로 오탐 감소를 확정하면 안 되므로 한국어 단답이 어긋나 C26을 다시 연다. [최종 자유 답변](../../../labs/editorial-103/reader/after.jsonl)과 [단답·설명](../../../labs/editorial-103/reader/transfer/)은 형식과 모델을 구별한다. [절 문답](batch-loop-reader.jsonl) 여섯 판정은 모두 [기대값](section-questions.tsv)과 일치했다. 한영 발췌문과 질문 해시가 같아 요점 수정 뒤에는 해당 절 응답을 재사용했다. 대리 모델의 문항별 결과다. 실제 독자의 이해도나 편집 승인을 뜻하지 않는다.

한국어 4d36473과 영어 010ed6f 이후 요점을 한국어 1d0abcf, 영어 c761d9c에서 재심했다. [원전별 조회와 해시](batch-loop-sources.tsv) · [새 합성 비교와 과거 재계산](../../../labs/editorial-103/review-denominators/) · [결정](decisions.tsv). 기존 재현 안내는 main에 두고 원본은 28869e7에 고정했다. 두 언어의 코드와 절별 수치, 부정과 마감 조건, 용어를 대조했다. 본문 자체의 예측과 해설이며 별도 조작식 실습이나 초기화 버튼은 없다.

C06·08·21·42~45의 버전별 예외와 문장별 전수 대조, 모든 연결 대상의 인용 위치 확인은 남았다. V01·02·06·10에 한해 기록한다. V03의 전 경로와 종료 과제, V04·05의 반대 근거와 과거 실험, V07~09의 전체 공개 범위와 독해, V11의 교차 검증은 보류한다. 최종 승인 보류.

### 최종 화면 확인

로컬 빌드에서 한영 320px·1280px 일반 진입과 언어 전환, 표와 본문 이동을 확인했다. 각 언어의 `#key-takeaway`로 바로 들어가도 해당 영역이 화면에 있었고 문서 너비 초과가 없었다. 한영 모두 흐름도 한 개가 그려졌고 이미지 두 장을 디코딩했다. 브라우저 자동 검사다. 실기기나 독자 시험, 배포 검증은 남았다.
