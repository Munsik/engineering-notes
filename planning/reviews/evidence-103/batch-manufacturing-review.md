# 제조 AIOps의 승인 범위 검토

## 편집 전 계획 · 2026-12-22

기준은 c964e148032cbffc42a070fefcefec95c69fb1f1의 한영 원고와 색인, 공통 체크리스트, project-v1, 컬렉션 05다. 가상 공장에서 설비 인터페이스 재시작을 판단하는 MES 당직자가 독자다.

1. Track-out이 끊겼을 때 어느 기록을 맞춰 볼까?
2. 로그와 트레이스를 어떤 키로 연결할까?
3. 한 라인의 정비를 어디까지 예외로 등록할까?
4. 거절과 승인이 모두 완료라면 실제 조치를 어떻게 확인할까?

08의 실습 결과 읽기에서 출발해 09에서는 조사, 예외 등록, 재시작 요청을 구분한다. 10에서 넘겨받을 기록은 같은 시간의 라인별 생산 실적과 수집 상태, 실행별 승인 응답, 조치 요청과 복구 확인이다. 05는 예외 동작을 설명한다. 여기서는 한 라인만 멈춘 상황에 그 동작을 적용한다.

판단 기준은 A2의 같은 입력에서 응답을 바꾸면 모의 조치가 승인 때만 남는지다. 단계별 기록과 ML 응답, 원본 YAML을 대조한다. 수집이 끊기거나 다른 라인이 가동 중이면 재시작이나 전체 예외를 보류한다. Stack 9.5 이상 설계와 ECH 9.6.0 합성 입력 두 회의 기존 관측을 구별한다. 전체 연동, 분류 성능, 실설비의 복구 효과는 범위 밖이다.

## 공개 근거와 재검토 · 2026-12-22

- [자체 구축](https://www.elastic.co/subscriptions)과 [ECH](https://www.elastic.co/subscriptions/cloud)의 Anomaly detection 및 Elastic Workflows 행, [Troubleshoot workflows](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting)의 구독 요건을 대조했다. ML 이상 탐지와 Enterprise의 사용자 정의 Workflow를 구분한다. Serverless 구독에 적용하지 않는다.
- [waitForApproval](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval)의 Stack Preview 9.5+ 및 Output, [waitForInput](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input)의 입력을 구분했다. 승인 응답은 response.approved다. [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)의 Calendars and scheduled events에 따라 이미 생성한 결과는 유지하고 예정 구간의 기본 버킷 점수는 0으로 바로잡았다.
- [count functions](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions)와 L3의 메시지 두 종류, 설비별 분할을 대조했다. [Get anomaly records](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 record_score와 typical을 [원자료](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/field-validation)의 mes.mjs, mes.json과 비교했다. 1,352건씩, 전날 0건과 장애 4건, 94.8923점, 지연 600,000μs는 600ms다. 반올림은 labs/editorial-103/rounding의 두 캡처를 참조했다.
- mes.yaml과 steps.json에서 승인 2/2, 거절 0/2, 미진입 0/2의 모의 조치를 확인했다. 거절의 AI 소요는 1,615와 1,549ms다. 전체 완료는 README의 보고로 한정했다. 기존 결과를 다시 읽었으며 새 실행이나 독립 현장 검증은 없다.

## 반증과 미결

- 시니어 운영자의 반론은 Heartbeat가 계속되면 Track-out만 끊겨도 건수가 유지될 수 있다는 것이다. 한영 L3에 별도 집계와 원장 대조를 추가했다. 한 라인의 정비도 전체 작업을 가릴 수 있어 전용 작업을 분리하기 전 공통 등록은 보류한다. 기존 예시 YAML은 이 검사를 자동으로 하지 않는다.
- 현장 책임자는 승인이 끝나도 설비 복구가 입증되지 않는다고 지적할 수 있다. 양쪽 핵심 판단에서 응답, API 요청, 실적 재개를 구별했다. 거절 한 건이라도 실행되면 중단하며 거절 자체가 없으면 비율은 미정이다. 재시도, 실제 복구와 현장 응답 시간, 전체 연결, 배포별 화면과 최종 출판 검사는 남아 있다.

## 독립 재검토 · 2026-12-22

- V01 ml/anomaly-detection/09-manufacturing-aiops.md 열린 Draft c964e14와 main 8261b4a, 다른 두 PR의 변경 경로, 한영 색인과 본문을 확인했다. [판본 대조](project-v1.md)와 같이 두 판본의 출처·한영 문체·용어·보안 기준이 일치한다. main 49개에 PR의 추가 5개를 적용했다. [LICENSE](../../../LICENSE)의 본문 CC BY 4.0, 별도 코드 MIT, 제3자 자료 예외를 대조했다. 공개 시 권리 재확인이 남는다. 두 기술 글에 보안 전용 실습은 없다.

- V02 ml/anomaly-detection/09-manufacturing-aiops.md 08의 결과 읽기와 05의 예외 처리를 조합해도 야간 재시작 승인 범위는 결정할 수 없다. 위 네 질문을 기존 09에 반영했다. 인계 산출물은 라인별 원장과 승인·요청·복구 기록이다. 10에서 운영 루프를 점검한다.
- V06 ml/anomaly-detection/09-manufacturing-aiops.md 표시가 있는 조치마다 승인이 필요하다. [합성 문서 5건](../../../labs/editorial-103/approval-and-grades/check.py) 중 표시가 있는 세 건에 거절 조건만 적용하면 C, 응답 누락까지 포함하면 C와 D가 조회됐다. D를 거절로 합산하지 않는다. 승인이 있어도 표시가 없는 E는 별도로 확인해야 한다. 실험에서 설비는 제어하지 않았다.
- V10 ml/anomaly-detection/09-manufacturing-aiops.md 신속한 재가동을 요구하더라도 승인 단계의 완료만 남기면 거절 둘을 승인으로 오인한다. MES 원장이 정상인 경우에는 수집 문제부터 확인한다. 현장의 명시적 승인과 대상 확인이 없으면 재시작 비용과 오조작 위험을 받아들이지 않는다. 승인 기록이 있어도 조치와 복구 확인은 별개다.

기존 A2 기록의 AI 단계 두 회차 차이는 승인 198ms, 거절 66ms, 미진입 64ms다. 이 값으로 대응 시간을 추정하지 않는다. [시계열 평가 연구](https://papers.neurips.cc/paper_files/paper/2024/hash/c3f3c690b7a99fba16d0efd35cb83b2c-Abstract-Datasets_and_Benchmarks_Track.html)의 표본과 지표 편향 문제를 고려해 단일 장애로 탐지율을 주장하지 않는다. [이벤트 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)의 skip_model_update와 skip_result 기본값은 모두 true다. 모델 결과를 생략한다는 설명을 버킷 자체가 없다는 뜻으로 확대하지 않았다. 버킷 점수는 실행 가이드의 Calendars and scheduled events에 근거한다. 이 설정의 별도 제품 실행은 남았다.

C14·16·27을 확인했다. C15는 전체 지표별 예외, C47은 긴 구현 절의 두 언어 문체 재심이 남았다. 두 자유 답변은 자동 정지를 거부했다. 자동화 범위를 누가 정하는지에 대한 설명은 양쪽 Y였고, 단답은 한영 Y/N으로 갈려 C26을 재개했다.

[원전과 해시](batch-manufacturing-sources.tsv) · [절별 모델 응답](batch-manufacturing-reader.jsonl) · [문항과 기대값](section-questions.tsv) · [요점 독해](../../../labs/editorial-103/reader/transfer/) · [결정 이력](decisions.tsv)

[새 실험](../../../labs/editorial-103/approval-and-grades/README.ko.md)은 각 비교를 별도 Basic 노드 두 개에서 실행했다. 두 실행 사이 기대 ID와 집계 차이는 0이었다. [기존 자료 재집계](../../../labs/editorial-103/approval-and-grades/historical.py)와 별개다. [WHERE](https://www.elastic.co/docs/reference/query-languages/esql/commands/where)의 결측 처리와 대조했다. 절별 질문은 한영 각 세 문항의 기대값과 모두 일치했다. 원고는 한국어 7e4397a와 영어 4caa21c다. 독해 결과는 모델 대리 시험이다. 실제 초독자와 외부 실무자의 승인 기록은 없다.

C05·08·21·42~45는 기획 원전과 모든 사실·수치, 발행 시점 상태와 링크 의미 대조가 남았다. C12·13은 당시 실행 전체를 독립 재현할 기록이 부족하다. 보완 기준 V03~05·07~09·11은 시리즈 종료 과제, 전체 문헌과 실험 조건, 공개 범위·문체, 동선과 독해 확인이 남았다. 발행 보류.

## 합본 화면과 미결

한영 각 320px와 1280px에서 일반 진입, 도입·결과 링크 두 곳, 언어 전환, 표 마지막 셀까지 확인했다. 핵심 판단으로 바로 들어가 도식 렌더 뒤에도 해당 절이 화면에 남는지 검사했다. 각 화면에서 표 20개와 도식 6개, 이미지 2개의 표시를 확인했고 문서 너비 초과는 0px였다. 본문에 별도 실행형 실습 화면은 없다. 링크된 실험의 실제 외부 환경 실행, 실사이트와 실제 독자 확인은 이 검사에 포함하지 않았다.
