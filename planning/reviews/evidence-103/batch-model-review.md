# 검색 08 모델 교체 검토

## 편집 전 계획

2026-12-22 KST. 기준 리비전 4cc5e96578cd72da5f1582fb0ecf2c45d577117e. 검색 당직 엔지니어 한 명이 임베딩 교체의 승인 여부를 결정한다.

- 매핑 변경이 성공하고 차원이 같으면 기존 문서를 그대로 써도 될까?
- 새 인덱스에서 검색한 결과와 별칭을 거친 결과 중 무엇을 비교할까?
- 전체 건수가 같아도 필수 절이 사라지면 어느 구성으로 돌아갈까?

검색 06의 질의와 정답 절을 입력으로 받는다. 모델 선정과 청크 크기는 06, 생성 답변 채점은 10, 연결 LLM은 09에서 다룬다. 이 글은 같은 문서와 질문에서 질의 모델만 바꾼 경우와 문서까지 다시 임베딩한 경우를 비교한다. ECH 9.5.5의 기존 요약과 로컬 9.6.0 두 회의 질문별 순위를 분리해 읽는다. 호환되는 동일 모델의 엔드포인트 분리는 예외로 검토한다. 산출물은 변경 전·후 대상, 모델, 필수 절 ID와 허용 순위, 실제 순위, 전환·보류·복귀 결정을 적은 변경 기록이다. 동시 쓰기, 무중단, 복구 목표와 서비스별 비용은 입증 범위 밖이다.

## 공개 근거와 재검산

2026-12-22 확인. 원문과 영어판의 기존 제목과 실험 링크를 유지한다. 검색 목차는 새 절 제목에 맞추고 이전 주소에도 앵커를 남겼다.

- [semantic_text의 Parameters](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-reference)와 [Use default endpoints](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration#default-endpoints)에서 값이 없는 경우, 호환성, 검색용 endpoint 우선순위와 9.4 이전 생성 예외를 확인했다. [Dense vector search](https://www.elastic.co/docs/solutions/search/vector/dense-vector)와 [Inference API](https://www.elastic.co/docs/solutions/search/semantic-search/semantic-search-inference)의 검색 경로를 구별하고 [dense_vector의 similarity](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)에서 영벡터와 float 조건을 확인했다.
- [Reindex](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)의 대상 설정, [semantic_text 재사용](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-search-retrieval)의 동일 ID 조건과 [Aliases](https://www.elastic.co/docs/manage-data/data-store/aliases)의 부분 성공을 반영했다. must_exist는 운영 권고로 원 실험과 구별했다.
- [ECH](https://www.elastic.co/subscriptions/cloud)와 [자체 구축](https://www.elastic.co/subscriptions)의 Elastic Inference Service 항목, [Cloud Connect 요건](https://www.elastic.co/docs/deploy-manage/cloud-connect), [EIS 모델 관리](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis), [리전 설정](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-region-and-hosting), [Embedding models 한도](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)를 대조했다. 모델별 GA를 일괄 보증하지 않는다.
- [ECH 원본](https://github.com/Munsik/engineering-notes/blob/main/labs/search/model-dependency/results/ech-9.5.5.json)의 update_inference_id와 alias_switch를 06의 score와 docScore 정의로 비교했다. 36개 기준 절 1위 비율 0.889, 0.000, 0.861은 각각 32, 0, 31건에 대응한다. 540ms와 중복 순위는 단일 기록이다. [로컬 기록](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)의 rank1과 rank2 각각에서 gold가 있는 36개와 vec 앞 세 개의 교집합을 재집계했다. 두 번 모두 네 질문이 빠졌고 긴급 패치 절은 1위에서 5위로 내려갔다. 기존 두 실험은 재실행하지 않았다.

## 반증과 남은 확인

시니어 반론은 endpoint 이름만 다르면 재색인이 불필요할 수 있다는 점이다. 한영 모두 기존 벡터와 호환되는 동일 모델을 예외로 두었다. 책임자 반론은 건수와 복귀 승인 시간만으로도 충분하다는 것이다. 두 언어에서 필수 절이 3위 밖이면 보류하되 허용 범위가 5위라면 그 질문만으로 막지 않는다. 3위는 사례의 화면 조건이다. 재임베딩 비용과 별도 저장 공간, 동시 쓰기 정합성은 배포별 확인이 필요하다.

ECH 원본은 질문별 전체 순위와 독립 반복이 없다. 로컬은 복귀 뒤 건수만 확인했고 모델과 차원이 함께 달라졌다. 무중단, 성능 우열, 복귀 후 품질은 미확인이다. 모델 제공 단계, 실제 독자 검증, 최종 빌드와 화면·권리 확인은 별도다. 보안 정책 실습과 외부 데이터셋은 해당하지 않는다.

## 조정자 대조 · 2026-12-22

[새 대조 계획](../../../labs/editorial-103/scope-and-ranking/plan.md) · [실행과 검산](../../../labs/editorial-103/scope-and-ranking/README.ko.md) · [첫 실행](../../../labs/editorial-103/scope-and-ranking/run1.json) · [둘째 실행](../../../labs/editorial-103/scope-and-ranking/run2.json)

자체 구축 Elasticsearch 9.6.0 Basic에서 네트워크를 격리하고 컨테이너를 바꿔 두 번 실행했다. HTTP 상태, 호스트 목록과 문서 순위의 회차 차이는 없었다. 시간·처리량이나 서비스 가용성을 비교하지 않았다. [과거 기록 검산](../../../labs/editorial-103/scope-and-ranking/historical.py)은 기존 자료를 다시 읽기만 한다.

- V01 search/08-model-dependency.md 착수 당시 main 8261b4a와 PR 4cc5e96의 공통 출처·문체·용어집과 보안 기획·검증 문서는 동일했다. main 체크리스트 49개에 PR의 요점과 검토 항목 등을 더한 54개를 적용한다. 본문 CC BY 4.0, 코드 MIT와 PR에서 덧붙인 제3자 권리·상표 예외를 구별했다. 보안 36편과 허브는 이번 편집 범위 밖이다. 열린 후속 PR과 미커밋 원고를 확인하고 별도 작업 트리에서 작업했다. 공개 시점의 권리 재확인은 남는다.
- V02 search/08-model-dependency.md [검색 6-8](../../collections/06-search.md)의 세 공식 출처에서 float의 길이 조건, kNN으로 검색하는 순서와 inference API의 모델 연결을 대조했다. [기존 질문](../reader-decisions-103.md)은 같은 차원이면 충분한가였다. 06과 같은 질문으로 검증하되 이번에는 전환 여부를 정한다. 두 언어 목차의 일괄 실패 표현을 관측 범위로 줄였다.
- V06 search/08-model-dependency.md 기대 정답 a와 실제 첫 결과를 대조했다. 같은 질의를 두고 새 색인으로 옮기면 b, 질의도 맞추면 a, 둘을 복원하면 a였다. 임베딩 호출 없이 좌표를 정한 결과다. 과거 두 모델의 전환은 65건씩이어도 첫 36개 중 17~20번에서 적중이 달랐다. 필수 절 누락 위험과 재색인 비용을 함께 고려한다. 사용자의 패치 승인 완료 여부는 관측하지 않았다.
- V10 search/08-model-dependency.md 시니어 반론에 따라 같은 모델을 쓰는 별도 endpoint를 예외로 남겼다. 책임자 반론에서 문서 수와 전환 성공만 남겨 보니 긴급 패치 절이 상위 세 건에서 사라지는 문제가 드러나지 않았다. 허용 순위가 5위이면 이 사례만으로 보류할 이유가 없다.

[출처별 식별자와 해시](batch-model-sources.tsv)에서 EIS는 두 구독표의 Enterprise 열, 자체 구축의 Cloud Connect 9.3 이상과 체험 조건, 별도 사용량 과금, 조직별 Jina v5 Small 색인과 검색의 열을 구분했다. 변경 시점에 모델별 지원 상태와 리전, EOL은 다시 확인해야 한다. 9.4 이전 생성 색인 예외를 반영했다. 미리 색인된 벡터의 호환성을 생략한 도식과 동시 변경을 다루지 않은 도식은 조건별 절차와 표로 대체했다. 과거 절 주소는 앵커로 보존했다.

과거 ECH의 결과는 요약만 있고 질문별 순위와 반복 편차가 없다. 로컬의 두 승인 시간 차이는 전환 9.33ms, 복귀 3.03ms다. 암묵적인 무중단 보장을 삭제했다. 기능 단계·기획의 추가 비교 및 일괄 재검증은 C06·08·12·13·21·42~45에 남긴다.

## 독해와 판정

[첫 요점 응답](batch-model-first.jsonl) · [첫 절 문답](batch-model-section-first.jsonl) · [개정 절 문답](batch-model-reader.jsonl) · [질문과 기준](section-questions.tsv)

초안 c2c3a2c에서 최종 한영본 6e35c43·d51d682로 바꿨다. 한국어 전이 단답은 차원만으로 질의 모델을 바꿔도 된다고 두 번 답했다. 설명형은 두 번 모두 호환성 확인을 요구했다. 개정 후 양쪽 자유 응답이 모델과 설정 확인을 짚었지만 단답과 달라 C26을 다시 연다. 첫 절 문답은 5/6이었다. 영어가 복귀 순위 미측정을 이유로 N을 골라 순위가 미확인이라고 명시했다. 아래 수치는 사람 대상 시험과 별개인 로컬 모델의 결과다.

개정 뒤 절 문답 6/6, 전이 단답 1/2, 설명 2/2였다. 같은 차원의 두 모델과 차원이 다른 로컬 두 모델을 섞어 해석하지 않는다. 기존 실험에서 복귀 직후 순위를 모른다는 점은 두 언어가 모두 구분했다.

이번 확인은 V01·02·06·10에 한정한다. V03은 컬렉션 전체의 종료 과제, V04·05는 가용한 모델별 단계와 ECH 원본 및 독립 반복, V07은 이력까지의 공개 범위, V08은 영문 용어와 한영 전체 흐름 재심, V09·11은 단답 불일치와 실제 독해 검토가 남는다. 최근 임베딩 유사도 연구를 이 모델 쌍의 호환 근거로 쓰지 않았다. 두 좌표의 반례는 특정 모델의 우열이나 서비스의 오류 확률을 뒷받침하지 않는다.
