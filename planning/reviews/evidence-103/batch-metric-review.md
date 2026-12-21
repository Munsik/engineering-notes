# 검색 12 · 검색 순위와 모델에 남은 근거

2026-12-21 · 3df1c51 · [한국어](../../../src/content/docs/search/12-context-metrics.md) · [영어](../../../src/content/docs/en/search/12-context-metrics.md)

- V02 search/12-context-metrics.md 이번 개정에서 검색 품질 담당자의 질문 세 가지를 대조했다. 매뉴얼이 1위인데 승인 시간이 빠지면 순위를 먼저 고칠까? 채점 범위를 늘리면 모델 입력도 바뀔까? 첫 정답이 앞당겨지면 재정렬을 배포해도 될까? 06의 후보 검색과 07의 입력 구성 사이에서 같은 질문의 순위와 전달 문장을 대조한다. 생성 모델의 우열과 운영 비용은 다루지 않는다.
- V03 search/12-context-metrics.md [한국어 목차](../../../src/content/docs/search/index.md)와 [영어 목차](../../../src/content/docs/en/search/index.md)의 12번, 숫자가 빠진 사례와 06→07→12→10 순서를 대조했다. 질문 ID, 권한, 문서 버전, 후보와 최종 순위, 실제로 보낸 문장 위치를 기록한다. 문장이 남았는데 답이 틀렸다면 10에서 답과 인용을 검토한다.
- V06 search/12-context-metrics.md s23에서 접속 경로와 허용 시간이 모두 필요하다고 정했다. RRF 3위는 DBGate, 4위는 기본 4시간이다. 채점 범위를 3에서 4로 늘리면 Recall은 0.5에서 1이 된다. 모의 입력에 세 절만 넣으면 여전히 한 사실만 남는다. 네 절을 넣으면 두 사실 모두 남는다. 경로만 요구한 경우에는 세 절로 충분하다. 실제 요청이 어떤 문장을 포함했는지는 별도 기록이 필요하다.
- V10 search/12-context-metrics.md 개정 뒤 배포 책임자의 관점에서 MRR 상승을 근거로 재정렬을 채택할 수 있는지 검토했다. s12에서 교대 시각은 계속 1위지만 인수인계 지침은 3위에서 10위로 밀렸다. 교대 시각만 필요하면 문제가 없지만 인수인계를 준비하려면 상위 세 절로 부족하다. 실무자가 예시 파일의 순위와 평점만 교체하면 된다는 가정도 검증했다. 0과 1만 쓰면 기준값 2에서 채점이 중단돼 두 언어 모두 기준값 설정과 정답 없는 질문의 처리 방법을 보완했다.

## 원본과 재검산

C13·45 · [실행 설정](https://github.com/Munsik/engineering-notes/blob/d134db557220272dd6d457c3d67316b68e21cac7/.github/workflows/measure-context.yml)과 [측정 코드](../../../labs/search/context-metrics/measure.py)의 setup, rank_eval, measure를 대조했다. Ubuntu, Python 3.12, Elasticsearch 9.6.0 단일 노드, heap 768 MB, primary 1개, replica 0개다. 당시와 현재의 측정 코드, 모델 설정, [06의 65개 절과 검색 질문](../../../labs/search/retrieval-layer/corpus.json), [10의 답변 채점표](../../../labs/search/rag-eval/questions.json)는 동일하다.

[첫 회](../../../labs/search/context-metrics/run1.json)와 [둘째 회](../../../labs/search/context-metrics/run2.json)를 Python으로 각각 다시 집계하고 [Node 검사](../../../labs/search/context-metrics/test.mjs)와 대조했다. 72개 질문별 네 방식의 순위 차이는 없다. 06의 36개 질문에서 BM25가 세 건 미만을 반환한 경우는 6개다. Precision@3의 분모를 3으로 고정하면 0.342593, 반환 수를 쓰면 0.439815로 API와 같다. RRF와 재정렬의 MRR@3는 0.953704와 0.967593, nDCG@3는 0.933699와 0.929239다. 세 절 안에서 정답을 모두 찾은 질문은 32개에서 31개로 줄었다. 10의 답할 수 있는 30개 중 재정렬 1위에 필수 표현이 모두 있는 질문은 28개다. q20의 복원 절차와 q22의 보고 지침은 각각 2위다.

[07의 기록](../../../labs/search/context-assembly/results/ech-9.5.5.json) 중 unit_experiment의 일곱 질문에서 문구 일치는 5·6·7·7건, 입력 글자 수 중앙값은 160·477·1,814·546이다. [검사 코드](../../../labs/search/context-assembly/run_in_kibana.js)의 includes와 저장한 메모를 대조했다. 답변 전문이 없어 사실성은 재평가할 수 없다. 이번에는 검색과 모델 호출을 반복하지 않았다.

[채점기](../../../public/labs/context-metrics/score.mjs)에 s23 순위, K=3, 65절의 평점을 고정하고 [예시](../../../labs/search/context-metrics/sample.json)의 threshold만 바꿔 두 번 시험했다. 두 번 모두 2에서 No positive labels로 중단했고 1에서 Recall 0.5, nDCG 0.306574였다.

## 출처와 적용 범위

C05·06 · [기획 6-12](../../collections/06-search.md)는 별도 공식 출처 목록 없이 검색 실험, 실습, 상품 예시를 명시한다. [9.6.0 릴리스](https://www.elastic.co/docs/release-notes/elasticsearch), [retriever 개요](https://www.elastic.co/docs/solutions/search/retrievers-overview)와 [8.16 발표](https://www.elastic.co/blog/whats-new-elastic-8-16-0)의 Elasticsearch 절에서 RRF 정식 출시를 확인했다. [자체 구축 구독표](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf) 10쪽과 [Hosted 구독표](https://www.elastic.co/pdf/subscriptions-cloud-2026-12-07.pdf) 13쪽의 RRF는 Enterprise 열에 표시된다. 실험은 [trial 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/license-settings)을 썼다.

C08·21 · [순위 평가](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-rank-eval)의 Metrics와 Response format, [API v9](https://www.elastic.co/docs/api/elasticsearch/operation/operation-rank-eval)의 Required privileges, [multi_match](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-multi-match-query)의 per-field boosting을 [상품 요청](../../../labs/search/console/12-context-metrics.console)과 대조했다. read 권한, normalize, ignore_unlabeled, unrated_docs와 필드 가중치를 확인했다. 상품 원본과 응답은 없어 지표별 내부 필드나 상품 점수는 확정하지 않는다.

C42·43 · [RRF](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever)와 [내장 재정렬](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/text-similarity-reranker-retriever)의 Parameters에서 rank_window_size가 각각 검색별 결과 수와 재정렬 대상 수를 정한다. 실제 실험은 [Nori](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori), [E5](https://huggingface.co/intfloat/multilingual-e5-small)의 384차원 벡터와 [cosineSimilarity](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-script-score-query)를 사용했다. RRF 상위 10개는 [외부 모델](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1)이 재정렬했다.

C44 · 두 언어의 외부 링크 26개가 순서까지 같다. 한영 상품 요청 본문과 교체용 지표 세 개의 JSON이 각각 Console 예시 네 건과 일치한다. [NIST의 AP 계산](https://github.com/usnistgov/trec_eval/blob/5a3423cf19024371c2ca8c666ac70d83b4a36b71/m_map_cut.c#L57-L78) 원문의 57–78행을 통합 검토에서 직접 열었다. 순위별 누적 정밀도 합을 전체 정답 수인 res_rels.num_rel로 나눈다. 이 글에서 쓰는 전체 정답 수 분모는 공개 채점기와 직접 계산으로 확인했다. 외부 링크 전체의 열람과 인용 검증은 별도로 남는다.

C47 · 한영 모두 실습의 전달 개수는 K 이하라는 조건과 모의 입력의 의미를 명시했다. 실제 요청의 절과 토큰 한도를 재확인한 뒤 근거가 있으면 생성과 인용을 살피도록 했다. 실습 코드와 문구를 대조했으며 화면별 조작이나 독자 이해도는 이 검토로 판정하지 않는다.

## 통합 재심 · 2026-12-21

[출처와 해시](batch-metric-sources.tsv) · [추가 시험](../../../labs/editorial-103/labels-and-events/README.ko.md) [f9c6232](https://github.com/Munsik/engineering-notes/commit/f9c62329b732990173fb51b71840e2089eb98558) · 한국어 [013a0ff](https://github.com/Munsik/engineering-notes/commit/013a0ff5dbbc440cdc1a34d5d2bc43f2d3b57097) · 영어 [63e28e0](https://github.com/Munsik/engineering-notes/commit/63e28e0db462a1866f1b1f9d8fddafffba45e98e)

[첫 응답](batch-metric-first.jsonl)에서 영어 단답은 N, 설명은 Y였다. 자유 응답은 매뉴얼을 다시 확인하라고 했다. 검색 팀이 요청 기록에서 실제로 보낸 문장을 보고 후보 누락과 입력 잘림을 가르도록 한국어 [9f4b10b](https://github.com/Munsik/engineering-notes/commit/9f4b10bbf3516ca92bcad95d4015e6fce344718f)와 영어 [cb7adaa](https://github.com/Munsik/engineering-notes/commit/cb7adaa8c0c5d803c0fc9146c7a61192884a3732)를 수정했다. 동일 문항으로 다시 확인했다. 한국어 단답과 설명은 Y, 영어는 N과 Y였다. 영어 자유 응답은 해당 문장이 모델에 전달됐다고 가정하고 생성과 인용부터 보겠다고 했다. 그 가정은 질문에 없다. C26을 재개하고 실제 요청에서 출발하는지 새 사례로 다시 볼 때까지 보류한다.

[원 실행](https://github.com/Munsik/engineering-notes/actions/runs/50284754270/job/155099723112)의 두 gzip 출력을 각각 복원했다. 두 파일 모두 60,275바이트, SHA-256 a698260791da9177aae78902b45c336c70acb79f2d97493211c1d7eb70e1c8c1이다. JSON으로 읽으면 각 보관본과 같다. 과거 순위를 고정한 새 채점에서는 세 번째 절만 정답이므로 할인 이득은 1/log₂4이고 이상적인 두 정답의 합은 1+1/log₂3이다. API v9의 순위 평가는 Stack 6.2부터 GA이고 RRF retriever의 기본 지원과 내장 재정렬의 선택 기능은 구별한다. 내장 재정렬의 베타 기능에 외부 모델의 결과를 적용하지 않는다. [Hagström 외, ACL 2025 초록](https://aclanthology.org/2025.acl-long.968/)은 실제와 합성 문맥에서 모형이 정보를 활용하는 양상이 달라질 수 있음을 보인다. 이 합성 매뉴얼에서 찾은 표현 수로 운영 답변의 인용 정확성을 추정하지 않는다.

한영 실습은 본문과 직접 주소에서 각각 열었다. 초기 결과와 판단 링크는 숨겨졌다. 한 가지로 예측해 1/2를 확인하고 K만 4로 올려도 1/2였다. 모델 입력까지 네 절로 바꾸면 2/2였다. 초기화 뒤 K와 입력은 3, 결과는 숨김이었다. 0개로 다시 예측해 관측 1/2와 비교하고 같은 언어의 판단으로 돌아갔다. 실습의 언어 전환도 확인했다.

두 번의 오프라인 시험은 결과 파일이 바이트 단위로 일치했다. 새 클러스터를 실행하지 않았다. [발췌 문항](section-questions.tsv) 6개에 대한 [응답](batch-metric-reader.jsonl)은 기호와 근거를 대조했다. 기대 기호와 6개가 일치했다. [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명 포함](../../../labs/editorial-103/reader/transfer/explain.jsonl)은 별도다. 변경되지 않은 질문과 발췌는 입력 해시를 대조해 재사용했다. 실제 초독자 검증은 미확인이다.

로컬 빌드에서 320px와 1,280px 한영 일반 진입, 표, 판단 링크와 언어 전환을 확인했다. 실사이트, 공개 시점의 권리·구독 및 전수 인용 검토는 남았다. 공통 지침에서 V02·03·06·10은 이번 개정에 해당하는 근거를 확인했다. 나머지는 부분 확인만으로 승인하지 않는다.
