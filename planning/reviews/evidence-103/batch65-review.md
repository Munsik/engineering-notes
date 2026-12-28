# 2026-12-24 · 보관한 개정안 10편 재심

한국 시각 01:00:18에 시작했다. 기준 원고는 [f0bd64b](https://github.com/Munsik/engineering-notes/commit/f0bd64b81e13492ee85cc7877e2e350f75d85752)이며 main은 8261b4a다. 기존 개정안의 입력·교체 구간과 결과 해시를 대조했다. 검색 11과 탐지 02의 두 검토가 겹친 시간은 01:02:03~01:04:32다. 이전 제안이 포함된 뒤의 문맥만 고쳤다. 검색 목차의 두 문답은 다른 행이다. 12월 20일 보관 자료와 출처 목록은 이미 0746ab75의 관측 자료와 출처 기록에 포함되어 중복 반영하지 않았다.

[Console](https://github.com/Munsik/engineering-notes/commit/7e891b7f7c49af5a90a7c1d4f83722a606544981) → [한국어](https://github.com/Munsik/engineering-notes/commit/210861f9cb5f90f9c44278d512d9f2bda2c55391) → [영어](https://github.com/Munsik/engineering-notes/commit/4bae7bd8f87c6361d23843ba1c2ae4b3fe3fe087) 순으로 반영했다. 이후 검색 06의 영어 순위를 tenth에서 10th로 표기해 원본 수치 검사를 다시 통과했다. 번역 기준은 한국어 커밋으로 유지했다.

## 업무 판단과 반례

기존 8편은 [추가 검토표](project-v1.tsv)의 편별 기록에서 독자, 선행 판단, 반론을 이어 받는다. 각 행의 단답·설명은 동일 상황에 대한 모델 응답이며 한국어, 영어 순이다. Y는 예, N은 아니요, U는 정보 부족이다. 설명에서 최종 답이 맞아도 이유가 다르면 따로 검토했다.

| 원고 | 변경한 판단과 원본의 한계 | 기준 | 단답 | 설명 | C26 재심 |
|---|---|---|---|---|---|
| [ml/anomaly-detection/11-many-jobs.md](../../../src/content/docs/ml/anomaly-detection/11-many-jobs.md) | 재배치 후 새 입력의 처리를 작업별로 대조한다. 기존 13개와 한도 512개라면 600개 중 101개는 동시 시작 수를 줄여도 자리가 없다. 두 회차에서 494개 중 480개의 재배치를 확인한 96초와 124초를 처리 재개 시각으로 쓰지 않는다. | Y | NN | YY | P · 단답 두 언어에서 자원과 동시 기동 한도를 따로 확인하지 않았다. |
| [search/04-korean-analysis.md](../../../src/content/docs/search/04-korean-analysis.md) | 색인 성공만으로 별칭을 바꾸지 않는다. 도시교통을 분리하는 질의는 예전 색인에서만 a를 찾았고, 붙여서 검색하면 반대였다. 별칭을 통해 둘을 함께 조회하면 차이가 가려진다. 검색기만 바꿨다면 기존 검색기부터 대조한다. | Y | NN | YY | P · 두 언어 단답 모두 같은 복합명사의 색인·검색 토큰을 비교할지 묻는 질문에 N으로 답했다. |
| [search/10-rag-evaluation.md](../../../src/content/docs/search/10-rag-evaluation.md) | 36건 중 수동 판정과 GPT-5.2가 모두 30건을 수용했어도 q17을 놓치고 u02를 거절했다. 변경 절차 오류가 중대하면 전체 일치율로 채점기를 승인하지 않는다. 동일 답안·문항 ID·실제 연결 설정을 확인한다. | Y | YN | YY | P · 영어 단답과 근거형이 갈렸다. |
| [ml/anomaly-detection/06-operations.md](../../../src/content/docs/ml/anomaly-detection/06-operations.md) | 고정된 UTC 한 시간의 처리 합계 12건만으로 복구를 선언하지 않는다. 확정 구간에서 00:15의 0과 00:20의 2가 상쇄됐다. 원본 시각과 대조해 누락이 판단에 영향을 주면 별도 작업에서 재생한다. | N | UN | NU | P · 한국어 단답과 영어 설명이 판단을 유보했다. |
| [search/11-agent-traces.md](../../../src/content/docs/search/11-agent-traces.md) | 문자열 인자를 보낸 두 요청의 도구 span은 모두 없고 토큰은 48,859와 117,721이었다. 요청에 conversation_id를 지정하지 않았고 실제 ID는 요약에 없다. 같은 대화의 오류 둘이 한 행에 묶이는 예시와 구분해 차례별 trace_id와 호출자 기록을 확인한다. | N | NN | UN | P · 한국어 근거형에서 도구 호출 전의 인자 오류를 배제할 수 있는지 유보했다. |
| [detection/02-universal-alerting.md](../../../src/content/docs/detection/02-universal-alerting.md) | Classic 전환 전 발생·회복 수신을 대조한다. 12건의 키를 확인했고 합성 중복은 총계가 같아도 한 건을 가렸다. 별도 정책별 기록에서 08:47~08:50 beta의 rep1 수신이 없어도 08:50 pst3 수신이 있다. 이를 전체 정책 정지로 해석하지 않는다. | N | NN | NN | E 유지 · 발생 알림과 회복을 맞추고 단절·재개 확인 전에는 전환하지 않는 조건을 두 언어에서 대조했다. |
| [search/01-query-languages.md](../../../src/content/docs/search/01-query-languages.md) | 검색 전환 전 원본에서 조사할 ID와 조치 횟수를 먼저 정한다. 합성 로그 100만 건에서 조건에 맞는 677개의 ID를 두 회차 일곱 방식과 대조했다. 같은 ID가 두 결과에서 함께 빠져도 상호 비교로는 찾지 못한다. 부분 응답은 보류한다. | N | YN | NN | P · 한국어 단답에서 건수가 같고 ID가 다른 결과를 동일하다고 답했다. |
| [change/11-upgrade-95-96.md](../../../src/content/docs/change/11-upgrade-95-96.md) | 9.5.7 사전 검사와 9.6.0 실제 배포를 구분한다. notes-big의 시뮬레이션이 ok를 돌려줘도 PUT은 두 회차 모두 400이었다. 클라이언트의 두 좌표 복원과 배포·처리 필드를 함께 확인하기 전에는 전환을 미룬다. | N | YN | NN | P · 한국어 단답과 설명의 전환 조건이 달랐다. |
| [ml/anomaly-detection/08-hands-on-lab.md](../../../src/content/docs/ml/anomaly-detection/08-hands-on-lab.md) | 밀리초 자료의 최댓값에 1을 더한 배타적 종료 시각은 새 절차다. 14,074건의 과거 실행에서 118개 중 점수 내림차순 상위 5개만 남아 80점 이상은 4개와 최소 5개다. 규칙과 일정을 별도로 시험하고 수신을 대조한다. | N | YU | UN | P · 예외를 분리하는 질문에서 한국어 근거형이 유보했고, 별도 영어 질문에서는 기존 설정 복원을 놓쳤다. |
| [search/06-retrieval-layer.md](../../../src/content/docs/search/06-retrieval-layer.md) | 정답 절이 결합 후보에 있는지부터 확인한다. EmbeddingGemma-2의 36문항에서 결합 후 하나라도 맞은 질문은 34개, 모두 찾은 질문은 31개다. 20번의 보고 절이 10위라 상위 세 개에는 없다. 두 창을 함께 바꾼 결과로 어느 창의 효과인지 단정하지 않는다. | Y | NN | YY | P · 재정렬 입력 포함과 최종 반환을 혼동했다. 한국어 설명은 15위를 최종 결과로 단정했다. |

보류 6편을 유지하고 검색 06·11과 이상 탐지 08을 다시 열었다. 탐지 02는 정상 일치만으로 전환하지 않는 근거와 첫 확인 항목, 단절·회복 시험 후 전환 조건이 일치한다. 모델 결과만으로 승인한 항목은 없다. [질문](../../../labs/editorial-103/reader/transfer/scenarios.tsv)과 [추가 질문](../../../labs/editorial-103/reader/transfer/holdout.tsv), 같은 폴더의 responses·explain·holdout, 상위의 after·challenge 기록을 대조했다. 변경된 지문별로 자유 응답 20개, 반론 2개, 단답·설명 각 20개, 추가 질문 6개를 갱신했다. 추가 질문은 이상 탐지 08의 영어 첫 응답에서 기존 설정 복원을 유보했다. 실제 독자 이해도는 미확인이다.

## 새로 등록한 두 편

- V02 ml/anomaly-detection/08-hands-on-lab.md 예외를 적용할 운영자가 07의 시나리오에서 조사할 대상을 고른 상태다. 통지가 줄어든 이유가 규칙인가, 일정인가? 예외 밖의 대상은 남았는가? 05의 예외 선택을 반복하지 않고 기준 작업과 한 가지씩 바꾼 별도 작업을 대조한다. 통지 수신은 결과 API만으로 판단하지 않는다.
- V03 ml/anomaly-detection/08-hands-on-lab.md [이상 탐지](../../../src/content/docs/ml/anomaly-detection/index.md)에서 작업 설계부터 운영 재점검까지 이어진다. 04의 결과 해석을 가져와 Lab 0에서 권한과 샘플을 맞추고 시간·탐지기·대상별 대조표를 남긴다. 이후 계획 정지와 운영 재점검에서 적용할 조건을 고른다.
- V06 ml/anomaly-detection/08-hands-on-lab.md 정상 대상이 사라지면 통지 비용이 줄어도 적용을 보류한다. 같은 입력에 대한 규칙의 결과 제외와 일정의 모델 갱신 제외를 구별한다. 보관 자료 밖의 12월 1일 예시로는 일정 효과가 미확인이다. 통지 여부는 규칙 실행과 수신 기록이 필요하다.
- V10 ml/anomaly-detection/08-hands-on-lab.md 책임자의 통지 절감 주장은 예외 없는 기준선을 빼면 검증할 수 없다. 실무자의 상위 다섯 건으로 전체 이상 건수를 세자는 주장은 정렬을 빼면 첫 실행도 확정할 수 없다. 두 번째는 다섯째도 80점 이상이어서 상한 118개를 유지한다. 새 시간 범위로 제품을 재시험하기 전까지 효과를 단정하지 않는다.

- V02 search/06-retrieval-layer.md 검색 담당자는 05에서 필수 문서를 정했다. 필수 절은 후보에 있는가? 어느 단계에서 사라졌는가? 재정렬 비용을 늘릴지 결정하려고 순위와 절 ID를 남긴다. 07에서 정할 최종 문맥 길이나 답변의 정확도는 이번 결정 밖이다.
- V03 search/06-retrieval-layer.md [검색](../../../src/content/docs/search/index.md)에서 질의 선택부터 문맥 평가까지 이어진다. 색인과 질문 집합을 고정한 뒤 검색별·결합별 순위를 기록하고 [07](../../../src/content/docs/search/07-context-assembly.md)에서 전달할 절을 정한다. 같은 문서라도 보고 대상과 시간을 담은 절이 빠지면 불완전하다.
- V06 search/06-retrieval-layer.md 결합 15위는 창 30의 입력에 들지만 최종 반환 여부는 미확인이다. 비용과 지연을 늘려도 필요한 절이 반환되지 않으면 확대를 철회한다. 질문 20의 등급과 보고 기준을 따로 대조했다. 36개 합성 질문의 적중률로 실제 답변 오류율을 추정하지 않는다.
- V10 search/06-retrieval-layer.md 책임자가 전체 적중률 상승을 근거로 전환을 요청해도 34번 정답은 벡터 1위에서 결합 9위로 밀렸다. 실무자가 두 창을 같이 늘려야 한다고 보더라도 10/10과 30/30만으로 각 효과를 분리할 수 없다. 반환 수를 고정한 30/10은 후속 제안이다. 저장 순위 두 회차에서 빠진 절을 다시 확인했다.

## 재현 범위

[대조 코드](../../../labs/editorial-103/decision-units/recount.py)와 [입력 해시·관측값](../../../labs/editorial-103/decision-units/observations.json)을 함께 남겼다. Python 3.14.2에서 저장소 최상위 기준으로 `python3 -IB labs/editorial-103/decision-units/recount.py`를 별도 프로세스 두 개에서 실행했다. 출력 SHA-256은 두 번 모두 `ebe96538a2f748718df2d7f3deb175670be30cb879bdfb1b4ae2be4adbac3e2c`다. 원본 자체의 두 회차 차이는 보존했다. 대조 코드의 language_ids는 방식 간 일치만 검사한다. 별도 검산에서는 loggen의 seed 42, 호스트 200개, 2026-12-01 00:00 UTC부터 100만 건에서 payment, WARN 또는 ERROR, HTTP 500 이상을 골랐다. 수신 키 교체는 합성 대조다. 이 키와 다른 실험의 정책별 분 단위 요약을 결합하지 않았다. 원본이 요약뿐인 시간과 순위의 개별 응답은 복구하지 않았다. Elasticsearch·Kibana·EIS의 신규 실행이나 성능 비교로 세지 않는다.

[편별 출처와 응답 해시](batch65-sources.tsv)는 [출처 ID](sources.tsv)와 [기능 표시](availability.tsv)에 연결된다. 12월 24일에 확인한 [자체 설치](https://www.elastic.co/subscriptions)와 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Machine learning anomaly detection 및 Anomaly detection rule types by Machine Learning 행은 Platinum·Enterprise, Reciprocal Rank Fusion 행은 Enterprise에 표시됐다. 클라이언트 결합은 이 기능의 이용권을 입증하지 않는다. 해당 계약, Serverless, 과거 실험 계정의 권한은 별도다. [데이터 피드 시작](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)의 end와 [대화 요청](https://www.elastic.co/docs/api/kibana/operation/operation-post-agent-builder-converse)의 conversation_id를 시간 경계와 집계 단위에 대조했다. HTTP 응답은 모든 사실 문장이나 해당 버전의 권리를 보장하지 않는다.

공통 기준 미결은 41편 319건에서 41편 322건으로 바뀌었다. [인계](handoff-7f1a678.md) 14편은 제안 반영을 유지하고 그 안의 미결 101건은 전체에 포함한다. 추가 검토는 42편에서 44편으로 늘었다. 59편은 아직 등록 전이다. 미확인 출처·권리와 독해, 실제 제품 재시험을 남겨 두고 발행을 보류한다.

## 통합 검사

두 언어와 320·1,280px 조합 40건에서 표와 본문 이동, 언어 전환을 확인했다. 같은 조합으로 핵심 판단 직행과 이미지·도식 표시, 검색 목차 두 경로를 별도로 대조했다. 실습 08은 새 Console 파일과 한영 요청 순서·종료 시각·일정 범위를 정적으로 대조했다. 실제 Dev Tools 조작과 새 실험의 통지 수신은 미확인이다. 링크 251쪽, SEO 250쪽, 한영 번역과 원본 대조를 통과했다. 검토표 정합성은 통과했으며 완료 검사는 공통 미결 322건과 추가 검토 미완료로 종료 코드 1이다.

## 검색 11과 탐지 02의 보관 실험

기준 cdaecbf에서 준비한 [실행 계획](../../../labs/editorial-103/span-and-receipt/plan.ko.md), [검증 코드](../../../labs/editorial-103/span-and-receipt/check.py), [1회](../../../labs/editorial-103/span-and-receipt/run1.json)·[2회](../../../labs/editorial-103/span-and-receipt/run2.json) 원본을 대조했다. 서로 다른 Docker 노드의 Elasticsearch 9.6.0 trial 기록이다. 12월 24일에는 `python3 -B labs/editorial-103/span-and-receipt/check.py`를 별도 프로세스에서 두 번 실행해 회차당 요청·응답 52쌍과 부분 결과 여부를 확인했다. 두 검산 출력은 일치했다.

- chat 오류 6행은 키만 바꾸면 한 묶음에서 여섯 묶음으로 바뀌고 복원하면 한 묶음이다. 마지막 키를 빼면 A 5건과 미확인 1건이다. 저장된 첫 쿼리의 took은 627·399ms였다. 차이 228ms를 성능 근거로 쓰지 않는다.
- 두 건의 수신에서 R2를 R1 복사본으로 바꿔도 총계는 유지됐다. 복원하면 룰별 한 건씩이고 두 번째 키를 빼면 한 건은 귀속할 수 없다. 두 회차의 키별 건수 차이는 0건이다. 실제 도구 실행이나 통지 전달은 이 실험으로 입증되지 않는다.

## 12월 24일 검색 06과 이상 탐지 08 후속 검토

[새 실행과 원고 재심](batch66-review.md)에서 두 편의 V02·03·06·10을 재검토했다. 위 표의 응답은 당시 원고 기준이다. 보관한 상위 다섯 건과 이번에 따로 생성한 시계열을 합산하지 않는다.

- V08 search/06-retrieval-layer.md 도입의 매뉴얼과 필수 절 누락에서 출발해 제목과 순위의 관계를 다시 썼다. rerank의 가정과 단일 샤드 실험, EIS 결과를 구분했다.
- V11 search/06-retrieval-layer.md 15위·창 10과 30·가점 50과 1, 비용과 지연 조건을 대조했다. 한영 본문과 요점 직행, 도식 두 개, 표와 언어 전환을 두 화면 폭에서 확인했다. 단답과 설명 불일치로 C26은 보류한다.
- V08 ml/anomaly-detection/08-hands-on-lab.md 첫 질문과 Lab 4~6에서 업무상 조사할 레코드, 예외 설정, 통지 수신을 구별했다. 두 언어에서 집단 비교와 원인 단정을 구분했다.
- V11 ml/anomaly-detection/08-hands-on-lab.md 20건 경계, 일정과 입력 날짜, 168시간 합성 시험과 예측 행 수, 보류와 재검토 조건을 대조했다. 두 화면 폭에서 일반 진입, Lab 5와 요점 직행, 그림 네 개, 표와 언어 전환을 확인했다. 실제 독자와 통지 수신은 미확인이다.

## 2026-12-24 · 비교 범위 재심

- V01 search/06-retrieval-layer.md main 8261b4a와 PR e1e8634의 출처·문체·용어 기준 동일, 추가 5항목과 권리 고지 차이 확인. 열린 #101·102와 한영 검색 색인, 05→06→07 경로를 대조했다. 공개 시 권리 재확인. [근거와 반례](batch76-review.md).

## 2026-12-24 · 비교 범위 재심

- V01 ml/anomaly-detection/08-hands-on-lab.md main 8261b4a와 PR c90476d의 체크리스트 차이 5항, 권리 표시, 동일한 출처·문체·용어 기준과 보안 기준, 한영 시리즈 색인, 05의 예외 설정과 09의 현장 판단, 실습 코드·원본 및 열린 PR #100·101·102를 확인했다. 실제 공개 시 고지를 재대조한다.
- V11 ml/anomaly-detection/08-hands-on-lab.md 점수 50 이상, 10건, 145·146과 161·162, 통지와 실제 사고 미확인을 대조했다. 일반 진입·판단 직행과 언어 전환, 표와 그림 네 장을 320·1280px에서 확인했다. V09와 C26은 대리 독해 재심을 남긴다. 실제 독자와 최종 승인은 미확인이다. [근거와 반례](batch79-review.md).

## 2026-12-24 · 비교 범위 재심

- V11 search/06-retrieval-layer.md 반환 2건과 창 10·11, 순위 상수 60, 23번의 3→4위, 일반 필터와 직접 knn의 차이, 도식 두 개를 대조했다. 한영 320·1280px 일반 진입과 핵심 판단 직행을 확인했다. V04·V05는 변경한 범위만 보완했다. V09와 C26은 기존 독해 이견을 유지한다. 실제 독자와 최종 승인은 미확인이다. [근거와 반례](batch80-review.md).

## 2026-12-24 · 요점과 근거 재심

- V11 ml/anomaly-detection/08-hands-on-lab.md 복원 전후와 초기화 뒤 시점, 24시간 분모, 기존 0건과 합성 0건의 차이를 한영에서 확인했다. 320·1280px 일반 진입과 판단 직행, 변경 문단의 모델 대리 독해를 대조했다. V04·05·07은 이번 변경분에 한정한다. 기존 요점 전이 시험의 불일치가 남아 C26·V09와 최종 승인은 보류한다. 실제 독자 시험은 미확인이다. [원전과 비교](batch82-review.md).

## 2026-12-24 · 이상 탐지 08의 시각 표기 재확인

- V11 ml/anomaly-detection/08-hands-on-lab.md 영문 스냅샷 날짜와 2027년 1월 16일 UTC 정오를 원본에 맞춰 대조했다. 한영 일반 진입·요점·Lab 8 직행과 수정 뒤 독해 기록은 [후속 확인](batch83-review.md)에 남긴다. C26·V09 및 최종 승인은 계속 보류한다.

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 ml/anomaly-detection/08-hands-on-lab.md · 정의·의무(구독 등급·권한), 구현 동작(시작·종료 경계, 룰·일정 기본값, 예측·복원·초기화), 효과 주장(요점의 보류·재검토, 판단 표 7행)을 나눴다. 2026-12-26 구독 두 쪽(자체 구축 해시 변경, 등급 동일)과 ML 요건·라이선스·9.6.0 출시일, 공식 문서 15쪽을 다시 받아 구절을 대조했고 8.15·8.19·9.6 샘플 작업 설정이 같고 8.19 화면 경로만 다름을 확인했다. web1·web2와 합성 run1·run2 원 파일에서 본문 수치를 재집계했다. 2023–2026 동료 심사 연구(ICSE-SEIP 2024 억제 정책, NeurIPS 2024 평가 편향)는 초록만 읽었고 Elastic 룰·캘린더 효과를 다룬 연구는 찾지 못해 본문이 합성 2회로 한정한 범위를 유지한다. 9.5.5 Lab 3 값(C42·C45)과 실제 독자 시험은 이 항목 밖이다. 문헌은 일반 웹 검색·OpenAlex·Crossref와 초록 기준이며 학술 데이터베이스와 전문을 직접 확인하지 않았다. [136회차](batch136-review.md)

## 156회차 보존한 응답 재검산

[반례와 원자료](batch156-review.md) · [인용 대조](batch156-sources.tsv)

- V05 ml/anomaly-detection/08-hands-on-lab.md 9.5.5의 원 응답과 12월 18일 실행 전 기대가 없다. 수치 비교에서 두 자료를 제외하고 12월 27일 [실행 전 계획](../../../labs/anomaly-detection/hands-on-lab/rerun-local/PLAN.md)과 [두 환경](../../../labs/anomaly-detection/hands-on-lab/rerun-local/results)의 요청·응답, [예외 주입 계획](../../../labs/editorial-103/rank-and-calendar/plan.ko.md)과 [합성 복원 계획](../../../labs/editorial-103/revert-and-context/plan.ko.md)을 대조했다. 첫 시각 이동 오류를 보존했다. E1 통합 작업의 3위 점수는 두 곳 모두 97.02662로 예상 97.24162 ±0.005를 벗어났다. E3는 118건의 확정 레코드 전체, 기여도 100/222, 버킷 100/1,460만 보존했다. 두 합성 주입 시각의 결과와 주변 네 시각의 사후 관측을 분리했다. 50점 이상 시각이 같아도 전체 집합이 달라 예외 적용을 보류한다. 동시 적용의 단독 효과, 통지·누락 비용·성능·정확도는 판정하지 않는다.
- V07 ml/anomaly-detection/08-hands-on-lab.md 저자의 [기존 그림 게시 확인](../asset-sources.md)은 유효하다. 9.5.5로 귀속된 화면 네 장의 제품·환경 이력을 독립 확인하지 못해 이 쌍에서만 이미지 참조를 뺐다. 원본은 보존하고 모듈 작업 구성과 집계 입력, 기본 그룹과 샘플 ID, 탐지기 번호·분할 및 예측 내역을 [9.6.0 설정과 응답](../../../labs/anomaly-detection/hands-on-lab/rerun-local/results)으로 대체했다. [샘플 출처](../../../labs/editorial-103/provenance/README.md)는 유지했다.
- V09 ml/anomaly-detection/08-hands-on-lab.md 동시 적용 조건에서 한쪽의 효과로 단정할 수 없다는 첫 조치와 예외 없는 기준, 두 개의 별도 작업, 기간·로그 고정, 전체 확정 레코드 비교, 실제 수신 기록의 필요를 한영에서 구분했다. 이전 전이 단답의 불일치를 보존하고 개정 후 대리 독해 결과를 아래에 따로 기록했다.
- V11 ml/anomaly-detection/08-hands-on-lab.md 두 언어의 44종 49회 인용, 기준 작업을 분리할 때의 입력과 기간, 통지 자료의 부재, 예측과 복원 상태의 차이를 대조했다.
