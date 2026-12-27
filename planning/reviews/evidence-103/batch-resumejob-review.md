# 이상 탐지 06 · 경보를 받지 못한 구간의 인계

## 개정 전 계획 · 2026-12-22 13:31:09 KST 착수

- V01 ml/anomaly-detection/06-operations.md 기준 41d92c2e22ddfc7294a6fed4c60373761383e777. [앞선 기록](batch-mlops-review.md)과 [기획](../../collections/05-detection-alerting.md), [한](../../../src/content/docs/ml/anomaly-detection/index.md)·[영](../../../src/content/docs/en/ml/anomaly-detection/index.md) 색인·본문, 원본을 대조한다. main 및 열린 PR·권리 고지 대조는 조정자 기록을 따른다.
- V02 ml/anomaly-detection/06-operations.md 교대 직전 당직자가 정상으로 인계할지 결정한다. 확정 버킷 12개면 최근 한 시간이 확인됐나? 실행이 복구 상태면 장애도 끝났나? 여러 작업의 요약 점수로 어느 작업이 기준을 넘었는지 알 수 있나? 02에서 시간 기준을, 05에서 잡음과 예외를 정했다. 10의 장기 품질 관리와 달리 이번에는 예정된 구간과 실제 처리 범위가 일치하는지 확인한다. 통지 도착 보장이나 실제 장애 복구 판정은 범위 밖이다.
- V03 ml/anomaly-detection/06-operations.md 이상 탐지를 쓸 문제인지 묻는 01에서 출발해 작업의 관측값, 조사 시점 점수, 경보 기준, 조치 결과와 유지·변경 조건을 남기는 시리즈다. 양쪽 색인에서 운영 질문과 06의 대표 경로 및 실습 전 검증 절을 확인했다. 직접 들어오면 실시간 분석이 예정된 구간과 시간대부터 고른다. 구간별 입력·확정 여부·경보·수신 기록과 다음 조사를 교대자에게 넘긴다. 09로 조치 흐름을, 11로 작업 배치와 가시성을 확인한다.

## 원문과 보관값 재검토 · 2026-12-22

- [작업 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)의 failed와 [장애 대응](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)의 강제 정지·종료 절차를 대조했다. 재발만으로 비일시적 장애라고 단정하던 표현을 지웠다. 재시도 전에 입력·로그를 점검한다. [규칙 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 severity 기본 75, 결과 색인 시각과 과거 결과의 조회 범위, 실시간 점검 주기를 대조했다. Model memory limit reached에서 60% 초과 시 soft_limit과 분류 작업의 새 예시 저장 중지를 구별했다. [자체 구축](https://www.elastic.co/subscriptions) 주 5와 [Hosted](https://www.elastic.co/subscriptions/cloud) 주 4의 Platinum·Enterprise는 이상 탐지 기반 경보에 한정한다. 수신처별 권한과 실제 전달은 확인하지 않았다.
- [시작 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)의 시작 포함과 종료 제외를 [범위 조회](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)의 gte·lt에 맞췄다. [02의 기간 권고](../../../src/content/docs/ml/anomaly-detection/02-bucket-span-and-data.md)와 달리 3주 이상이 필수처럼 읽혔다. 서울 시각 자정 기준 8월 1일부터 23일 전까지 22일을 확보하는 예로 바꾸고 학습 완료를 보장하지 않았다. 8월 23일과 11월 1일은 모두 일요일이고 차이는 70일이다. [주별 집계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-datehistogram-aggregation)의 달력 주 양 끝은 잘리므로 완전한 주와 단순 비교하지 않는다. 달력 계산은 원고 예시 검산이다. [생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)의 frequency와 지연 데이터 확인 범위도 재독했다.
- [전체 버킷 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets) 설명과 bucket_span 절을 확인했다. 두 작업이 기본 구간별로 (90,10), (10,90)이라고 가정하면 top_n 2에서 각 구간 평균과 긴 구간의 최댓값은 모두 50이다. 시간 구분을 먼저 없애면 (90,90)의 평균은 90이다. 문서에서 도출한 반례이며 API 새 실행이 아니다. [제약 문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)에서 배열 정렬·중복 제거와 frozen tier 마법사 제약을 확인했다.

## 초안 후 반론과 조치

- V06 ml/anomaly-detection/06-operations.md 09:00~10:00의 5분 버킷 시작 시각은 09:00부터 09:55까지다. 08:55부터 09:50까지도 12개이므로 개수만으로 정상 처리라 할 수 없다. 이 반례는 계산 예시다. [Hosted 기록](../../../labs/anomaly-detection/alert-ingested/results/ech-9.6.0.json)에서 12:00 버킷이 기록된 12:05:30부터 rule1의 신규 경보까지 13초였다. 12:06:46의 recovered로 서비스 복구를 확정할 수 없어 해당 경로의 성공 기록을 요구했다.
- V10 ml/anomaly-detection/06-operations.md 책임자는 규칙이 복구됐으니 당직을 종료하자고 할 수 있다. 수신 확인을 빼면 미전달을, 업무 경로 확인을 빼면 장애 지속을 배제할 수 없다. 시니어 운영자는 기준을 넘은 세 버킷이면 두 번 연속 일치한다고 볼 수 있다. [재집계 코드](../../../labs/editorial-103/arrival-and-delivery/historical.py)를 별도 프로세스로 두 번 실행했다. [보관 결과](../../../labs/replay/results/timing.json)의 timed-1·2는 연속 1회에서 각각 41,226ms·47,260ms, 2회에서는 관측 중 새 경보가 없었다. 같은 기록의 계산 차이는 0이며 다른 두 작업의 지연 차이는 6,034ms다. 새 제품 시험은 아니다. 구간 내 입력과 결과가 맞으면 실행 이력을 조사하고 공백이 있으면 먼저 수집과 처리를 복구하는 순서를 요점에 남겼다.

기준본과 비교해 각 언어의 링크 대상 47개, 절 제목과 ID가 유지됐다. 요점은 각 한 곳이고 두 곳에서 연결한다. 버전별 전체 기능 단계·예외와 효과 연구, 수신·복구 비용, 실제 독자와 최종 판정은 보류한다.
2026-12-22 13:34:14 KST 편별 대조 종료.

## 통합 재심 · 2026-12-22

[실행 계획과 원본](../../../labs/editorial-103/restart-and-tools/) · [출처와 해시](batch-resumejob-sources.tsv) · [절별 응답](batch-resumejob-reader.jsonl) · [전이 시험](../../../labs/editorial-103/reader/transfer/) · [검토표](matrix.tsv)

열린 PR #100·101·102와 작업 중인 경로를 확인했다. main 8261b4a와 41d92c2의 출처·문체·용어·보안 문서는 같았다. PR의 추가 다섯 항목과 제3자 자료 고지를 포함해 검토했다. 언어별 색인의 구성 표·질문과 본문을 대조해 V03을 확인했다. V01·02·06·10은 이번 개정에 적용되는 근거만 재심했다. 문헌 전수 대조, 과거 실험 설계, 권리·문체·요점과 독자 검증이 남아 V04·05·07·08·09·11은 보류한다.

C05는 06 개정에서 버킷의 시작·끝과 임시 결과, 경보와 작업 상태, 학습 기간 예시, 요약 점수의 예외를 기획에 연결해 확인했다. [버킷 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)의 start는 포함하고 end는 제외한다. 기본 시간 순서를 내림차순으로 지정하고 임시 결과를 제외했다. 2024-01-01 UTC 00시부터 01시 직전까지 5분당 한 건을 기대했다. 초기 배정은 메모리 부족으로 429였다. 한도를 32mb로 지정한 두 회차 모두 최신 확정 12개의 시작은 00:05~01:00, 범위 지정 시 00:00~00:55였다. 두 작업에서 12건을 확인했으나 gap의 00:15와 00:20은 각각 0건과 2건이다. 기준 작업은 모두 1건이다. 구간별 건수의 회차 차이는 0이다. 두 회차 모두 입력을 직접 보내고 닫았으므로 실시간 수집 경로는 미확인이다.

영어 자유 답변은 이번에는 원본과 확정 결과를 먼저 봤다. 절 문항 5/6이 일치했다. 영어에서 구간별 건수 변화를 근거로 총 12건인지 묻는 질문에 N이라고 했다. 처리 미확인 상태의 정상 판정에 대한 전이 단답은 한국어 Y, 영어 N이며 설명형은 양쪽 N이다. C26을 계속 보류한다. C45는 기존 경보 예제 전체의 수치와 출처까지 확인한 뒤 재심한다.

별도 프로세스 두 번으로 [기존 기록](../../../labs/editorial-103/arrival-and-delivery/historical.py)을 재검산했다. 출력 차이는 없다. 실제 독자·외부 승인과 공개 사이트는 미확인이다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 언어 전환과 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 두 글에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.

## 2026-12-24 · 보관 자료와 개정본 재심

고정된 UTC 한 시간의 처리 합계 12건만으로 복구를 선언하지 않는다. 확정 구간에서 00:15의 0과 00:20의 2가 상쇄됐다. 원본 시각과 대조해 누락이 판단에 영향을 주면 별도 작업에서 재생한다. [대조 기록](batch65-review.md)에서 V02·03·06·10의 추가 근거와 나머지 검토 범위를 구분한다. C26 P · 한국어 단답과 영어 설명이 판단을 유보했다.

## 2026-12-24 · 문서 식별과 datafeed 재개 경계 재심

- V08 ml/anomaly-detection/06-operations.md 교대 때 900ms 요청의 처리를 확인할 수 있는지 묻는다. 확정 버킷과 실제 입력, 재시작과 별도 분석을 구분했다. 한영 제목과 절, 용어와 반복을 재독했다.
- V11 ml/anomaly-detection/06-operations.md 00:20 UTC 양옆 1ms와 같은 시각, 500·100ms 평균, 종료 제외와 통계 한계, 12개 표와 이미지 한 개를 확인했다. 한영 320·1280px 일반 및 요점 직행, 표와 언어 전환을 확인했다. 독립 웹 실습 없음. [근거와 독해 미결](batch74-review.md).

## 2026-12-25 · 조회 결과의 행과 필드 재심

- V11 ml/anomaly-detection/06-operations.md · 확정 12구간과 반환 8행, 재개 시각의 등호와 900ms 요청, 연속 일치와 실제 수신을 한영에서 구별했다. 모델 단답의 보류와 정상 판정의 차이를 C26·V09에 남긴다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch97-review.md).

## 2026-12-26 · 수기 요약 범위와 forecast 조건 재심

- V04 ml/anomaly-detection/06-operations.md · 정의(API·문서 제약), 구현(ECH·로컬 관측), 효과 주장(없음)을 나누고 버전·배포·구독을 남겼다. forecast 시작 조건을 API 문서의 열린 job 요건으로 바로잡았다. [122회차](batch122-review.md)

## 155회차 보존한 응답 재검산

[반례와 원자료](batch155-review.md) · [인용 대조](batch155-sources.tsv)

- V05 ml/anomaly-detection/06-operations.md `labs/anomaly-detection/alert-ingested/rerun-local`의 계획과 92e2d9a0088eba2840bdfd5abd73847b80dccad0 자료를 다시 계산했다. 각 회차의 ES·Kibana ID가 다르고 활성 Trial, 5분 버킷, 6시간 조회, 임시 제외, 규칙 8개 모두 외부 동작이 비었다. A는 합성 780+15건으로 초기 9회 실패 후 성공, 임시 점수 35.0→55.9 동안 각 규칙 4회 실행·무경보와 확정 뒤 신규 경보를 분리했다. B의 1,440건 중 15건이 900ms다. 작업 둘마다 25점 이상 확정 버킷 3개로 54.0·33.8·33.8점이다. 규칙별 4회 성공 중 첫 기록 이후 3회, 연속 1회 조건에서만 첫 새 경보가 보였다. 아래의 분모·실패·반증 범위까지만 검토했다.
- V07 ml/anomaly-detection/06-operations.md 기존 `alert-rule.jpg`는 Record 75 설정 예시라 Bucket 25·50 실험을 입증하지 않는다. 호출을 빼고 정상적인 과거 분석 종료와 의도치 않은 감시 중단을 한영으로 설명했다. 원본과 이력은 유지한다. 현재 본문에서 해당 그림을 참조하지 않음을 확인했다.
- V09 ml/anomaly-detection/06-operations.md `reader/retest122/revision/responses1.jsonl` 및 2회차 한국어 U, `revision-31b-1.jsonl` 및 2회차 영어 U가 남는다. 다른 방식의 N은 별도로 보존한다. 이번 대리 독해는 아래에서 따로 판정한다.
- V11 ml/anomaly-detection/06-operations.md 두 언어에서 미확인과 정상 판정 보류, 구간 경계, 점수, 실행·경보·수신 시각의 차이를 대조했다. 외부 링크 54회, 표 행 83개, 핵심 판단 진입 2회가 각각 같다. 표 폭, 새 경보 뒤 상태, 앵커, 언어 전환을 확인했다.
