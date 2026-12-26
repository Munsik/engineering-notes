# ML 이상 탐지 03 메모리와 규모

## 편집 전 계획 · 2026-12-22

대상은 서비스 확장 전에 기존 호스트별 작업의 한도 변경을 승인할 ML 운영자 한 명이다. 검토 기준은 4cc5e96578cd72da5f1582fb0ecf2c45d577117e의 두 언어 원고·색인과 공통 54항목 및 보완 기준이다.

1. 15분마다 보이는 호스트 수가 같아도 전체 대상이 늘면 추정을 다시 해야 하나?
2. 종료 시점 사용량이 설정값보다 크면 바로 한도를 올릴까?
3. 열기 응답이 성공이면 새 작업에 노드가 배정됐다고 보고 전환해도 될까?

기존 03에서 한도 유지·변경과 배치 보류를 나눈다. 01에서 분할 목적을 정한 뒤 02에서 정한 분석 간격을 고정한다. 06은 변경 순서, 09는 influencer 입력, 11은 여러 작업의 배치 한계와 노드 장애를 맡는다. 새 글이나 추가 실습 화면은 만들지 않는다.

기존 9.6.0 합성 실험의 총 호스트 수 한 변수, 15분 작업의 두 종료 통계와 노드 없는 네 조합을 원본과 대조한다. 추정과 실제 학습, 요청 수락과 할당을 각각 분리한다. 예외는 한도보다 큰 바이트와 정상 상태가 함께 나온 경우, 대기 중인 성공 응답이다. 산출물은 구간과 분할값 수, 추정값, 처리 건수, 메모리 상태와 최고치, 할당 근거를 담은 작업별 변경 기록이다. 실제 입력 누락·상태 변화 또는 단일 노드 배치 실패 때 결정을 다시 연다. 자체 구축과 Elastic Cloud Hosted 9.x에 한정한다. 연속 관찰이 없는 구간의 최고치, 임계 도달 시각, 증설 시간, 탐지율과 비용 효과는 추론하지 않는다.

## 공개 출처와 적용 범위 · 2026-12-22

- [공식 규모별 지침](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) 1~4절, 7절, 9~11절에서 단일 노드·전체 여유, 전용 index 전환, 모델 범위 표시, 새 대상 모델링 중단과 재생 판단, 결과·스냅샷·점수 보관을 구분했다. [ML 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)의 자동 메모리 계산, 수동 비율, 클러스터 한도, 대기 설정을 확인했다. 90%는 전제 세 가지가 있는 예시다.
- Elasticsearch v9 [추정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory) Request body의 두 cardinality 항목과 Required privileges, [통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) Response의 data_counts·model_size_stats·assignment_explanation, [경보](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) Model memory limit reached를 대조했다. 60%는 경보 문서의 설명으로 한정했다.
- [생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 analysis_limits와 model_prune_window, [수정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)의 allow_lazy_open·보관과 저장 주기, [열기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-open-job)의 node 응답을 대조했다. [Kibana 9.5.0 변경 기록](https://www.elastic.co/docs/release-notes/kibana) #266590에서 편집 화면의 Apply 추가를 확인했다. 별도 GA 표기는 생략했다.
- [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud) Anomaly detection 행과 등급 표제를 확인했다. 자체 구축 Platinum의 기존 고객 조건을 반영했다. 초안 검토에서 확인하지 못한 등급별 표시는 아래 조정자 대조에서 확인했다. 운영 루프의 custom rule·annotation·AI 생성 기능은 이 글 범위 밖이다.

## 기존 원본 재검산 · 2026-12-22

- [추정 두 회차](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts) run1·2의 6~7행에서 15m count, host.name의 두 역할, bucket 최대 500 고정, 전체만 500→5,000일 때 각각 26mb→167mb였다. 두 조건 모두 회차 간 차이 0이다. 모델 학습과 실제 한 달 기록은 없다.
- [입력 생성기](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/console.py)의 5분 간격 지연 시간, high_mean 한 개, 16mb와 [ECH 통계](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)의 각 회차 첫 응답에서 ID 끝이 -15m인 작업 두 건만 추렸다. 각 4,032건, closed·ok, 27,570,176 − 27,312,128 = 258,048바이트다. 두 번째 회차는 실행 순서가 반대다. 호스트 수 추정 사례와 입력·목적이 다르다.
- [노드 없는 두 회차](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/lazy) run1·2의 5~20행에서 설정, 생성, 열기와 첫 통계를 순서대로 묶었다. 단일 옵션으로도 대기가 가능해 두 옵션이 모두 필요하다는 예비 예상은 깨졌다. 회차마다 네 조건 중 세 건은 200·빈 node·opening, 한 건은 429·closed로 같았다. 회차 안에서는 앞선 대기가 남았다. 배치 완료 시간, 복구, 메모리가 찬 노드에는 적용하지 않는다.

## 반론과 재검토

시니어 운영자 관점에서 종료 시점 ok와 건수 일치만으로 전체 구간의 모델링을 보증할 수 없다. 실행 중 상태 이력과 최고치를 추가로 수집하도록 고치고, 누락이 우려되면 원본을 보존해 새 작업으로 재생하도록 했다. 한도 대비 바이트 비율로만 판정한다면 두 기록 모두 오분류된다.

서비스 책임자 관점에서 추정치 증가만으로 증설을 승인하면 불필요한 비용이 생기고, 열기 성공만 믿고 전환하면 분석 공백이 생긴다. 부하 구간의 여유와 처리 건수, 노드 배정을 각각 확인하도록 두 언어의 도입·표·예외와 판단을 대조했다. 단일 노드에 들어가지 않는 경우 전체 여유만으로 승인할 수 없다.

기존 글 개정이며 보안 정책·대화형 실습·외부 데이터셋·효과 비교가 없다. 초안 검토에서는 재집계만 했다. 공개본 권리와 링크, 최종 합본 검사·화면과 독자 검토는 별도 확인 대상이다.

## 조정자 대조 · 2026-12-22

[새 대조 계획](../../../labs/editorial-103/scope-and-ranking/plan.md) · [실행과 검산](../../../labs/editorial-103/scope-and-ranking/README.ko.md) · [첫 실행](../../../labs/editorial-103/scope-and-ranking/run1.json) · [둘째 실행](../../../labs/editorial-103/scope-and-ranking/run2.json)

자체 구축 Elasticsearch 9.6.0 Basic에서 네트워크를 격리하고 컨테이너를 바꿔 두 번 실행했다. HTTP 상태, 호스트 목록과 문서 순위의 회차 차이는 없었다. 시간·처리량이나 서비스 가용성을 비교하지 않았다. [과거 기록 검산](../../../labs/editorial-103/scope-and-ranking/historical.py)은 기존 자료를 다시 읽기만 한다.

- V01 ml/anomaly-detection/03-memory-and-scale.md 착수 당시 main 8261b4a와 PR 4cc5e96의 공통 출처·문체·용어집과 보안 기획·검증 문서는 동일했다. main 체크리스트 49개에 PR의 요점과 검토 항목 등을 더한 54개를 적용한다. 본문 CC BY 4.0, 코드 MIT와 PR에서 덧붙인 제3자 권리·상표 예외를 구별했다. 보안 36편과 허브는 이번 편집 범위 밖이다. 열린 후속 PR과 미커밋 원고를 확인하고 별도 작업 트리에서 작업했다. 공개 시점의 권리 재확인은 남는다.
- V02 ml/anomaly-detection/03-memory-and-scale.md [탐지 기획](../../collections/05-detection-alerting.md)의 03·06·09 역할과 [기존 질문표](../reader-decisions-103.md)의 작업 수 고정 질문을 함께 검토했다. 호스트 교체를 별도로 확인하도록 기존 글과 양쪽 목차를 개정했다.
- V06 ml/anomaly-detection/03-memory-and-scale.md a,b와 a,b에서 두 번째 구간만 c,d로 바꾸고 복원했다. 15분씩 두 구간의 최대 2대는 같아도 전체 호스트는 2→4→2대였다. 전체 수를 작게 잡으면 새 대상의 분석 공백, 과대 산정하면 증설 비용이 생길 수 있다. 호스트 집합은 직접 확인했으나 이 집합으로 학습하거나 증설하지 않았다.
- V10 ml/anomaly-detection/03-memory-and-scale.md 담당자의 두 반론을 검토한 뒤 저장 응답에서 실제 적용 한도가 빠진 점을 두 언어에 추가했다. 기존 4,032건의 종료 상태가 같아도 중간 상태와 누락을 배제할 수 없다. 호스트 교체가 없으면 전체와 구간 수가 같은 대조군으로 돌아간다.

[출처별 식별자와 해시](batch-mem-sources.tsv)에서 구독표는 Machine learning anomaly detection 행의 체크 표시를 대조했다. 자체 구축 Basic·Platinum·Enterprise·종료된 Gold 순으로 미제공·제공·제공·미제공이며 Hosted는 Standard·Gold·Platinum·Enterprise 순으로 미제공·미제공·제공·제공이다. 기존 고객 조건을 별도 표기했다. API 권한은 구독 등급과 별개다. 추정은 manage_ml, 통계는 monitor_ml이다.

기존 노드 부재 시험 20개 요청과 설정 대조 시험 26개 요청을 각 두 회차 검산했다. 필드 역할에 따라 달라지는 분모와 단위를 정의하고, 설정 표와 별도로 처리 건수·상태·할당을 확인하는 순서를 제시했다. 별도 03 기획 출처 목록은 확인되지 않아 C05를 유지한다. 기능 단계와 모든 예외, 과거 실험의 환경·근거 연결과 수치별 인용은 C06·08·13·21·42~45에 남긴다.

## 독해와 판정

[첫 요점 응답](batch-mem-first.jsonl) · [첫 절 문답](batch-mem-section-first.jsonl) · [개정 절 문답](batch-mem-reader.jsonl) · [질문과 기준](section-questions.tsv)

초안 c2c3a2c에서 최종 한영본 6e35c43·d51d682로 바꿨다. 첫 자유 응답은 두 언어 모두 상태만 짚었고 영어 전이 설명은 U였다. 작업 수와 분할값을 첫 문장에서 구분한 뒤 두 언어 모두 분할 필드의 고유값부터 확인했다. 전이 단답·설명은 모두 N이다. 판단을 바꿀 상태와 확인할 통계가 양쪽에 있어 C26을 유지한다. 첫 절 문답은 4/6이었다. 영어가 influencer 밖 입력과 실제 학습량 질문을 잘못 판단해 모델을 학습하지 않은 조건을 보강했다. 아래 수치는 사람 대상 시험과 별개인 로컬 모델의 결과다.

개정 뒤 절 문답 5/6, 전이 단답과 설명 각각 2/2였다. influencer가 아닌 필드를 추가해도 추정값이 그대로라는 영어 설명 뒤에 Y가 나와 기준 N과 달랐다. 실제 사용량 미확인 질문은 두 언어에서 U였다. 절의 해석과 실제 초독자 검토를 V09·11에 남긴다.

이번 확인은 V01·02·06·10에 한정한다. V03은 컬렉션 전체의 종료 과제, V04·05는 버전별 단계와 실제 사용량·재현 범위, V07은 이력까지의 공개 범위, V08은 양 언어 전체 재독과 용어 일관성 재심이 남는다. 기존 메모리 상태와 설정 표를 보존하되 설정과 관측을 구별했다. 최근 연구에서 같은 입력·설정의 제품 동작을 독립적으로 검증하는 자료를 확보하지 못해 탐지 효과나 용량 절감률은 주장하지 않는다.
