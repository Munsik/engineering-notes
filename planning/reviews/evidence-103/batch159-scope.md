# 추가 근거가 일부 남아 있던 36편의 검토 결과

[152회차](https://github.com/Munsik/engineering-notes/commit/bd9d180bc2529b941e8382fadf33050c72bec801)의 [추가 검토표](https://github.com/Munsik/engineering-notes/blob/bd9d180bc2529b941e8382fadf33050c72bec801/planning/reviews/evidence-103/project-v1.tsv)에서 미결 항목이 있던 36편을 고정했다. 한국어와 영어 한 쌍을 한 편으로 센다. 이전 회차의 실험 원본을 재검산하고 두 언어의 설명을 고쳤다. 이번 36편 검토에서 제품을 새로 실행하지 않았다. 154회차에 추가된 결과는 이전에 수집해 두었던 응답이다.

- 13편의 현행 원고에 [공통](matrix.tsv)과 [추가](project-v1.tsv) 근거가 모두 있다. 공통 12건과 추가 25건을 보완했다. 모델 독해는 사람의 독해나 편집 승인을 대신하지 않는다.
- 23편은 원자료를 더 확인하거나 재실험해야 한다. 아래에는 각 편의 대표 사유와 전체 미결 코드를 남겼다. 기존 원본이 없는 과거 값은 새 실행으로 복원할 수 없다.
- 49편은 당시 추가 검토표 자체가 없어서 이 표의 대상에서 제외했다. 이들을 포함한 전체 103편 중 두 검토표에 미결이 없는 원고는 31편이다.

## 보완한 원고

| 한국어 | 영어 | 검토 기록 | 인용 대조 |
| --- | --- | --- | --- |
| [change/06-dashboards-as-code](../../../src/content/docs/change/06-dashboards-as-code.md) | [EN](../../../src/content/docs/en/change/06-dashboards-as-code.md) | [153회차](batch153-review.md) | [출처](batch153-sources.tsv) |
| [ml/anomaly-detection/05-noise-and-exceptions](../../../src/content/docs/ml/anomaly-detection/05-noise-and-exceptions.md) | [EN](../../../src/content/docs/en/ml/anomaly-detection/05-noise-and-exceptions.md) | [153회차](batch153-review.md) | [출처](batch153-sources.tsv) |
| [search/02-query-dsl](../../../src/content/docs/search/02-query-dsl.md) | [EN](../../../src/content/docs/en/search/02-query-dsl.md) | [154회차](batch154-review.md) | [출처](batch154-sources.tsv) |
| [search/03-esql](../../../src/content/docs/search/03-esql.md) | [EN](../../../src/content/docs/en/search/03-esql.md) | [154회차](batch154-review.md) | [출처](batch154-sources.tsv) |
| [ml/anomaly-detection/06-operations](../../../src/content/docs/ml/anomaly-detection/06-operations.md) | [EN](../../../src/content/docs/en/ml/anomaly-detection/06-operations.md) | [155회차](batch155-review.md) | [출처](batch155-sources.tsv) |
| [search/05-synonyms](../../../src/content/docs/search/05-synonyms.md) | [EN](../../../src/content/docs/en/search/05-synonyms.md) | [155회차](batch155-review.md) | [출처](batch155-sources.tsv) |
| [ml/anomaly-detection/03-memory-and-scale](../../../src/content/docs/ml/anomaly-detection/03-memory-and-scale.md) | [EN](../../../src/content/docs/en/ml/anomaly-detection/03-memory-and-scale.md) | [156회차](batch156-review.md) | [출처](batch156-sources.tsv) |
| [ml/anomaly-detection/08-hands-on-lab](../../../src/content/docs/ml/anomaly-detection/08-hands-on-lab.md) | [EN](../../../src/content/docs/en/ml/anomaly-detection/08-hands-on-lab.md) | [156회차](batch156-review.md) | [출처](batch156-sources.tsv) |
| [search/01-query-languages](../../../src/content/docs/search/01-query-languages.md) | [EN](../../../src/content/docs/en/search/01-query-languages.md) | [157회차](batch157-review.md) | [출처](batch157-sources.tsv) |
| [search/04-korean-analysis](../../../src/content/docs/search/04-korean-analysis.md) | [EN](../../../src/content/docs/en/search/04-korean-analysis.md) | [157회차](batch157-review.md) | [출처](batch157-sources.tsv) |
| [ingest/01-choose-collector](../../../src/content/docs/ingest/01-choose-collector.md) | [EN](../../../src/content/docs/en/ingest/01-choose-collector.md) | [158회차](batch158-review.md) | [출처](batch158-sources.tsv) |
| [ingest/05-count-reconciliation](../../../src/content/docs/ingest/05-count-reconciliation.md) | [EN](../../../src/content/docs/en/ingest/05-count-reconciliation.md) | [158회차](batch158-review.md) | [출처](batch158-sources.tsv) |
| [ingest/06-flow-dashboard](../../../src/content/docs/ingest/06-flow-dashboard.md) | [EN](../../../src/content/docs/en/ingest/06-flow-dashboard.md) | [159회차](batch159-review.md) | [출처](batch159-sources.tsv) |

## 원자료 확인 또는 재실험이 필요한 원고

| 한국어 | 영어 | 미결 기준 | 다음에 확인할 자료 |
| --- | --- | --- | --- |
| [change/07-cluster-config](../../../src/content/docs/change/07-cluster-config.md) | [EN](../../../src/content/docs/en/change/07-cluster-config.md) | V05, V07 | [예비 실행 원본과 중단 조건이 확인되는 설정 비교](project-v1-sample.md) |
| [change/09-security-advisory](../../../src/content/docs/change/09-security-advisory.md) | [EN](../../../src/content/docs/en/change/09-security-advisory.md) | V05, V07 | [누락과 실패가 포함된 입력, 최초 판단 기준 및 반복 결과](project-v1-sample.md) |
| [change/10-data-migration](../../../src/content/docs/change/10-data-migration.md) | [EN](../../../src/content/docs/en/change/10-data-migration.md) | V05 | [이관 전에 정한 기준과 독립된 환경에서 같은 조건을 대조한 결과](batch-move-review.md) |
| [data/04-shards-and-bulk](../../../src/content/docs/data/04-shards-and-bulk.md) | [EN](../../../src/content/docs/en/data/04-shards-and-bulk.md) | V05 | [다중 노드에서 샤드 배치와 실행 순서의 영향을 나눈 원본](batch-bulk-review.md) |
| [detection/01-trustworthy-alerting](../../../src/content/docs/detection/01-trustworthy-alerting.md) | [EN](../../../src/content/docs/en/detection/01-trustworthy-alerting.md) | C12, C13, V05, V07 | [초기 경보 실험의 개별 요청과 응답, 독립 반복 기록](batch-trigger-review.md) |
| [detection/02-universal-alerting](../../../src/content/docs/detection/02-universal-alerting.md) | [EN](../../../src/content/docs/en/detection/02-universal-alerting.md) | C13, V05, V07 | [최초 활성화 시 정책 부재와 재개 경계를 구분한 기록](batch-universal-review.md) |
| [detection/03-silencing](../../../src/content/docs/detection/03-silencing.md) | [EN](../../../src/content/docs/en/detection/03-silencing.md) | C13, V05, V07 | [점검 중 워크플로 시작이 두 회차에서 1회와 0회로 갈린 이유와 철회 조건](batch-detection-review.md) |
| [ingest/03-no-gap-ingest](../../../src/content/docs/ingest/03-no-gap-ingest.md) | [EN](../../../src/content/docs/en/ingest/03-no-gap-ingest.md) | C12, C13, V05, V07 | [Fleet 출력 변경 과정의 독립 반복과 개별 원본](batch-delivery-review.md) |
| [ingest/04-syslog-udp](../../../src/content/docs/ingest/04-syslog-udp.md) | [EN](../../../src/content/docs/en/ingest/04-syslog-udp.md) | V05, V07 | [수신 버퍼 조건을 미리 정한 뒤 비교한 실제 수신 기록](batch-packet-review.md) |
| [ingest/08-fleet-at-scale](../../../src/content/docs/ingest/08-fleet-at-scale.md) | [EN](../../../src/content/docs/en/ingest/08-fleet-at-scale.md) | C12, C13, V05, V07 | [정책 적용, 업그레이드와 재등록 경로별 반복 원본](batch-fleetcheck-review.md) |
| [ml/anomaly-detection/01-job-design](../../../src/content/docs/ml/anomaly-detection/01-job-design.md) | [EN](../../../src/content/docs/en/ml/anomaly-detection/01-job-design.md) | V05, V07 | [정상 입력 추가와 분석 종료 시각 변경을 분리한 결과](batch-forecast-review.md) |
| [ml/anomaly-detection/02-bucket-span-and-data](../../../src/content/docs/ml/anomaly-detection/02-bucket-span-and-data.md) | [EN](../../../src/content/docs/en/ml/anomaly-detection/02-bucket-span-and-data.md) | V04, V05 | [5·15·60분의 학습과 초기·후속 결과를 비교한 계획 및 원본](batch-valuegap-review.md) |
| [ml/anomaly-detection/04-reading-results](../../../src/content/docs/ml/anomaly-detection/04-reading-results.md) | [EN](../../../src/content/docs/en/ml/anomaly-detection/04-reading-results.md) | V05, V07 | [5분 단위 확정 레코드 12건과 점수 변화의 선행 기준 및 반복 기록](batch-rescore-review.md) |
| [ml/anomaly-detection/07-scenarios](../../../src/content/docs/ml/anomaly-detection/07-scenarios.md) | [EN](../../../src/content/docs/en/ml/anomaly-detection/07-scenarios.md) | V05, V07 | [예외 전후의 점수 비교에 사용한 사전 조건과 실제 결과](batch-cases07-review.md) |
| [ml/anomaly-detection/09-manufacturing-aiops](../../../src/content/docs/ml/anomaly-detection/09-manufacturing-aiops.md) | [EN](../../../src/content/docs/en/ml/anomaly-detection/09-manufacturing-aiops.md) | C12, C26, V05, V07, V09 | [워크플로에서 AI 호출과 승인 분기의 실행별 원본](batch-runmatch-review.md) |
| [ml/anomaly-detection/11-many-jobs](../../../src/content/docs/ml/anomaly-detection/11-many-jobs.md) | [EN](../../../src/content/docs/en/ml/anomaly-detection/11-many-jobs.md) | C12, C13, C26, V05, V07, V09 | [처음 거부된 같은 작업 ID로 재시도한 결과와 배정 기록](batch-capacity-review.md) |
| [search/06-retrieval-layer](../../../src/content/docs/search/06-retrieval-layer.md) | [EN](../../../src/content/docs/en/search/06-retrieval-layer.md) | C06, C12, C13, C21, C26, C42, C43, C44, C45, V04, V05, V07, V09 | [랭크 창 동작을 구별할 요청과 결과, 인용과 독해 재검토](batch65-review.md) |
| [search/07-context-assembly](../../../src/content/docs/search/07-context-assembly.md) | [EN](../../../src/content/docs/en/search/07-context-assembly.md) | C12, C13, V05, V07 | [단위와 문서 권한, Agent Builder의 비교 코드와 독립 반복 기록](batch-context-review.md) |
| [search/08-model-dependency](../../../src/content/docs/search/08-model-dependency.md) | [EN](../../../src/content/docs/en/search/08-model-dependency.md) | C12, C13, V05, V07 | [재색인 시간과 별칭 전환 결과를 만든 코드와 개별 응답](batch-modelrank-review.md) |
| [search/09-agents-in-production](../../../src/content/docs/search/09-agents-in-production.md) | [EN](../../../src/content/docs/en/search/09-agents-in-production.md) | C12, C13, V05, V07 | [세 가지 워크플로 비교의 실행 원본과 권한 조건](batch-toolscope-review.md) |
| [search/10-rag-evaluation](../../../src/content/docs/search/10-rag-evaluation.md) | [EN](../../../src/content/docs/en/search/10-rag-evaluation.md) | C12, C13, V05, V07 | [동일 입력에서 채점기별 답변과 판정 근거, 반복 채점 기록](batch-gradepairs-review.md) |
| [search/11-agent-traces](../../../src/content/docs/search/11-agent-traces.md) | [EN](../../../src/content/docs/en/search/11-agent-traces.md) | C12, C13, V05, V07 | [오류별 개별 span과 호출자 결과를 연결하는 원본](batch-trace-review.md) |
| [search/12-context-metrics](../../../src/content/docs/search/12-context-metrics.md) | [EN](../../../src/content/docs/en/search/12-context-metrics.md) | C13, C21, C26, C42, C43, C44, V04, V05, V07, V09 | [네 방식의 비교 전 기준, 모델에 전달한 입력과 답변 전문](batch-metric-review.md) |
