# 5. 데이터에서 신호를 뽑아 행동으로 연결하기

2026-12-23 [이상 탐지 04 재심](../reviews/evidence-103/batch-rescore-review.md). 같은 구간의 최초·현재 점수를 알아도 규칙 실행 시점의 값은 모를 수 있다. 당직자는 결과 유형과 필터, 당시 점수·임계값, 통지 수신 기록을 분리해 인계하고 영향이 확인돼야 05의 예외 적용을 논의한다.

2026-12-22 개정 검토. 04에서 조사 시점의 점수를 확인했다면 [05](../reviews/evidence-103/batch-scoped-review.md)에서는 같은 시각에 점검 대상과 보호할 서비스가 함께 치솟을 때 예외 범위를 정한다. 호스트별로 사라진 기록을 남기고 06에서 규칙 실행 여부를 대조한다.

2026-12-22 개정 검토. [이상 탐지 04](../reviews/evidence-103/batch-rescore-review.md)에서는 02의 관측 구간과 규칙 실행 시각을 따로 기록한다. 당직자는 당시 기준과 결과별 ID를 대조해 재판정을 보류할지 결정한다. 05에서 예외 적용을 검토하기 전에 전달 증거를 분리한다.

## 이상 탐지 01 개정 · 2026-12-22

2026-12-23 [01편 대조](../reviews/evidence-103/batch-forecast-review.md). 예측해야 하는 마지막 시각과 결과를 다시 볼 날짜를 구분해 duration과 expires_in을 기록한다.

01의 운영자는 누구의 평소 값과 비교할지 정하고 용량 담당자가 요구한 예측 시각을 별도로 적는다. [예측 API의 duration](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)과 [시간별 응답](../../labs/editorial-103/window-and-forecast/)을 대조한다. 두 사용자의 총량이 같아도 개인의 급증은 남는다. 작업별 함수, 분할 필드와 필수 시간표를 남기고 02에서 관측 간격을 정한다. 08의 과거 혼합 예측 내역과 예측 정확도는 여기서 판정하지 않는다.

## 이상 탐지 06 개정의 공식 출처

2026-12-22 [이번 검토](../reviews/evidence-103/batch-resumejob-review.md)와 [두 회차 원본](../../labs/editorial-103/restart-and-tools/). 05에서 예외를 정한 당직자가 정상 인계 전에 해당 구간의 처리와 알림을 대조한다. [버킷 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)의 start와 end를 지정해 시작은 포함하고 끝은 제외한다. 최신 12개가 필요한 시간과 어긋나거나 한 구간이 비어도 합계는 같을 수 있다. 기존 원고의 사전 계획 여부는 미확인이다.

- [작업 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)의 failed와 [장애 대응](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)의 강제 정지·종료 절차를 대조했다. 재발만으로 비일시적 장애라고 단정하던 표현을 지웠다. 재시도 전에 입력·로그를 점검한다. [규칙 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 severity 기본 75, 결과 색인 시각과 과거 결과의 조회 범위, 실시간 점검 주기를 대조했다. Model memory limit reached에서 60% 초과 시 soft_limit과 분류 작업의 새 예시 저장 중지를 구별했다. [자체 구축](https://www.elastic.co/subscriptions) 주 5와 [Hosted](https://www.elastic.co/subscriptions/cloud) 주 4의 Platinum·Enterprise는 이상 탐지 기반 경보에 한정한다. 수신처별 권한과 실제 전달은 확인하지 않았다.
- [시작 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)의 시작 포함과 종료 제외를 [범위 조회](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)의 gte·lt에 맞췄다. [02의 기간 권고](../../src/content/docs/ml/anomaly-detection/02-bucket-span-and-data.md)와 달리 3주 이상이 필수처럼 읽혔다. 서울 시각 자정 기준 8월 1일부터 23일 전까지 22일을 확보하는 예로 바꾸고 학습 완료를 보장하지 않았다. 8월 23일과 11월 1일은 모두 일요일이고 차이는 70일이다. [주별 집계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-datehistogram-aggregation)의 달력 주 양 끝은 잘리므로 완전한 주와 단순 비교하지 않는다. 달력 계산은 원고 예시 검산이다. [생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)의 frequency와 지연 데이터 확인 범위도 재독했다.
- [전체 버킷 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets) 설명과 bucket_span 절을 확인했다. 두 작업이 기본 구간별로 (90,10), (10,90)이라고 가정하면 top_n 2에서 각 구간 평균과 긴 구간의 최댓값은 모두 50이다. 시간 구분을 먼저 없애면 (90,90)의 평균은 90이다. 문서에서 도출한 반례이며 API 새 실행이 아니다. [제약 문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)에서 배열 정렬·중복 제거와 frozen tier 마법사 제약을 확인했다.

## 이상 탐지 03 개정의 공식 출처

2026-12-22 [개정 검토](../reviews/evidence-103/batch-limitview-review.md). 02에서 정한 구간에 대해 03에서는 한도와 최고치를 비교할 시점을 정한다. 처리 이전의 통계와 종료 뒤 통계, 노드 배정과 처리 완료를 구분한다. 최초 기획 시점은 미확인이다.

- [추정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory) Request body의 overall_cardinality와 max_bucket_cardinality를 대조했다. 분할 필드는 전체 기간, influencer는 구간별 최대다. 겸하는 경우 양쪽을 넣는다. [통계 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)의 data_counts와 model_size_stats, [응답 필터](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/common-options)의 Response filtering으로 요청과 표시값을 구별했다.
- [규모별 운영](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) 1~4·7·9~11절과 [경보](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) Model memory limit reached를 대조했다. 단일 노드와 총량, 전용 결과 인덱스, 모델 범위, 보관·점수 재조정을 구별한다. 90%는 전용 노드에 한정한 조건부 예시다. 분류 작업의 soft_limit 예외를 추가했다. 임계값을 이용해 과거 상태를 추정하지 않는다.
- [생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) analysis_limits와 model_prune_window의 기본값 및 직접 지정 시 구간 배수 조건을 확인했다. [수정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)의 model_plot_config.terms는 분할값별 저장에 예외를 둔다. 스냅샷의 10일과 일별 보존 전환 1일은 최신 스냅샷 기준이다. 저장 주기는 3~4시간, 최소 1시간이며 여러 GB일 때 10~20분은 문서 예시다. [Kibana](https://www.elastic.co/docs/release-notes/kibana) #266590은 편집 화면의 추정치 반영 기능이다.
- [열기 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-open-job)의 node, 수정 API의 allow_lazy_open과 [ML 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)의 max_lazy_ml_nodes는 함께 본다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Machine learning anomaly detection 항목을 확인했다. 등급별 체크 표시는 [이전 검토](../reviews/evidence-103/batch-mem-review.md)의 범위에서 참고했다. 계약·인스턴스별 권한 및 모든 기능의 단계는 확인하지 않았다.

## 이상 탐지 02 개정의 공식 출처와 확인 범위

2026-12-22에 진행한 개정의 근거다. 기존 실험이나 최초 집필 당시 기획을 복원한 기록은 아니다. 01에서 비교 대상과 함수를 고른 당직자가 짧은 급증을 놓쳤다. 구간을 줄일까? 조회를 늦출까? 같은 건수라도 처리한 값이 달라졌다면 변경을 보류하고, 입력 ID와 응답 시간, 시점별 점수, 규칙 실행 시각을 남긴다. 03에서 작업별 메모리를 확인한다. [재검산과 반론](../reviews/evidence-103/batch-valuegap-review.md)

- [자체 관리형](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Single metric and multi-metric에서 Platinum·Enterprise를 확인했다. 직접 관리하는 노드의 Trial 집계는 구독 조건의 근거로 쓰지 않는다.
- [작업 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 분석 구간, [데이터 피드](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)의 조회 주기와 지연, [작업 실행](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)의 입력 조건을 나눈다. [확장 지침](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)에서 짧은 구간과 분할 필드 비용을 확인한다.
- [학습량 FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)의 최소량과 경험칙을 구분한다. [rare](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)는 일반적으로 20개 구간이 필요하다. [count](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions)와 [sum](https://www.elastic.co/docs/reference/machine-learning/ml-sum-functions)은 빈 구간에 의미가 있다. non_null_sum은 빈 구간을 무시하지만 값 0은 분석한다. [함수 제약](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions)에서 metric은 요약 건수를 받지 않는다.
- [term](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-term-query)은 색인된 용어와 일치해야 한다. [집계 입력](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)의 시간 간격과 필드 이름을 맞춘다. [평균](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-avg-aggregation)에서 누락된 값은 기본적으로 빠지고 [값 수](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-valuecount-aggregation)는 중복도 센다.
- [ECS](https://www.elastic.co/docs/reference/ecs/ecs-event)의 중앙 저장소 도착과 검색 가능 시각을 구분한다. [지연 검사](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)의 집계 제약과 [구간 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)의 처리 입력 수를 대조한다.
- [레코드 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)에서 최초 점수와 재정규화되는 점수를 분리한다. [결과 보기](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)의 구간 점수와 [경보 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 잠정 결과 포함 여부를 별도로 기록한다.

## 2026-12-22 개정 범위

[이상 탐지 09 개정](../reviews/evidence-103/batch-manufacturing-review.md)은 08의 실습에서 읽은 이상 신호를 현장 판단과 연결한다. 설계한 13개 작업에서 A2만 시험했다. 원장과 수집 상태, 승인 응답과 요청, 복구 시각을 남겨 10의 운영 검토에 사용한다.

이상 탐지 03은 02에서 정한 구간을 고정하고, 호스트 교체로 늘어난 전체 대상 수와 구간별 최댓값을 나눠 기록한다. 추정과 실제 작업 통계를 대조한 뒤 한도와 배정을 판단하고 06의 변경 절차로 넘긴다. [근거와 반론](../reviews/evidence-103/batch-mem-review.md)

## 2026-12-21 개정 검토

- ML 01은 개인의 평소 값과 동료 집단 중 비교 기준을 정하고 필요한 예측 시계열과 시간 범위를 적는다. 02에서 관측 간격을 정한다. [검토](../reviews/evidence-103/batch-forecast-review.md)

- ML 04는 시간 단위를 정한 뒤 같은 사건의 점수가 달라져도 이전 조치를 재분류할 수 있는지 묻는다. 당시 점수와 규칙을 남기고 05의 예외 조정으로 넘어간다. [검토와 남은 범위](../reviews/evidence-103/batch-ml-review.md)
- 알림 03은 02의 발송 조건에서 출발해 점검 범위와 점검 뒤 미수신 대상을 누가 인계받는지 정한다. 점검 전후 평가와 대상별 수신 근거가 종료 과제다. 아래 과거 기획의 미확인 항목 중 일부는 후속 실험으로 좁혔다. [검토와 남은 범위](../reviews/evidence-103/batch-detection-review.md)

기존 Anomaly Detection 컬렉션이 이 축에 들어갑니다.
"ML은 켰는데 그다음은?"이라는 질문에 답하려면 alerting과 한 묶음으로 보는 것이 자연스럽습니다.

- 기존 폴더: `src/content/docs/ml/anomaly-detection/` (위치는 0-1 결정에 따름)
- 예정 폴더(신규 글): `src/content/docs/detection/`
- 예정 labs: `labs/anomaly-detection/`(기존), `labs/detection/`

## 기존 글과 겹치는 범위

새 글을 시작하기 전에 아래를 먼저 확인합니다.

| 기존 글 | 이미 다루는 것 |
| --- | --- |
| 03. 메모리와 규모 | `model_memory_limit`, pruning, 결과와 snapshot retention, ML node 구성 |
| 06. 운영 체크리스트 | alert 전 과거 데이터 검증, 알림 양 세기, anomaly detection rule, job health rule, datafeed 운영, 장애와 복구 |
| 09. 공장 생산망 AIOps | alert에서 Workflow 호출, AI 1차 분석, Case 기록, 사람의 판단, 후속 조치 |

---

## 5-1-10. 켜 놓은 AD를 운영 루프에 정착시키기

2026-12-22 [운영 루프 개정](../reviews/evidence-103/batch-loop-review.md). 09에서 조치 승인을 확인한 뒤 당직 책임자는 예외 범위와 장애 원장을 대조한다. 같은 호스트의 낮 장애도 보이는가? 마감 뒤 판정이 섞였는가? 변경 기록에 기한과 승인 범위, 누락 사건을 남긴다. 규모와 배정은 11에서 다룬다. 아래 최초 기획과 이번 검산은 구분한다.

상태: `발행` (2026-11-30)
예정 파일: `ml/anomaly-detection/10-operating-loop.md`, `labs/anomaly-detection/operating-loop/`

### 범위 결정 (2026-11-30)

06, 09와 대조해 새 글로 냅니다. 06은 alert를 켜기 전 검증과 rule 설정, 09는 alert에서 Workflow, AI 분석, Case까지의 연결을 다룹니다.
이 글은 그다음, 켜 놓고 몇 달이 지난 뒤를 다룹니다. AD가 계속 쓸모 있게 남는지, 아무도 안 보는 화면이 되는지를 가르는 운영 습관입니다.
연결 구현은 09로 링크하고 반복하지 않습니다.

### 이 글이 답하는 질문

- anomaly가 뜨면 누가, 어떤 기준으로, 얼마 안에 봐야 하나
- 판정 결과(진짜 이상, 오탐, 계획된 작업)를 어디에 남겨야 다음 분기에 집계할 수 있나
- 오탐을 확인했을 때 custom rule, filter list, calendar에 언제 어떻게 되돌리나. 바꾼 뒤 언제부터 반영되나
- AD가 실제로 도움이 되는지 무엇으로 재나
- 분기마다 무엇을 점검하고, 언제 job을 다시 설계하나

### 목차 초안

1. 업무 문제: "켜 놓았는데 아무도 안 본다"
2. 운영 루프 개요 (mermaid: 탐지 → triage → 판정 기록 → 반영 → 측정 → 분기 점검)
3. triage 기준표: score 구간 × entity 중요도 × 지속 bucket 수 → 대응 등급과 처리 시간 목표. entity 중요도는 job `custom_settings`나 lookup index로 둠
4. 판정 기록: annotation, Case, 별도 판정 index 중 무엇을 고르는지와 이유
5. 피드백 반영: 유형별로 custom rule, filter list, calendar, job 재설계 중 무엇을 쓰는지(05편 연결), 반영 시점
6. 효과 측정: `.ml-anomalies-*`, 판정 기록, Case를 ES|QL로 집계(alert 수, 확인된 이상 비율, 오탐 비율, 판정까지 걸린 시간)
7. 분기 점검 목록과 재설계 신호: 데이터 분포 변화, 새 entity 비율, 메모리 상태, 판정 없이 쌓이는 alert
8. 판단 기준 요약

### labs 실험 설계

- `labs/anomaly-detection/` 샘플 웹 로그 job에 오탐 구간을 주입하고, custom rule 반영 전후 record 수와 alert 수 비교
- filter list 항목 추가가 열린 job에 언제 반영되는지 bucket 단위로 확인
- 판정 기록용 index 매핑과 ES|QL 집계 query
- 산출물: `.console`, 판정 index 매핑, 집계 query, 전후 비교 결과
- 캡처: Single Metric Viewer에서 annotation 추가, Anomaly Explorer에서 Case로 첨부, 반영 전후 swim lane

### 공식 출처

- [Anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection)
- [Customizing detectors with custom rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Getting started: annotations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)
- [Create anomaly detection jobs with AI in chat](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder) (Stack experimental 9.6, 한 줄로만 언급)

### 확인할 사실

- [x] annotation: Elasticsearch와 Kibana 공개 API reference에서 annotation 생성 API를 찾지 못함 (2026-11-30)
- [x] 열린 작업에서 규칙과 필터를 바꾼 뒤 이전 이틀의 결과가 남고 다음 배치 02시에는 결과가 없었다.
- [ ] 처음 적용된 구간과 승인 시간 밖 같은 호스트의 장애를 확인한다. 기존의 다음 구간 보장은 저장한 표에서 확인할 수 없어 철회했다.
- 다루지 않음: Anomaly Explorer와 Single Metric Viewer를 Case에 첨부하는 기능의 버전과 상태(공식 문서에서 찾지 못함)
- [x] Alerts 페이지(9.5.5, technical preview): Acknowledge는 되지만 변경자 기록 없음, Edit tags는 ML alert에서 실패 (lab)
- [x] `.ml-anomalies-*`에서 집계에 쓸 필드(`result_type`, `record_score`, `job_id`). interim 결과 처리는 다루지 않음
- [x] anomaly detection rule이 만든 alert 문서의 필드(alert index 이름 포함)

### 작업 항목

- [x] 06, 09와 범위 대조 후 새 글로 결정 (2026-11-30)
- [x] labs 실험 실행과 캡처
- [x] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)
- [x] 영어판

---

## 5-1-11. job이 수백 개를 넘을 때

2026-12-21 [개정 검토](../reviews/evidence-103/batch-capacity-review.md). 03의 메모리 추정에 노드당 작업 수와 동시 기동 한도를 더한다. 배정·처리 재개 시각과 미확인 작업을 따로 기록하고 실제 복구 단위를 정한다.

상태: `발행` (2026-11-30)
예정 파일: `ml/anomaly-detection/11-many-jobs.md`, `labs/anomaly-detection/many-jobs/`

### 범위 결정 (2026-11-30)

03은 job 하나의 메모리와 ML node 구성을 네 문단으로만 다룹니다. job 개수가 늘 때의 문제는 새 글로 냅니다.

### 이 글이 답하는 질문

- job이 수백 개가 되면 무엇이 먼저 한계에 닿나: node당 job 수, ML 메모리, 동시 opening 수
- ML node를 어떻게 나누고 늘리나 (self-managed, ECH autoscaling)
- job을 묶을까 나눌까: job N개와 partition job 1개의 메모리, 운영 차이
- job과 datafeed를 어떻게 코드로 관리하고, group과 health rule을 어떻게 나누나
- 업그레이드와 재시작 때 많은 job은 어떻게 다루나

### 목차 초안

1. 업무 문제: "job을 만들수록 운영이 무거워진다"
2. 한계가 오는 순서: `xpack.ml.max_open_jobs`(기본 512, node당), `xpack.ml.max_machine_memory_percent`(기본 30), `xpack.ml.node_concurrent_job_allocations`(기본 2), `use_auto_machine_memory_percent`
3. 설계 결정: 묶을 것인가 나눌 것인가 (01편 partition, population과 연결)
4. 구현: job ID와 group 이름 규칙, 정의 파일과 배포 스크립트, health rule을 group별로 나누기
5. 검증: lab에서 작은 job을 늘려 가며 할당 시간과 메모리 측정
6. 운영: `_ml/set_upgrade_mode`, rolling restart 때 job 재할당, lazy open과 autoscaling
7. 판단 기준 요약

### labs 실험 설계

- `model_memory_limit`을 작게 둔 synthetic job을 50, 100, 200, 500개, 이어서 node당 상한(`max_open_jobs` 512)을 넘는 수까지 생성. ML node는 필요한 만큼 늘려도 됨(2026-11-30 사용자 확인). 측정한 범위 밖은 "확인 필요"로 둠
- 지표: 모든 job이 `opened`가 될 때까지 걸린 시간, `node_concurrent_job_allocations`를 바꿨을 때 차이, ML node 메모리 사용
- 같은 탐지 범위를 job N개와 `partition_field_name` job 1개로 만들어 `model_bytes` 비교
- upgrade mode를 켜고 끌 때 job과 datafeed 상태 변화 기록
- lab에는 이미 job 80개(열린 job 13개)가 있습니다. 시험 job은 `lab-many-` 접두사와 `lab-many` group으로 만들고 끝나면 지웁니다. 기존 job은 건드리지 않습니다
- lab ML node는 32GB 1대이고 autoscaling이 켜져 있습니다. node당 job 수 상한과 메모리 상한에 닿을 때 ML node가 늘어나는 시점, 새 node에 job이 할당될 때까지 걸린 시간, 늘어난 뒤 job이 어떻게 나뉘는지 기록합니다. autoscaling 대신 ML node를 직접 늘린 경우와도 비교합니다
- 산출물: 생성과 정리 스크립트, 측정 결과 JSON

### 공식 출처

- [Machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Set upgrade mode API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ml-set-upgrade-mode)
- [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade) (ML 관련 절)

### 확인할 사실

- [x] `max_open_jobs` 기본 512, 최대 512, cluster 전체 동적 설정이고 node마다 다르면 가장 낮은 값을 씀 (2026-11-30, 설정 문서)
- [x] `max_machine_memory_percent` 기본 30, 범위 5에서 200 (2026-11-30)
- [x] `node_concurrent_job_allocations` 기본 2, `max_lazy_ml_nodes` 기본 0 (2026-11-30)
- [x] lab(ECH 9.5.5)에서 본 cluster 설정: persistent로 `max_lazy_ml_nodes: 1`, `max_ml_node_size: 65536Mb`, `use_auto_machine_memory_percent: true`가 들어가 있음. ML autoscaling이 켜진 배포의 값으로 보이며, ECH가 넣는 값인지는 확인 필요 (2026-11-30)
- [x] ECH에서 위 설정을 사용자가 바꿀 수 있는지(lab에서 operator 권한 필요로 거부되는 것을 확인)
- [x] upgrade mode가 켜진 동안 datafeed와 job의 동작, 업그레이드 절차 문서의 현재 권장
- [x] job health rule의 대상 지정(group, `*`). job 수가 많을 때 rule 실행 비용은 다루지 않음

### 작업 항목

- [x] 03과 범위 대조 후 새 글로 결정 (2026-11-30)
- [x] job 생성 스크립트 작성과 측정
- [x] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)
- [x] 영어판

---

## 5-2. "alert가 없다 = 정상"을 보장하는 alerting 설계

2026-12-23 개정 범위. 당직자는 도착 시각이 룰보다 빠른데 왜 누락되는지, 언제 검색됐는지 묻는다. 수집 06에서 받은 지연 기록에 실제 실행 시각과 같은 대상의 검색 결과를 더해 조사 구간을 고른다. [경계 시험](../../labs/editorial-103/visibility-and-rollover/plan.ko.md)은 미래 시각과 검색 전 문서를 구분한다. 과거 flapping 설정의 버전 경계와 배포별 이벤트 로그 권한은 확인 필요.

2026-12-21 [개정 검토](../reviews/evidence-103/batch-trigger-review.md). 조용한 구간에서 정상 여부를 판정하려면 같은 사건의 발생·검색 가능 시각, 실제 룰 실행과 경보 상태, 수신을 대조한다. 조회 폭이 지연보다 길어도 다음 실행 전에 범위를 벗어날 수 있다. 초기 기획의 버전과 새 확인 범위를 구분한다.

상태: `발행` (2026-11-30)
예정 파일: `detection/01-trustworthy-alerting.md`, `labs/detection/trustworthy-alerting/`
새 컬렉션: `detection/`(sidebar "Alerting 설계"). 첫 글을 쓸 때 `index.md`를 만들고 `src/site-areas.mjs`에 넣습니다.

### 범위 결정 (2026-11-30)

Kibana Universal Alerting은 Stack GA 9.6+입니다. 9.5에서는 experimental이었고, 공식 문서에 9.5와 9.6 사이에 크게 바뀌었다고 적혀 있습니다. 2026-11-30 기준 최신 릴리스는 9.5.7이라 lab에서 GA 버전을 검증할 수 없습니다.
그래서 5-2는 지금 GA이고 lab에서 확인할 수 있는 Classic Alerting으로 씁니다. Universal Alerting은 비교 절 하나만 공식 문서 기준으로 두고, 9.6이 나오면 5-3에서 따로 다룹니다.

### 이 글이 답하는 질문

- alert가 안 오면 정상인가, 데이터가 안 들어온 것인가, rule이 안 돈 것인가
- 순간적인 튐에 alert가 울리지 않게 하려면
- 같은 문제로 alert가 수십 개 쏟아질 때 어떻게 묶나
- 알림 경로(connector, 메일 서버, 메신저)가 살아 있는지는 어떻게 아나
- rule이 실제로 동작하는지 운영 전에 어떻게 검증하나

### 목차 초안

1. 업무 문제: "조용한 게 정상인지 고장인지 모른다"
2. 조용함의 다섯 가지 원인: 데이터 없음, rule 실행 실패, 알림 경로 실패, 조건이 너무 좁음, 알림 억제(snooze, maintenance window)
3. 데이터 없음: rule 유형별 no-data 처리(custom threshold의 no data 알림, ES query rule의 한계), 수집 단절을 따로 보는 rule
4. 튐과 폭주: alert delay(연속 실행 횟수), flapping 설정(rule별 9.3+), 알림 요약과 빈도, group by로 묶기
5. rule 실행 실패: rule 실행 상태, event log(`.kibana-event-log-*`)로 실패한 rule을 찾는 rule, API key가 무효가 된 rule(4-5와 연결)
6. 알림 경로: 일정 주기로 반드시 울리는 heartbeat rule과 받는 쪽의 수신 확인
7. 검증: lab에서 데이터를 끊고, 늦추고, 튀게 만들어 rule 반응을 시간 순서로 기록
8. Universal Alerting과 비교: rule event, action policy, no-data 처리의 차이(공식 문서 기준, 9.6 GA)
9. 판단 기준 요약

### labs 실험 설계

- `labs/_datagen/loggen.py`에 단절 구간, 지연 구간, 튐 구간을 넣는 옵션 추가
- 같은 조건을 no-data 처리 유무, alert delay 1과 3, flapping 설정 유무로 나눠 rule 반응 기록
- connector를 일부러 실패시키고 event log에 무엇이 남는지 확인
- 산출물: rule 정의(API), 주입 스크립트, 결과 타임라인
- 캡처: rule 설정의 advanced options(alert delay, flapping), Rules 목록의 실행 상태, event log를 Discover에서 본 화면, maintenance window 적용 중인 alert

### 공식 출처

- [Kibana Classic Alerting](https://www.elastic.co/docs/explore-analyze/alerting/alerts)
- [Create and manage rules](https://www.elastic.co/docs/explore-analyze/alerting/alerts/create-manage-rules) (flapping, alert delay)
- [Event log index](https://www.elastic.co/docs/explore-analyze/alerting/alerts/event-log-index)
- [Troubleshoot rule behavior](https://www.elastic.co/docs/explore-analyze/alerting/alerts/troubleshoot-rule-behavior)
- [Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)
- [Compare alerting systems](https://www.elastic.co/docs/explore-analyze/alerting/compare-alerting-systems)
- [Kibana Universal Alerting overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)

### 확인할 사실

- [x] Universal Alerting: Stack GA 9.6+, Serverless Observability GA, 9.5 experimental (2026-11-30, docs-content `applies_to`)
- [x] flapping 설정: rule별 설정은 Stack 9.3+, 9.0에서 9.2는 space 전체만 (2026-11-30)
- [x] rule 유형별 no-data 처리 옵션과 기본 동작(custom threshold, ES query, index threshold는 글에 반영. metric threshold는 다루지 않음)
- [x] alert delay를 지원하는 rule 유형과 기본값
- [x] event log에 rule 실행 결과가 남는 필드와 조회 권한(보존 기간은 다루지 않음)
- 5-3으로 넘김: action policy 등 Universal Alerting 기능의 라이선스 조건

### 작업 항목

- [x] 데이터 생성기에 단절, 지연, 튐 주입 기능 추가
- [x] rule 실험 실행과 기록, 캡처
- [x] 컬렉션 `index.md`와 `src/site-areas.mjs` 등록
- [x] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)
- [x] 영어판

---

## 5-3. Universal Alerting으로 옮길 때

2026-12-21 [개정 검토](../reviews/evidence-103/batch-universal-review.md). 01에서 찾은 마지막 실행 기록에 정책과 실제 목적지의 수신을 연결한다. 기존 룰의 알림 설정이 비어 있어 전달률 비교는 보류한다. 서비스 단절과 재개를 시험하고 필수 상태별 수신표를 남긴 뒤 03에서 점검 중 예외를 확인한다.

상태: `발행` (2026-12-14, Elastic Cloud Hosted 9.6.0 실측)
파일: `detection/02-universal-alerting.md`, labs `labs/detection/universal-alerting/`

### 착수 조건

- [x] Stack 9.6 릴리스
- [x] lab을 9.6으로 올림

### 착수하면 답할 질문 (메모)

- Classic rule을 그대로 둘 것인가, 옮길 것인가. 옮길 수 없는 rule 유형은 무엇인가(anomaly detection rule 포함 여부)
- rule event와 alert를 나누는 기준. `type: signal`로 남기고 알리지 않을 것은 무엇인가
- action policy로 알림 경로를 rule에서 떼어 낼 때의 설계
- no-data 처리와 recovery 조건이 Classic과 어떻게 다른가
- 9.5 experimental에서 써 본 설정이 있다면 9.6에서 무엇을 다시 해야 하나

### 발행하며 정한 범위

- 같은 데이터에 Universal Alerting rule 3개(`keep_last`, `ignore`, `signal`)와 Classic ES|QL rule을 나란히 걸어 상태 전이와 no-data 처리를 비교했습니다. 알림 수신은 Universal Alerting에서만 확인했습니다.
- 같은 날 두 번째 실험(`labs/detection/silencing/`)으로 `resolve` no-data 전략, repeat interval, severity 조건 policy, `.rule-events`를 입력으로 쓰는 감시 rule을 실측해 글에 반영했습니다.
- Anomaly Detection rule 같은 rule type 고유 기능을 Universal Alerting으로 옮기는 방법은 다루지 않았습니다.

---

## 5-4. 알림을 잠시 멈출 때: snooze, maintenance window, acknowledge

상태: `발행` (2026-12-14, Elastic Cloud Hosted 9.6.0 실측)
파일: `detection/03-silencing.md`, labs `labs/detection/silencing/`

2026-12-22 개정. 당직 교대 때 점검 종료 이후의 수신을 판단한다. 중지 이력의 최대 만료 시각과 마지막 요청을 대조하고 실제 전달 여부를 분리한 [03편 검토](../reviews/evidence-103/batch-detection-review.md)를 추가했다.

### 착수하면 답할 질문 (메모)

- 배포나 점검 중 알림을 멈추는 방법별(snooze, maintenance window, acknowledge, rule 끄기) 차이. 무엇이 기록되고 무엇이 사라지나
- 멈춘 동안 열리고 닫힌 alert는 멈춤이 끝난 뒤 알려지나
- Classic Alerting과 Universal Alerting에서 같은 멈춤이 어떻게 다르게 동작하나
- 멈춤을 잊고 풀지 않았을 때 알아채는 방법

### 발행하며 정한 범위

- 5-3 두 번째 실험의 rule과 action policy에 acknowledge, resolve, alert snooze, action policy snooze, scope KQL을 건 maintenance window를 서비스별로 하나씩 걸고, workflow가 받은 payload와 `.alert-actions`, event log로 멈춘 구간과 다시 알린 시점을 확인했습니다.
- maintenance window 안에서 열리고 닫힌 alert는 별도 window(09:25부터 8분)로 실측했습니다. Classic rule은 connector 없이 event log와 alert 문서만 봤습니다.
- 최초 발행 시점의 기록이다. 아래 후속 검토에서 범위가 달라졌다. rule 끄기는 다루지 않았습니다. scope가 없는 maintenance window, Classic 쪽 실제 알림 발송, Indefinitely snooze의 `expiry`, snooze 중 새로 열린 alert, recovery event에 남는 scope 필드는 실측하지 않았고 글에 "확인 필요"로 적었습니다.

## 이상 탐지 09의 A2 개정 · 2026-12-22

08에서 경보를 읽은 당직자가 2라인의 보고가 끊겼을 때 재시작을 요청할지 판단한다. 실패율 0%의 분모가 있는가? 이상 레코드가 없으면 실제 요청도 없었는가? [집계 입력](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)과 [조회한 이상 레코드](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)를 구분한다. [승인 단계](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval)는 거절해도 완료될 수 있다. 현장 책임자의 응답과 실행별 조치 요청, 생산 원장에 실적이 돌아온 시각을 10의 운영 검토로 넘긴다. [A2와 모의 조치에 한정한 대조](../reviews/evidence-103/batch-runmatch-review.md)로 나머지 12개 작업을 판정하지 않는다.

### 이상 탐지 10 개정 검토 · 2026-12-22

당직 책임자는 승인된 호스트와 시간대를 적고, 기한 내 판정을 경보별로 대조한다. 같은 경보의 두 판정이 다른 경보의 지연을 가릴 수 있다. 예외를 분리한다면 11에서 노드 배정 여력을 확인한다. [근거](../reviews/evidence-103/batch-loopwindow-review.md)

### 이상 탐지 02 보완 · 2026-12-23

[경계 시각의 요청](../reviews/evidence-103/batch-valuegap-review.md). 01에서 함수와 대상을 고른 뒤 급증을 놓친 운영자가 원본을 재집계한다. 두 구간에 모두 들어간 요청이 있는가? 과거 구간에 주석이 생기면 분석도 바뀌는가? 구간별 ID와 미확인 사유를 남기고 분석 간격을 바꿀 때의 비용은 03에서 검토한다.

- [x] 분석 구간과 조회 주기, 학습량과 함수 예외, 집계 입력, 구간별 건수, 점수와 잠정 결과를 대조했다. 범위 조회에서 첫 구간의 끝만 바꿔 중복된 ID를 확인했다.
- [ ] 확인 필요. 과거 조회 당시 검색 가능 시각, 실제 주석과 재처리 결과, 운영 경보 시각, 환경별 오탐 비용은 측정하지 않았다.

## 5-4 당직 인계 · 2026-12-23

02에서 확인한 발송 정책이 있어도 같은 그룹에서 재발한 경보가 확인됐는가? 점검 구간을 넘긴 경보의 통지는 누가 확인하는가? 01의 규칙 실행과 02의 이전 판단에서 한 걸음 더 나아가, 현재 경보별 확인 이력과 첫 평가의 수신 기록을 인계하도록 03을 개정했다. 이전 ID의 확인 이력이 남은 경우와 현재 ID의 확인이 풀린 경우를 구분한다. 수신이 비면 담당자를 정하고 후속 전달을 확인한다.

최초 미실측 목록 중 범위 생략과 V2 명시 조건은 로컬 기록으로 비교했다. 무기한 중지와 해제, 그룹 중 재발은 ECH 요약에서 대조했다. 회복 시점의 필드만으로 억제 원인을 확정할 수 없다. 규칙 끄기는 범위 밖이며 Classic 실제 전달은 확인 필요다. [점검 종료·재발의 근거와 한계](../reviews/evidence-103/batch-detection-review.md)

### 이상 탐지 05 개정 검토 · 2026-12-23

04에서 점수를 확인한 당직자는 예외를 시험하기 전에 기준 작업과 같은 필터를 쓰는지, 복구 후 두 목록에 무엇이 남는지 기록한다. [05의 두 회차](../reviews/evidence-103/batch-scoped-review.md)는 닫힌 작업에서 설정만 확인했다. 10의 열린 작업에서 최초 반영된 구간은 확인 필요다. 보호 대상의 확정 레코드를 대조한 뒤 06에서 규칙 실행을 조사한다.

## 2026-12-23 개정 · [원고 07 검토](../reviews/evidence-103/batch-cases07-review.md)

당직자가 시간평균 16%인 호스트도 조사할 때 원본 입력과 예외 적용 전후의 확정 기록을 남긴다. 전체 건수와 개별 탐지기의 결과를 구분한 뒤 08에서 작업을 합칠지 판단한다.

### 2026-12-24 개정 범위

이상 탐지 04에서 규칙 실행 시점의 점수·임계값과 통지 수신 기록을 분리한다. 08의 실습에서 본 현재 점수만으로 당시 판정을 바꾸지 않는다. [대조 근거](../reviews/evidence-103/batch64-review.md)

### 2026-12-24 개정 범위

이상 탐지 06·08·11의 확인 단위는 각각 시간 구간, 예외별 조사 대상, 재배치한 작업이다. 탐지 02에서는 정책별 발생·회복 통지 수신을 대조한다. [대조 근거](../reviews/evidence-103/batch65-review.md)

### 2026-12-24 별도 대조 실험

08의 실습에서 규칙과 일정의 효과를 분리한다. 07에서 정한 조사 대상별로 예외 전후의 기록과 수신을 각각 확인한 뒤 09의 사례에 적용할지 판단한다. [실험과 한계](../reviews/evidence-103/batch66-review.md)

### 2026-12-24 적용 조건과 판단 기록

09의 당직자는 08에서 해석한 점수에 원장과 승인 기록을 더해 재시작 요청 여부를 판단한다. 분별 평균을 요청 실패율로 읽지 않는다. 조치와 생산 재개 시각은 10의 운영 검토로 넘긴다. [검토](../reviews/evidence-103/batch67-review.md)

### 2026-12-24 후속 점검

09에서 현장 책임자가 승인한 설비와 요청 대상이 일치하는지 확인한다. 10으로 넘길 운영 기록에는 단순 정보 알림, 판단 요청, 승인 여부, 실제 재시작과 생산 재개를 구분한다. [근거와 반례](../reviews/evidence-103/batch68-review.md)

### 2026-12-24 후속 점검

이상 탐지 01에서는 같은 분석 간격을 쓰는 지표라도 원본 관측 수가 다른지 확인한다. 공유할 수 있는 입력을 정한 뒤 02에서 분석 간격을 고른다. [근거와 반례](../reviews/evidence-103/batch69-review.md)

### 2026-12-24 후속 점검

5-1-10에서 09의 승인 범위와 장애 목록, 판정 시각을 대조한다. 필터 변경 뒤 남은 구간, Alerts 화면의 한계와 결과 필드를 확인했다. 확인 필요 · 최초 적용 구간과 승인 시간 밖 같은 호스트의 장애, 저장 재시도·통지·원 응답 시각, annotation 생성 API와 화면별 첨부 지원 여부, 중간 결과 포함 시 영향. [근거와 반례](../reviews/evidence-103/batch73-review.md)

### 2026-12-24 후속 점검

5-1-06은 02의 시간 기준과 05의 예외에 따라 인계할 요청을 고른다. 시작 포함과 끝 제외, 같은 밀리초 재개 한계, 지연 검사와 집계 설정, ML 경보 구독을 대조했다. 확인 필요 · 과거 경보 실행별 전체 원응답, 요청별 입력과 지연·재시도, 실제 전달, 구독별 수신처 권한과 재분석 부담. 09의 대응과 10의 장기 품질 판단은 별개다. [근거와 반례](../reviews/evidence-103/batch74-review.md)

### 2026-12-24 후속 점검

5-1-03은 02의 구간과 분할값을 고정하고 06의 변경 결정 전에 통계를 대조한다. 부분 교체와 전체 고유값 수, 한도 필드 표시 시점, 작업 생성 상한과 기존 설정, ML 구독을 확인했다. 확인 필요 · 기존 실험 첫 입력 직후 통계, ECH 한도와 최고치, 실제 호스트별 학습 여부, 다중 노드의 배정·확장 비용, 인스턴스별 기능 권한. [근거와 반례](../reviews/evidence-103/batch75-review.md)

### 2026-12-24 후속 점검

5-1-07은 06에서 입력과 완료 상태를 확인한 뒤 08로 넘어가기 전 제공 설정을 고른다. low_count 방향, 실제 평균의 lt 경계, 10분·1시간 평균과 과거 시간별 결과, ML 구독표를 확인했다. 확인 필요 · 12월 26일 급증의 원인과 점수, 10분 작업의 확정 기록과 알림 수신, 모든 배포에서 각 설정의 지원과 계약상 권한. [근거와 반례](../reviews/evidence-103/batch76-review.md)

### 2026-12-24 후속 점검

5-1-11에서 03의 메모리 추정에 노드별 작업 수와 재개 후 입력 확인을 더한다. ML 구독표, 과거 배정 기록과 9.6.0에서 특정 시각의 확정 건수, 최근 5개 조회의 범위를 확인했다. 확인 필요 · 과거 600개 요청별 원본, 실제 재시작 뒤 실시간 처리 재개 시각, 입력 ID 일치. 알림 확인은 06으로 잇는다. [근거와 반례](../reviews/evidence-103/batch77-review.md)

### 2026-12-24 후속 점검

5-3에서 01의 경보·수신 대조를 이어받아 03의 억제 시험 전에 알림을 받을 수 있는 목적지 목록을 만든다. 9.6의 GA와 구독 조건, 정책별 routing tag와 KQL, 빈 범위, 원본의 상태 전이와 수신 기록을 확인했다. 확인 필요 · 과거 unmatched의 룰별 사유, 실제 외부 도착과 당직자 확인, 9.5 설정 호환성 및 룰 종류별 변환 가능 여부. 기존 Classic 룰에는 알림 동작이 없어 전달률을 비교할 수 없다. [근거와 반례](../reviews/evidence-103/batch78-review.md)

### 2026-12-24 후속 점검

이상 탐지 08 · 05에서 정한 예외 범위를 실습하는 운영자가 09의 업무 판단 전에 확인한다. 첫 열 건과 50점 이상만으로 결과 누락을 알 수 있는가? 두 방법의 건수가 같으면 남은 시각도 같은가? [확정 레코드 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 점수 하한과 페이지, 9.6.0 합성 원본 두 회분에서 기준 대비 빠진 시각과 새 시각을 대조했다. 구간과 탐지기, 대상별 차이표를 남긴다. 확인 필요 · 실제 Web logs의 전수 예외 비교, 과거 예측 요청별 원본, 여러 페이지의 안정적인 회수, 업무상 미탐과 통지 전달. 첨부한 합성 사례는 그 근거로 쓰지 않는다. [근거와 반례](../reviews/evidence-103/batch79-review.md)

### 2026-12-24 후속 점검

이상 탐지 09 · 08에서 확정 레코드를 모은 당직자가 10의 운영 검토에 넘길 분모를 정한다. 실패 한 행은 요청 한 건인가? 건수가 그대로여도 20%를 넘는가? [버킷 건수](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-doc-count-field)와 실패 필드 값의 개수, A2 식과 단일 버킷 합성 실험을 대조했다. 확인 필요 · 실제 수집 전 원장과 요약 건수의 일치, unknown·누락의 업무 의미, 전체 작업 13개의 연동, 실제 승인과 재시작·복구 결과 및 배포별 세부 지원 범위. [근거와 반례](../reviews/evidence-103/batch80-review.md)

### 이상 탐지 07 공식 출처와 판단 근거 · 2026-12-24

06에서 입력과 분석 완료를 확인한 당직자가 호스트 한 대의 중단을 놓쳤다면 집계 범위를 먼저 본다. iowait가 16%인 호스트도 조사하는가? 25점 기준을 바꾸면 사라진 기록이 돌아오는가? 08에서 작업을 합치기 전 호스트·구간·예외별 확정 기록을 남긴다.

- [작업 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 partition_field_name과 custom_rules, [기록 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 exclude_interim과 record_score를 구분한다. skip_result가 생성하지 않은 결과는 점수 필터를 완화해도 나오지 않는다.
- [제공 설정과 함수별 근거](../reviews/evidence-103/batch81-review.md)에 Kibana 9.6.0의 10분 설정, 1시간 합성 자료와 배포별 구독 조건을 구분했다. 실제 10분 단위의 탐지 결과와 통지 시각은 확인이 필요하다.

### 이상 탐지 08 개정의 공식 출처 · 2026-12-24

07에서 조사할 대상을 고른 ML 운영자가 복원 시점을 고른다. 스냅샷 생성일이 대상 버킷보다 이르면 충분한가? 초기화 뒤 0건을 복원 성과로 써도 되는가? 05의 예외 선택, 06의 재분석 절차에 이어 이번에는 같은 구간의 확정 레코드를 작업 단계별로 남긴다. 09에서 업무 분모를 정할 때도 이 기록만으로 사고나 통지 수를 추정하지 않는다.

- [샘플과 기본 작업](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started), [입력 구간](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed), [조회 조건](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)에서 표본과 분모를 확인한다.
- [스냅샷 시각](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-model-snapshots), [복원 옵션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot), [초기화 범위](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job)를 대조한다. [절별 근거와 반례](../reviews/evidence-103/batch82-review.md)에 예측·일정·메모리·구독까지 기록했다. 과거 실습의 복원 직후 관측은 미확인이다.

### 이상 탐지 09 · 2026-12-24 개정 기록

08에서 확정된 이상 레코드를 읽은 당직자가 라인별 조사를 끝내도 될지 결정한다. 같은 거래를 두 라인이 처리하면 [서비스·거래별 합계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-composite-aggregation)가 누락을 가릴 수 있는가? 설비의 심박만으로 완료를 확인할 수 있는가? 09에 합계가 보존되는 반례를 더했다. 같은 15분의 원장과 설비별 완료 수신 기록, 재시작 보류 사유를 10의 운영 검토에 넘긴다. 실제 설비 상태와 모델의 탐지율은 [비교 범위](../reviews/evidence-103/batch83-review.md) 밖이다.

### 이상 탐지 04 · 2026-12-24 개정 기록

03에서 작업 규모를 정한 뒤 당직자가 어제 경보를 다시 분류해도 되는지 판단한다. 최초와 현재 점수가 다르면 어느 쪽을 쓸까? 규칙이 그 대상을 포함했는가? [개별 결과](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)와 [규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)을 구별하고 실행 시각과 적용 대상을 남긴다. 05의 예외 조정 전에 원인과 영향부터 확인한다. [두 회차의 재계산](../reviews/evidence-103/batch84-review.md)으로 통지 도착은 판단할 수 없다.

### 2026-12-25 · 01 수신 경로 확인

수집 이후 검색 가능 시각과 실제 평가 시각을 대조한다. 당직자는 사건별 필수 경로와 마지막 수신 증빙을 적어 다음 조사 담당자를 정한다. 02의 룰 이전과 03의 억제 정책으로 넘어가기 전에 [메일만 두 건인 사례](../reviews/evidence-103/batch90-review.md)를 확인한다.

### 2026-12-25 · 이상 탐지 11의 재시작 판단

작업별 메모리 추정 뒤 배정된 작업을 노드별로 센다. [같은 페이지를 두 번 읽은 반례](../reviews/evidence-103/batch91-review.md)에서 ID 누락과 중지 상태를 확인한다. 빈자리와 동시 시작 한도를 나눠 판단하고 새 입력 처리까지 확인한 작업 목록으로 인계를 마친다.

### 2026-12-25 · 이상 탐지 02

01의 분석 대상과 함수를 유지한다. [요청별 측정값 비교](../reviews/evidence-103/batch93-review.md)에서 문서 수와 평균이 같아도 입력이 달라지는지 확인한다. 누락을 먼저 복구하고 뒤늦게 검색되는 경우와 급증이 평균에 묻히는 경우를 나눠 각각 조회 지연과 구간 길이를 시험한다. 후보별 기록을 03의 메모리 판단에 넘긴다.

### 이상 탐지 05 · 2026-12-25 개정

04에서 확정한 이상을 점검 예외로 숨겨도 될까? 점검 등록 응답이 없으면 다시 보내도 될까? 당직자가 승인 시간·호스트와 일정 ID를 기록하고 주문 서버와 점검 밖 장애의 확정 기록을 남긴다. 같은 시간의 일정도 재전송하면 두 ID로 남았다. [검증과 반론](../reviews/evidence-103/batch94-review.md)에서 작업 미연결의 한계를 확인하고 06에서 경보 실행을 대조한다.

### 2026-12-25 · 이상 탐지 03의 추정과 배정

01에서 나눈 대상과 02에서 정한 구간을 받아 03에서 기존 한도를 유지할지 정한다. 구간당 최대가 같아도 전체 호스트가 바뀌면 어떻게 될까? 종료 시점의 상태만 보고 전환해도 될까? 11의 여러 작업 배치에 앞서 한 작업의 고유값과 최고치, 배정을 [138·140·371·883·1767](../reviews/evidence-103/batch96-review.md)에 대조했다. 관측하지 않은 시점은 미확인으로 남긴다.

### 2026-12-25 · 06 운영 점검 개정

운영 담당자는 원본과 처리 합계가 맞아도 정상으로 공지할 수 있는가? 반환되지 않은 구간은 실제로 비었는가? 앞에서 정한 버킷과 탐지 기준을 고정하고 이번에는 반환 행 수를 바꿨다. 누락이 의심되면 해당 구간을 다시 조회하고 원본·처리·규칙 실행·수신을 나눈 대조표를 남긴다. 실제 전달 여부는 수신 기록으로 따로 확인한다. [근거](../reviews/evidence-103/batch97-review.md)

### 2026-12-25 · 10 야간 배치 예외의 유지 조건

당직 책임자는 경보가 줄면 오탐도 줄었다고 볼 수 있는가? 같은 호스트의 낮 장애도 탐지했는가? 마감 시각에 판정이 충돌하면 누가 해소하는가? 05의 예외 도구와 06의 장애 목록, 09의 승인 시간을 받아 경보 ID별 판정과 미확정 내역을 남긴다. 다른 호스트의 경보만으로 예외를 유지하지 않는다. 11에서 다루는 자원 배정은 별개다. [대조와 반례](../reviews/evidence-103/batch98-review.md)

### 2026-12-25 · 이상 탐지 09의 재시작 범위

08에서 읽은 점수만으로 실적 누락을 생산 중단으로 확정할 수 없다. 당직자는 15분 원장과 수신 기록을 확인하고 현장 책임자의 승인 대상과 실제 요청 대상을 대조한다. 처리 결과가 불분명하면 재시도를 보류하고 10에서 설비와 원장 양쪽의 복구 기록을 확인한다. [근거](../reviews/evidence-103/batch100-review.md)

### 2026-12-25 · 이상 탐지 04 개정

당직자는 02에서 정한 시간 구간을 기준으로 당시 판단을 복원한다. 메시지의 점수가 평가값인가? 같은 IP와 같은 최고점이면 같은 경보인가? 작업·대상·실행 시각과 임계값을 기록하고 사용자 영향을 모르면 재분류를 보류한다. 05에서 예외 조정 여부를 검토한다. [최고점이 같은 두 구간의 비교와 한계](../reviews/evidence-103/batch102-review.md)

### 2026-12-25 · 이상 탐지 01 개정

첫 발생부터 대응해야 하는가? 같은 코드가 반복되면 몇 종류인지, 몇 번인지 어느 쪽을 셀 것인가? 당직자는 조건 규칙이 필요한 사건과 학습 후 조사할 값을 구분해 탐지기와 비교 집단을 기록한다. 02에서 시간 구간을 정하고 05에서 예외가 필요한지 검토한다. [희귀 함수의 조건별 생성 응답](../reviews/evidence-103/batch103-review.md)
