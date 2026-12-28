# 제조 AIOps 09 · 생산 건수와 이상 레코드, 승인과 조치의 구분

## 이번 개정 전 계획 · 2026-12-22 11:38:37 KST 착수

- V01 ml/anomaly-detection/09-manufacturing-aiops.md 기준 b9b4102f04f42b5ea76fd29f005932a736a1f251의 [직전 검토](batch-manufacturing-review.md), [기획](../../collections/05-detection-alerting.md), 양 언어 색인과 본문을 대조한다. 전체 기획을 소급하지 않는다.
- V02 ml/anomaly-detection/09-manufacturing-aiops.md 2라인 당직자는 Track-out이 끊기면 인터페이스 재시작을 요청해도 되는지 판단한다. 이상 레코드 0개는 생산 0건인가? 승인 단계가 끝나면 요청이 나갔나? 요청 후 복구는 어디서 확인하나? 08에서 읽은 점수와 05에서 정한 예외 범위로는 재시작을 결정할 수 없다. 과거 합성 TrackIn과 현장 Track-out을 구별한다. 신규 운영 성능, 실설비 조작과 분류 정확도는 범위 밖이다.
- V03 ml/anomaly-detection/09-manufacturing-aiops.md [한국어](../../../src/content/docs/ml/anomaly-detection/index.md)와 [영어](../../../src/content/docs/en/ml/anomaly-detection/index.md)에서 분석할 문제 선택으로 시작한다. 09는 08의 실습을 제조 당직 상황에 적용한다. 원장·수집 기록과 실행별 승인 응답, 요청, 실적 재개 시각을 남겨 10에서 운영 절차를 점검한다. 시리즈 마지막 과제는 작업 하나의 관측값, 조사 시점 점수, 경보 기준, 실제 조치를 남겨 어떤 근거가 있으면 규칙을 바꾸거나 유지할지 정하는 것이다. 해당 언어의 기존 09 주소를 유지한다.

## 원본 및 문서 대조 · 2026-12-22

[보관한 코드와 응답](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/field-validation)에서 mes.mjs, mes.json, mes.yaml, steps.json과 README를 확인했다. Node.js 24.24.0으로 `node mes.mjs`와 `node mes.mjs load`를 두 번씩 실행했다. 해시 7개가 매번 일치했고 입력 1,352개 중 아래 두 구간의 값은 회차 간 차이가 없었다. 입력 재생성 및 보관값 재검산이다. ECH에서 새 작업을 돌리거나 AI에 요청하지 않았다.

| 생성 순번(0부터) | UTC 구간 시작 | TrackIn 건수 | 분당 건수 | 입력 실패율 | 이전 두 작업의 조회 레코드 |
| --- | --- | ---: | ---: | ---: | --- |
| 1248 | 2026-11-14 00:00 | 1,530 | 102 | 1.3% | 0개씩 |
| 1344 | 2026-11-15 00:00 | 150 | 10 | 35% | 4개씩 |

각 구간은 15분이다. 전날 건수는 1,500 + 15 × (1,248을 7로 나눈 나머지)다. 장애의 실패율은 직접 입력했다. 성공·실패 건수 원본이 없어 실패 건수를 역산하지 않는다. A2의 1분 집계 예제와 이 입력은 다르다. [집계 문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)의 summary_count_field_name과 [레코드 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 exclude_interim, actual, typical, record_score를 대조했다. 장애 구간 네 레코드의 점수는 양쪽 모두 94.8922970051572다. 재정규화될 수 있는 조회 점수로 표 제목을 바꿨다. 최초 점수는 저장 응답에 없다.

- V06 ml/anomaly-detection/09-manufacturing-aiops.md [승인 단계의 실행 상태](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval), [Workflows 구독 요건](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting)의 Setup and permissions를 확인했다. Enterprise가 필요한 자체 관리형·Hosted의 워크플로와 ML 구독을 별도로 본다. 장애 응답은 작업별 두 번, 전날 응답은 한 번씩 사용했다. 6회 중 승인 단계 4회 완료, 승인 2회와 거절 2회, 모의 표시 2회다. 거절 뒤 표시는 0/2, 미진입 2회는 분모 밖이다. 실제 조치 요청·복구는 미확인이다.
- V10 ml/anomaly-detection/09-manufacturing-aiops.md 운영자가 전날 결과 0개를 생산 중단으로 읽어도 합성 입력에는 1,530건이 있다. 반대로 책임자가 0%를 정상으로 보고 재시작을 면제하자고 해도 A2 예제는 분모가 0이면 0을 반환한다. [ECS의 unknown](https://www.elastic.co/docs/reference/ecs/ecs-allowed-values-event-outcome)은 성공과 실패 중 어느 쪽에도 속하지 않는다. 성공 10건과 결과 미상 10건의 비교는 초안의 계산 예였다. 최종 원고에서는 아래 별도 실행의 두 문서로 바꿨다. 결과 기록 없이 정상으로 판단하지 않는다. 실제 설비 장애, 승인 대상과 복구 절차를 확인한 뒤 권한자의 승인이 있어야 재시작 요청으로 넘어간다. 승인 누락 시에는 재시도보다 기록 확인이 먼저다.

A2와 축약 승인 흐름만 재심했다. 13개 작업 전체의 수치와 링크, 버전별 제약, YAML 연동과 실제 설비 복구, 독자 이해도는 일괄 확인할 수 없다. C26은 한영 독해 재시험 전까지 보류한다. 이번 개정의 부분 대조로 C05·06·08·12·13·15·21·42~45·47은 닫지 않는다.

2026-12-22 11:41:46 KST 개별 원고와 원본 대조 종료.

## 통합 검토 · 2026-12-22

[직접 실행한 두 회차](../../../labs/editorial-103/pipeline-and-outcomes/) · [원고의 출처 ID와 해시](batch-runmatch-sources.tsv) · [절 문답](batch-runmatch-reader.jsonl) · [전이 문답](../../../labs/editorial-103/reader/transfer/) · [검토표](matrix.tsv)

main 8261b4a와 PR b9b4102에서 문체·용어·출처·보안 문서는 같았다. PR의 54개 기준과 제3자 권리를 분리한 고지를 적용했다. 두 색인에서 기존 대표 경로와 이어지는 과제를 대조해 V03을 확인했다. V01·02·06·10은 위 개정 범위에 한한다. 전체 문헌·비교 설계·공개 범위·문체·핵심 판단과 양 언어 독해를 다 확인하지 못해 V04·05·07·08·09·11은 남겨 둔다.

원본 재검산에서 1,352개 입력과 작업별 처리 건수가 일치했다. 두 작업의 같은 시간대에서 actual은 600,000µs·10건/분·35%·150건이었다. AI 단계 시간의 각 쌍 차이는 승인 198ms, 거절 66ms, 전날 64ms다. 응답 지연 예측에는 쓰지 않는다. 자체 관리형과 Hosted 공식 구독표에서 이상 탐지 작업의 Platinum·Enterprise, Workflows의 Enterprise 표시를 확인했다. 승인 단계는 Stack 9.5 이상 미리 보기로 표시된다. 계약별 권한과 전체 워크플로의 실행은 별도다.

새 9.6.0 Trial 두 회차에서 terms 버킷 하나에 같은 ID 두 개를 두고 A2의 필터와 계산식을 적용했다. 성공 두 건과 미상 두 건 모두 표시값이 0이었다. 분모는 2와 0이다. 결과가 전부 미상이면 정상으로 인정하지 않는다. 한 건씩 성공·실패일 때 50%, 복구 시 0%였다. 회차 간 표시값 차이는 0%p다. 원본 ECH 작업의 실패 건수는 여전히 미확인이다.

모델 자유 답변에서 한국어는 승인과 요청을 확인했으나 자동 정지를 명확히 금지하지 않았다. 영어는 정지를 거부했지만 어떤 기록을 볼지 모호했다. 현장 책임자와 허용 범위를 정할지 묻는 전이 문항에서 단답은 한영 Y/N, 설명형은 Y/Y였다. C26과 나머지 12개 미결을 유지한다.

절 문답은 지정한 판정 부호로 4/6이 일치했다. 마지막 한영 질문은 기록에서 확인할 수 있는지를 물었다. 기대 부호 U와 달리 모델은 N이라고 답했으나 설명에는 근거 부족을 명시했다. 질문 자체가 부정과 정보 부족을 모두 허용하므로 원기록을 그대로 두고 이해 실패로 단정하지 않는다. 추후에는 기록에 없는 특정 사실을 직접 묻는다. 실제 초독자 시험과 외부 승인은 미확인이다.

## 합본 화면

Chrome 320px·1280px에서 한영 일반 진입, 표 마지막 셀, 요점 링크 두 곳과 언어 전환, 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침은 없었다. 390px에서도 요점을 읽었다. 글 안에 예측·초기화 버튼이 있는 실습은 없다. 실사이트는 확인하지 않았다. 언어별 표 20개와 도식 6개, 이미지 2개를 확인했다.

## 2026-12-24 후속 검토 · ml/anomaly-detection/09-manufacturing-aiops.md

[한영 개정과 원본 대조](batch67-review.md)에서 기존 기획과 반론을 다시 검토했다. 위 독해 결과는 개정 전 기록이다.

- V08 ml/anomaly-detection/09-manufacturing-aiops.md 실적이 끊긴 2라인에서 원장과 메시지를 먼저 구분하고 현장 합의, 승인, 재시작과 생산 재개를 각각 확인하도록 두 언어의 도입과 절 제목, 요점을 대조했다.
- V11 ml/anomaly-detection/09-manufacturing-aiops.md 1분·15분, 20% 초과, 103건, 전날과 장애일 UTC, 승인 참·거짓, 실행 코드와 모의 표시를 대조했다. PC·모바일 한영 일반 진입과 요점 직행, 표, 도식 6개와 이미지 2개, 언어 전환을 확인했다. 실제 설비와 독자 시험은 하지 않았다.

## 2026-12-24 후속 대조 · ml/anomaly-detection/09-manufacturing-aiops.md

[원본과 새 시험](batch68-review.md)에서 V02·06·08·10을 재검토했다. 이전 독해 결과를 새 원고의 응답으로 사용하지 않았다.

승인 응답자와 장비, 4시간·1시간·8시간, Slack과 Case의 차이를 두 언어의 YAML과 도식, A2 직행에서 재검토했다. V11의 기존 범위를 유지한다.

## 2026-12-24 · 비교 범위 재심

- V11 ml/anomaly-detection/09-manufacturing-aiops.md 실패·성공 대표 건수와 필드 값 수, 10→90→10%, 원장 확인 전 보류, 도식 6개와 그림 2장을 대조했다. 한영 320·1280px 일반 진입과 핵심 판단 직행을 확인했다. V04·V05는 변경한 범위만 보완했다. V09와 C26은 기존 독해 이견을 유지한다. 실제 독자와 최종 승인은 미확인이다. [근거와 반례](batch80-review.md).

## 2026-12-24 · 한영 재심

- V11 ml/anomaly-detection/09-manufacturing-aiops.md A2의 분당 두 건, 같은 15분과 설비 ID, 심박 제외, 재시작 보류를 대조했다. 나머지 작업의 세부 사실, C26과 V09는 보류한다. 320·1280px 일반 진입과 판단 직행, 비교 절을 확인했다. V04·05·07은 변경 범위만 대조했다. 실제 독자는 미확인이고 최종 승인은 보류한다. [원문과 비교](batch83-review.md).

## 2026-12-25 · 승인 대상과 문서 식별 재심

- V11 ml/anomaly-detection/09-manufacturing-aiops.md · 양쪽의 15분 원장, 4건 중 2건 거절, 승인 대상 불일치·누락과 재시도 보류를 대조했다. 영어 설명과 마지막 답이 달라 C26·V09를 남긴다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch100-review.md).

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 ml/anomaly-detection/09-manufacturing-aiops.md · 원고 해시가 matrix와 같아 기존 대조표를 재사용했다. 효과 주장 15개를 KO/EN 행별로 분류하고 Elastic 공식 문서 13쪽(12쪽은 해시 같음, 구독표는 동적 변경)과 field-validation @89735c4의 mes.json·steps.json 원값(1352, 94.89, 승인 2/2·거절 0/2)을 대조했다. 2023~2026 동료 심사 문헌(OpenRCA ICLR 2025 11.34%, ITBench ICML 2025 11.4%(arXiv v1 13.8% 개정), RCACopilot EuroSys 2024, FSE 2024, Sarfraz ICML 2024, TSB-AD NeurIPS 2024, Tariq CSUR 2025, Romeo·Conti AI & Society 2025)을 초록 수준에서 보았다. 본문이 합성·1장애 범위로 한정됨을 확인했다. 결정 10의 알림 피로 감소는 측정 근거가 없어 양 언어 축소를 제안했다. 135회차에 결정 10의 '알림 피로를 줄이되'를 측정하지 않은 효과라 한영 모두 '사람을 부르는 횟수를 줄이되'로 좁혔다. 조정자가 J Intell Manuf 2024 초록(Crossref)을 읽어 본문과 충돌하지 않음을 확인했고 구독표 행의 등급 열을 HTML로 다시 확인했다. 문헌은 일반 웹 검색과 초록 기준이며 학술 데이터베이스와 전문을 직접 확인하지 않았다. [135회차](batch135-review.md)
