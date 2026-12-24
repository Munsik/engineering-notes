# 검색 06과 이상 탐지 07 · 입력을 어디까지 묶었는가

2026-12-24 한국 시각 11:33:45 시작. main 8261b4a와 열린 Draft e1e8634, 별도 #101·102의 대상 브랜치를 확인했다. 두 원고 초안의 병렬 구간은 11:36:32~11:38:23이다. [사전 조건](../../../labs/editorial-103/windows-and-buckets/plan.md)을 기록하고 11:39:19~11:40:19에 격리된 9.6.0 Trial 노드 두 개를 차례로 실행했다. [두 실행의 요청·응답과 재현 방법](../../../labs/editorial-103/windows-and-buckets/README.ko.md) · [편별 출처 ID와 응답 해시 51행](batch76-sources.tsv). Git 객체와 외부 응답을 구별한다. 조회 성공으로 모든 주장의 근거를 인정하지 않는다.

## 검색 06

- 검색 담당자는 05에서 찾기로 한 필수 절을 07에 넘기기 전에 어디서 순위가 바뀌었는지 확인한다. [편집 전 질문과 별도 계산](../../../labs/editorial-103/windows-and-buckets/fusion-plan.md). 12의 평가와 달리 여기서 남기는 것은 양쪽 후보 목록과 결합 설정이다.
- [415](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever)의 rank_window_size 기본값 10과 [1693](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion)의 size 설명이 다르다. 기존 9.5.5 요청은 [size가 10](../../../labs/search/retrieval-layer/run_in_kibana.js)이라 구별하지 못한다. 12월 24일 [릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)에서도 이 차이를 해소할 근거는 확보하지 못했다.
- 책임자 반론은 반환 건수가 같으면 결합 창도 같다는 것이다. 두 회차 모두 size 2에서 창 2의 1위는 2번(2/62), 생략 및 창 10은 3번(1/63 + 1/61)이었다. 1위 점수 차이는 회차 간 0이다. 다섯 절이면 창 5 이상은 구별할 수 없다. 실무자는 창을 넓혀도 하위 검색이 10개만 주면 11위는 못 받는다고 지적할 수 있다. [별도 모의 계산](../../../labs/editorial-103/windows-and-buckets/fusion-check.py)에서 두 번째 기여를 제거하면 A가 상위 두 자리에서 빠졌다. 창과 공급량을 모두 남기도록 바꿨다.
- 기존 rank1·2.json 재집계에서 정답이 있는 36개 중 BM25 Hit@3 30개, BGE-M3 벡터 36개와 결합 35개, EmbeddingGemma-2 벡터 32개와 결합 34개, 필요한 절 전부 포함 31개가 양 회차 동일했다. 이 클라이언트 결합과 이번 서버 RRF를 분리했다. 과거 요청별 지연과 30/10 EIS 품질, 실사용 질의의 비용 대비 효과는 미확인이다.

## 이상 탐지 07

- 당직자는 06의 입력 확인 뒤 08 실습 전에 예외가 조사 대상까지 지우는지 검토한다. [질문과 비교 조건](../../../labs/editorial-103/windows-and-buckets/interval-plan.md). [466 Count](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions)와 04의 한영 설명으로 확인되는 방향만 남겼다. 화면에서 급증 원인과 배수, 타 탐지기의 점수를 추론한 문장은 삭제했다.
- 책임자 반론은 시간 평균이 같으면 같은 예외를 승인해도 된다는 것이다. 두 회차 모두 6건씩 평균 0.16이었다. 10분 단위로는 [147의 custom_rules](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)에서 actual이 0.25 미만인 구간이 6개와 5개였다. 집계는 서버에서, 조건은 [별도 계산](../../../labs/editorial-103/windows-and-buckets/interval-check.py)으로 대조했다. 표본 하나를 제거하면 판정을 보류하고 복구하면 다시 5개였다. 경계에서 예외를 벗어나도 이상 기록이 생긴다는 보장은 없다.
- 실무자 반론은 기존 1시간 분석으로 10분 작업의 점수를 알 수 없다는 것이다. 기존 anomaly1·2.json의 06base와 06에서 각 2,016건, 정상·약한 변화·강한 변화의 점수 표시값 0.03→0, 88.24→0, 92.07→98.21과 다른 시간 25점 이상 2→0, 3→0, 3→0을 재대조했다. 기록이 없는 경우 요약의 0과 실제 점수를 구분한다. 새 10분 탐지기나 알림은 실행하지 않았다.

## 판정 범위

[자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud) 표에서 RRF와 retrievers는 Enterprise, 이상 탐지와 제공 작업은 Platinum·Enterprise 열을 확인했다. [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect) 9.3 이상 자체 구축의 Enterprise 또는 체험 조건과 [모델별 한도](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)는 계정별 청구액을 보장하지 않는다. 모든 배포의 기능 상태와 실제 계약은 미확인이다.

두 원고의 한국어 a2e4d7e와 영어 8589c8c에서 [모델 대리 독해](../../../labs/editorial-103/windows-and-buckets/reading.py)를 두 번 했다. 검색 한국어는 창 생략 시에도 2번이라고 답했고 영어는 기본값을 확정할 수 있는지 답하지 않았다. 두 1위를 한 문장에 명시한 한국어 5d9969a와 영어 7d61334에서 같은 질문을 두 번 재검사했다. 양쪽 모두 2번과 3번, 기본값 확정 불가를 답했다. 이상 탐지는 전후 모두 25% 경계와 기록 불확실성을 구별했다. 문안별 출력 차이 0바이트. 본문 일부에 대한 모델 응답이며 실제 독자와 핵심 판단 C26은 미결이다.

최종 원고로 한영 일반 진입과 핵심 판단 직행 각 8/8, 320·1280px 언어 전환, 검색 표 12개·도식 2개와 이상 탐지 표 18개·이미지 1개를 확인했다. 페이지 가로 넘침은 0이었다. 독립 웹 실습은 없다. 두 컬렉션에서 확인한 사실과 확인 필요 항목을 분리해 C08만 두 건 기록한다. 검색 V01과 이상 탐지 V11을 별도로 기록한다. 미결과 미등록은 유지하고 최종 승인을 보류한다. [이전 본문](pr100-history-e1e8634.md) · [인계 14편 현황](handoff-7f1a678.md)
