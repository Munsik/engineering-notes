# 이상 탐지 02 · 경보가 없을 때 먼저 확인할 기록

## 이번 개정 전 계획

2026년 12월 22일 10시 35분 37초(KST) 착수. 6f2dcb6e093494950bd8ba5aa4bedfd1167670ba의 [직전 검토](batch-span-review.md)와 한영 원고를 대조한다. 과거 실험 설계와 별개인 개정 계획이다.

- V01 ml/anomaly-detection/02-bucket-span-and-data.md [기획](../../collections/05-detection-alerting.md)과 [검토 기준](../../ARTICLE-CHECKLIST.md), 출처·문체·용어 규칙을 본다. 열린 PR과 main, 권리 범위는 통합 때 확인한다.
- V02 ml/anomaly-detection/02-bucket-span-and-data.md 독자는 응답 지연 급증을 놓친 당직자다. 빈 구간이 늘면 분석 간격을 줄여야 하나? 구간의 건수가 같으면 느린 요청도 들어갔나? 조회 지연을 늘린 대가로 경보 시한을 넘겼다면 채택할까? 01에서 선택한 비교 대상과 함수를 고정하고 구간 단축과 조회 지연 조정 중 먼저 시험할 것을 정한다. 같은 건수에서 문서가 바뀐 경우를 반례로 둔다. 04의 점수 재산정과 실제 운영의 탐지율 추정은 제외한다.
- V03 ml/anomaly-detection/02-bucket-span-and-data.md [한국어](../../../src/content/docs/ml/anomaly-detection/index.md)와 [영어](../../../src/content/docs/en/ml/anomaly-detection/index.md) 색인의 시작은 이상 탐지로 풀 문제의 선택이다. 이 글로 바로 오면 분석 간격·조회 주기·조회 지연을 구분한다. 같은 구간의 원본·처리 건수와 조회 당시 문서 증거, 후보별 검토 기준과 실제 경보 시각을 기록해 03의 메모리 산정과 06의 운영 결정에 사용한다. 종료 과제는 과거 장애와 정상 구간을 모두 확인하고 경보 운용 여부를 인계하는 것이다.

## C45 · 기존 두 회차 재검산

[입력과 요청](../../../labs/repeat-96/console.py) 및 [ECH 9.6.0 응답](../../../labs/repeat-96/ech-ml.json)을 다시 읽었다. ECH 작업을 새로 실행하지 않았다. 각 회차에서 5m·15m·1h의 high_mean 작업만 골랐다. 세 작업 모두 closed였고 14일 × 24시간 × 12개인 4,032개를 각각 처리했다. frequency는 5분으로 설정했다. 시작과 끝을 지정한 과거 재생이므로 실시간 조회 시각을 입증하지 않는다.

2026-12-16 18시 이상 19시 미만 UTC에 해당하는 입력 3960~3971은 평소 50~60ms인 생성식에서 처음 세 값에 150ms를 더한 200·207·203·60·56·52·59·55·51·58·54·50ms다. 합은 1,105ms다. 구간마다 1·3·12개씩 묶어 시각과 actual을 대조했다. 첫 평균은 200·203.33·92.08ms다. 레코드 수는 12·4·1이며 모두 is_interim이 false였다.

각 작업에서 initial_record_score의 최댓값은 90.64813·90.64813·92.49450, record_score의 최댓값은 94.88883·94.88883·92.49450이었다. 두 회차의 각 최댓값 차이는 0이다. 사후 기준 90 이상이면 둘 다 세 작업이 남는다. 93 이상이면 처음에는 0개, 조회 시 2개다. 5분 작업의 18시 10분 레코드는 오히려 90.64813에서 85.03297로 떨어졌다. [레코드 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) 응답의 두 점수 정의에 맞춰 한영 표와 판단을 수정했다. [04](../../../src/content/docs/ml/anomaly-detection/04-reading-results.md)의 재정규화 해설에 연결했다.

[경계 시험](../../../labs/editorial-103/receipt-windows/) 원본 두 파일의 마지막 세 집계를 확인했다. 5분 간격 여섯 표본, 15분 간격 집계에서 0분·10분·0분 이동 순서대로 문서 수 (3,3)·(2,3,1)·(3,3), 평균 (40,70)·(10,100,10)·(40,70)ms였다. ML 점수 실험과 구분한다.

## 문서와 판단 한계 · 2026-12-22

- [작업 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 bucket_span 기본 5분과 보통 5분~1시간, [제공 작업](../../../labs/editorial-103/provenance/upstream.tsv)의 Linux 45분·Windows 2시간, [FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)의 최소 8·4·8구간과 2시간 조건, 주기별 3주 초과와 수백 구간, [rare](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)의 보통 20구간을 구분했다.
- [데이터 피드](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)의 query_delay는 기본 60~120초 사이에서 정한다. check_window는 2시간과 구간 8개의 큰 쪽이다. [검사 간격](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)을 적용하면 30분 구간에서 15분마다 4시간을 확인한다. [집계 요건과 권장값](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)의 정수배, 월 단위 제한, 분할 필드, 1/10과 동일 간격, 1,000개 초과 조건을 대조했다. 본문의 비율 0~1은 09의 예시다.
- V06 ml/anomaly-detection/02-bucket-span-and-data.md 원본 120건과 확정 입력 100건의 차이 20건, 100건끼리 내역이 다른 경우, P95 후보는 판단 예다. [event_count](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)는 처리한 입력 수다. 시각·요청 ID·값을 입증할 기록이 없으면 온전성은 미확인이다. 93점 비교는 후보 선정용이며 실제 규칙이 읽은 값·발송·수신은 알 수 없다.
- V10 ml/anomaly-detection/02-bucket-span-and-data.md 책임자가 나중 점수로 5분 작업의 경보 성공을 인정하자고 해도 최초에는 93점에 못 미쳤다. 규칙 실행 기록이 필요하다. 운영자가 원본과 처리 건수가 같으니 구간을 줄이자고 해도 느린 요청이 다른 요청으로 바뀌면 평균이 달라진다. 조회 시점 증거부터 확인한다. 보완 후에도 실제 경보 시한을 넘기면 채택을 보류한다.

## 통합 재심

두 회차 17개씩의 결과 시각과 평균을 재대조했다. 부동소수점 완전 일치는 15분과 1시간에서 실패했다. 재계산한 평균과의 최대 절댓값 차이는 약 1.42×10⁻¹⁴ms로 두 자리 반올림 결과는 같았다. 이 차이는 회차 간 점수 변동이 아니다.

별도 9.6.0 Trial 집계에서 UTC 00시부터 15분 미만에 a와 b가 들어갔다. 정확히 15분인 c는 빠졌다. b의 90ms 값만 제거했다가 복구하자 두 노드 모두 ID는 같고 값 수는 2→1→2, 평균은 50→10→50ms였다. 회차 간 차이는 0이다. 누락을 0으로 가정하면 평균은 5ms로 달라진다. 이 계산 예와 달리 기본 평균은 누락값을 제외한다. ML 작업이나 실제 경보 시험으로 세지 않았다.

자체 관리형과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Single metric and multi-metric 행에서 Platinum과 Enterprise 표시를 확인했다. 02의 공식 출처 21개와 적용 범위를 개정 기획에 기록해 C05를 확인했다. 최초 기획을 소급해 판정하지 않았다. C45는 점수 시점과 평균 분모, 문서 기본값과 계산 예를 구별해 확인했다. C06·08·21·26·42~44는 미결이다.

모델의 절 질문은 5/6이 맞았다. 영어에서 실제 규칙의 판정을 알 수 없는 상황에 최초 점수만 보고 아니라고 답했다. 전이 단답은 한국어와 영어 모두 틀렸다. 설명형 판정은 2/2였지만 영어는 전제만 반복했다. 자유 답변은 두 언어 모두 입력 누락부터 확인하며 한국어는 규칙 실행 시점까지 짚었다. 운영 기록이 없을 때 판단을 보류하는지 다시 시험해야 한다.

[새 실험과 원본](../../../labs/editorial-103/pairs-and-values/) · [출처별 대조](batch-valuegap-sources.tsv) · [절별 모델 응답](batch-valuegap-reader.jsonl) · [전이 시험](../../../labs/editorial-103/reader/transfer/)

통합 검토에서 main 8261b4a와 PR의 기준 차이 및 [권리 고지](../../../LICENSE)를 확인했다. 자료 공개 시점의 확인은 남는다. 한영 색인에서 기존 대표 경로를 유지하고 위 인계 과제를 연결해 V03을 확인했다. V01·02·06·10은 위 범위에서 재검토했다. V04·05·07·08·09·11은 전체 근거, 비교 설계, 권리, 문체, 실습 및 독해 검토가 끝나지 않아 보류한다. 실제 초독자 시험은 하지 않았다.

한영 양쪽에서 일반 진입, 표와 언어 이동, 핵심 판단 직접 진입을 320px·1280px로 점검하고 390px에서도 판단 문구를 읽었다. 페이지 가로 넘침은 없었다.

## 2026-12-23 · 인접 구간을 더하기 전에

- V08 ml/anomaly-detection/02-bucket-span-and-data.md · 한국어 cb450f5, 영어 e809e49. 15분 급증에도 경보가 없는 도입에서 분석 간격과 입력 유실을 구별한다. 새 문단은 지연 주석의 의미를 먼저 설명하고, 원본 확인 절에서는 시작 포함과 종료 제외를 한영 모두 같은 요청 ID로 보여 준다. 실제 데이터 피드 동작으로 오해하지 않도록 두 언어에서 범위 조회로 한정했다.

C08 · [이상 탐지 02](../../collections/05-detection-alerting.md)와 [출처별 기록](batch-valuegap-sources.tsv)을 대조했다. 146과 296에서 실시간 검사 범위의 기본 계산은 2시간과 분석 구간 8개의 최댓값이다. 30분이면 4시간이고 검사 주기는 15분이다. 집계 필터와 summary_count_field_name 제약이 있다. 주석은 과거 입력이 복구됐다는 증거가 아니다. 1363의 event_count는 처리한 입력 수다. FAQ의 rare 약 20구간은 경험칙이며 non_null_sum은 빈 구간과 0을 구분한다. metric의 요약 건수 제약과 분석 구간을 나누어떨어지게 하는 집계 간격, 잠정 결과 포함 옵션도 확인했다. 자체 관리형과 Hosted의 Single metric and multi-metric은 Platinum과 Enterprise다. 이번 Trial의 범위 검색으로 구독이나 채점 결과를 판정하지 않았다.

1296의 gte·lt·lte와 [시작 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)의 종료 제외를 구별했다. [원본 1635](../../../labs/editorial-103/sample-boundaries/README.ko.md)의 두 실행 모두 경계 1ms 전후에 x와 z, 경계에 y가 있다. 운영 책임자가 집계 차이를 지연으로 보면 첫 종료를 포함한 경우에만 y가 중복된다는 반례가 있다. 시니어 검토에서 두 구간 합이 맞아도 ID 교체를 배제할 수 없다는 반론을 유지했다. 지연과 처리 누락은 조회 시점의 별도 기록이 필요하다.

receipt-windows의 구간 변경 전후 최고 평균 70과 100, pairs-and-values의 값 누락 전후를 재검산했다. 기존 ECH 결과의 5분·15분·1시간 조회 최고점은 두 회차 모두 94.89·94.89·92.49다. 최초 점수나 실제 경보 시각으로 바꾸어 쓰지 않았다. [절별 모델 응답](section48-valuegap-reader.jsonl) 선택은 6/6이다. 한국어 마지막 답은 데이터 피드 미실행을 들었지만 수집 시각 자체가 없다는 점을 설명하지 못했다. 실제 독자는 미시험이다. C06·21·26·42~44와 최종 승인을 보류한다.

최종 한영 원고를 Chrome 320·1280px에서 일반 진입, 언어 전환, 표 끝까지 이동, 핵심 판단 직접 진입 순서로 확인했다. 페이지 가로 넘침은 없었다. 390px의 판단 문단을 별도로 읽었다. 새 비교는 본문 예제와 원본 링크로 제공했다. 별도 조작형 웹 실습의 초기화는 시험하지 않았다.

## 2026-12-25 · 분석 구간과 동의어 재심

- V11 ml/anomaly-detection/02-bucket-span-and-data.md · 요청별 값 수와 평균, 구간 종료 제외와 93점 기준을 최초와 조회 시점에 각각 적용했다. 제한 단답과 설명형이 갈려 V09는 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch93-review.md).

## 108회차 후속

- V07 ml/anomaly-detection/02-bucket-span-and-data.md 입력은 합성 데이터와 저자 실험(labs, MIT)이고 그림이 없다. 기본 제공 작업은 이름과 설정값만 출처와 함께 인용한다. [108회차 검토](batch108-review.md)
- V09 ml/anomaly-detection/02-bucket-span-and-data.md 한영 추가 응답이 요청 ID·응답 시간과 데이터 피드 지연값을 첫 확인으로 꼽았고 설명형과 31b 단답이 한영 Y다. 320·1280px 일반 진입과 직접 진입을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [108회차 검토](batch108-review.md)

## 2026-12-26 · V04 보류 재시도

- V04 ml/anomaly-detection/02-bucket-span-and-data.md · 미확인 · 집계 단위 불일치를 다룬 DMKD 2026 논문의 초록을 OpenAlex(초록 없음)와 저장소 사본(응답 없음)으로 다시 찾았지만 읽지 못해 보류를 유지한다. [136회차](batch136-review.md)
