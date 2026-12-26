# 6. 원하는 데이터를 빠르고 정확하게 찾기

2026-12-23 [03 재심](../reviews/evidence-103/batch-search-review.md). 02에서 필드 조건을 정한 뒤 메시지 검색에 필터를 더할 때와 조건을 바꿀 때를 구분한다. 같은 건수 안에서 빠진 ID와 새로 포함된 ID를 남긴다. 대상이 달라지면 시간 비교를 보류하고 04에서 분석한 토큰을 확인한다.

2026-12-22 [검색 02 재심](../reviews/evidence-103/batch-pairing-review.md). 결제 시도가 실패한 요청과 결제 및 다른 서비스 오류가 함께 있는 요청을 나눈다. 두 [nested 쿼리](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-nested-query)가 각각 같은 부모를 돌려줘도 한 시도에서 일치했는지 확인한다. 03에서 집계하기 전에 제외해야 할 요청 ID를 확인한다.

2026-12-22 개정 검토. 04에서 분석한 토큰으로도 같은 상품을 놓칠 때 [05](../reviews/evidence-103/batch-restore-review.md)에서 기존·신규 질의의 필수·제외 ID와 복원한 전체 규칙을 대조한다. 누락을 먼저 해결하고 06에서 후보를 만드는 방법을 고른다.

2026-12-22 [02 재검토](../reviews/evidence-103/batch-boolquery-review.md). 검색 01에서 고른 요청을 결제 화면에 적용한다. 같은 건수라도 허용하지 않은 ID가 들어왔는가? 다섯 조건 중 하나까지 빠져도 된다면 어느 비율을 지정할까? 운영 필터를 고정한 두 번의 검색으로 허용 목록과 비교한다. 조건을 결정한 뒤 03에서 집계와 비용을 확인한다.

## 2026-12-22 개정 범위

08은 06에서 정한 질문과 정답 절을 그대로 쓰고, 필수 질문별 허용 순위를 전환 전에 정한다. 새 색인과 질의 모델을 함께 검증하고 실제 복귀 후 순위까지 남긴다. 이번에는 과거 복귀 건수와 합성 벡터의 복귀 순위를 분리했다. [근거와 반론](../reviews/evidence-103/batch-model-review.md)

더 빠른 검색이 같은 대상을 찾았는지 묻는다. 02의 필드 타입을 고정하고 03에서 결과 ID와 집계를 먼저 대조한다. 한국어 분석 차이는 04로, 순위와 근거 품질은 12로 이어진다. 기대 문서, 누락과 비용, 채택·철회 조건을 한 질문에 대해 기록하면 끝낸다. [03의 실험 한계와 반례](../reviews/evidence-103/batch-search-review.md)를 확인한다.

Observability, Security 중심 독자와 관심사가 달라서 별도 축으로 둡니다.
한국어 검색을 기본 시나리오로 씁니다.

- 폴더: `src/content/docs/search/`
- labs: `labs/search/`
- 배포 형태: self-managed와 ECH만 다룹니다. Serverless는 국내에서 제공되지 않아 범위에서 뺐습니다(2026-11-29).
- 순서: 검색 효율화(6-1에서 6-5)를 먼저, semantic search와 RAG 구성(6-6에서 6-9)을 이어서, 그 구성의 품질 평가와 trace 관측(6-10에서 6-12)을 마지막에. 6-6을 구성 중심으로 바꾸고 context 조립(6-7)을 새로 넣으면서 모델 의존성은 6-8, agent 운영은 6-9로 번호를 옮겼습니다(발행 전이라 URL 영향 없음, 2026-11-30).

---

## 6-1에서 6-5. 검색 효율화 (발행)

2026-12-21 [01 재검토](../reviews/evidence-103/batch-lang-review.md). 결제 오류를 찾는 개발자가 화면 조건을 서비스로 옮긴다. 건수가 같으면 같은 오류인가? 한 필드에 값이 둘이면 어느 문서가 빠질까? [다중값 연산](https://www.elastic.co/docs/reference/query-languages/esql/esql-multivalued-fields)과 [행 확장](https://www.elastic.co/docs/reference/query-languages/esql/commands/mv_expand)을 [태그 네 건](../../labs/editorial-103/search-scope/)에 대조했다. 실행 위치와 매핑을 기록하고, 빠진 ID와 추가된 ID를 따로 남긴다. 필수 조건은 02, 집계 순서는 03과 연결한다. 이 시험으로 순위와 속도는 결정하지 않는다.

2026-12-21 [05 개정 검토](../reviews/evidence-103/batch-syn-review.md). 검색 운영자는 04에서 토큰을 확인한 뒤 규칙을 바꾸고 기존 질의를 유지할 수 있을까? 세트 저장 성공과 분석기 갱신 성공을 어떻게 가를까? 캐시를 우회해도 결과가 빠지면 무엇을 복원할까? [세트 교체](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym)와 [한 규칙 갱신](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym-rule)을 대조하고 [갱신 응답과 요청 캐시](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers)를 확인한다. [기존·신규 표현](../../labs/editorial-103/keep-matches/)과 [한국어 후보 삭제](../../labs/editorial-103/rule-check/) 후 질의별 기대 ID, 제외할 ID와 복구 결과를 남긴다. 캐시가 남은 내부 원인과 06의 검색 방식 선택은 이 실험으로 정하지 않는다.

2026-12-21 [04 재심](../reviews/evidence-103/batch-nori-review.md). 누락 ID의 색인 당시 기록을 무엇으로 확인할까? 단어를 저장하지 않은 필드라면 현재 분석만으로 원인을 확정하지 않는다.

2026-12-21 [한국어 분석 재검토](../reviews/evidence-103/batch-nori-review.md). 03에서 정한 기대 문서와 실제 ID를 대조한다. 04에서는 색인과 검색에 남은 토큰으로 사전 변경 후 재색인 여부를 판단한다. 같은 대상을 다른 말로 찾는 문제는 05로 넘긴다.

| 번호 | 파일 | labs | 요지 |
| --- | --- | --- | --- |
| 6-1 | `search/01-query-languages.md` | `labs/search/query-languages/` | 언어 일곱 가지, 고르는 순서, 기능별 언어, 옮길 때 차이 |
| 6-2 | `search/02-query-dsl.md` | `labs/search/query-dsl/` | filter context와 cache, `minimum_should_match` 함정, 매핑 세 가지 비교, 요청 시점 최적화 |
| 6-3 | `search/03-esql.md` | `labs/search/esql/` | command와 GA, 검색 함수와 점수, pushdown, text 필드 차이, anti-pattern 실측 |
| 6-4 | `search/04-korean-analysis.md` | `labs/search/korean-analysis/` | `decompound_mode`, 품사 필터와 stoptags 함정, 사용자 사전 변경과 재색인 |
| 6-5 | `search/05-synonyms.md` | `labs/search/synonyms/` | 사전과 synonym 역할, Nori와 조합 함정, lenient 시한폭탄, 검증 절차, request cache |

남은 일
- [x] 화면 캡처 13장(2026-11-29, ECH 9.5.5)
- [ ] 확인 필요로 남긴 것: synonym reload 뒤 request cache가 남는 이유(소스), 숫자 ID `keyword` 권장의 효과가 드러나는 규모, `must`에서 query cache에 들어간 절, 9.5 runtime search(preview)에서 계산한 열의 `MATCH`가 0건인 이유
- [x] 영문판 번역 때 `en/elastic/index.md`도 같이 갱신
- [x] 영문판

---

## 6-6. semantic search와 RAG의 검색 계층 구성: 문서 준비, chunking, embedding, hybrid

상태: `발행` (2026-11-30)
예정 파일: `search/06-retrieval-layer.md`, `labs/search/retrieval-layer/`

### 방향 결정 (2026-11-30)

처음 계획은 "도입 전에 무엇을 측정할까"였습니다. 방향을 바꿔 **어떻게 구성하고 어떤 순서로 진행하는가**를 중심에 둡니다. 측정은 진행 방법의 한 단계로만 다룹니다.
절마다 두 단계로 씁니다. 먼저 어떤 제품을 쓰든 정해야 하는 것과 판단 기준을 쓰고, 이어서 Elastic에서는 그것을 어떻게 하는지 씁니다. Elastic은 여러 해결 방법 가운데 하나로 두고, Elastic에서 구현하는 방법은 설정과 API로 구체적으로 보여 줍니다.
현장에서 RAG를 프로덕션에 올릴 때 가장 오래 걸린 일은 chunking, 그리고 hybrid 검색에서 text와 vector 가중치, reranking을 정하는 일이었습니다. 이 두 가지를 가장 깊게 다룹니다.

모델 범위 (2026-11-30): 한국어 환경이 기준이라 ELSER는 다루지 않습니다(공식 문서도 영어 권장). embedding과 reranker는 EIS의 Jina 모델만 다룹니다. ML node에 모델을 직접 배포하는 방식도 이 글에서는 다루지 않습니다.

### 이 글이 답하는 질문

- 원본 문서(PDF, 위키, 게시판, 매뉴얼)는 색인 전에 무엇을 정리해야 하나
- chunk는 어떤 크기, 어떤 경계, 어떤 겹침으로 자르나. 한국어 문서에서 다른 점은 무엇인가
- embedding 모델은 무엇을 보고 고르나: 언어, 최대 입력 길이, 차원, 저장과 메모리
- dense, sparse, lexical 가운데 무엇을 쓰고, hybrid는 어떤 방식으로 합치나
- reranking은 언제 넣고 몇 건에 적용하나
- 이 순서를 어떻게 진행하나. 무엇부터 바꾸고 무엇으로 확인하나

### 목차 초안

1. 업무 문제: "벡터 검색을 붙였는데 답이 엉뚱하다"
2. 검색 계층의 구성 요소 (mermaid: 원본 → 정리 → chunking → embedding → 색인 → 질의 → 결합 → rerank → context 조립(6-7))
3. 문서 준비
   - 공통: 구조 보존(제목 경로, 표), 중복과 버전 정리, 권한, 날짜, 출처 메타데이터
   - Elastic: ingest pipeline과 attachment processor, 미리 자른 배열을 `semantic_text`에 넣는 방식, 메타데이터 필드 매핑. PDF와 이미지를 Markdown으로 바꾸는 EIS Jina Reader(`document_extraction`)는 Stack preview 9.6이라 예정 기능으로 한 줄만
4. chunking
   - 공통: 고정 길이와 구조 기반의 차이, 겹침의 효과와 비용, chunk에 문서 제목이나 경로를 붙이는 방법, 표와 목록
   - 한국어: 띄어쓰기 단위 word 수와 모델 token 수가 크게 다름. 같은 word 수 기준이 모델 입력 한도를 넘는지 확인
   - Elastic: `chunking_settings`의 `sentence`(기본, 250 word, 1문장 겹침), `word`, `recursive`(Stack GA 9.1, markdown과 plaintext separator, 사용자 정의 정규식), `none`. endpoint 수준과 필드 수준 설정, 바꾸면 재색인해야 하는 점, chunk를 문자 offset으로 저장하는 점
5. embedding 모델과 차원
   - 공통: 다국어 성능, 최대 입력 길이, 차원과 저장량, quantization이 정확도와 메모리에 주는 영향, 모델을 바꾸면 전체 재색인
   - Elastic: EIS의 Jina embedding. `jina-embeddings-v5-text-small`(1024차원, 입력 최대 32K token), `jina-embeddings-v5-text-nano`(768차원, 8K token), `jina-embeddings-v3`. ECH 9.4+에서는 `semantic_text`의 기본 endpoint가 `.jina-embeddings-v5-text-small`. endpoint의 `dimensions`로 더 짧은 vector를 받는 방법(Matryoshka 방식). `semantic_text`는 64차원 이상이면 `bbq_hnsw`로 자동 quantization(9.1), float는 `bfloat16`(9.4)
   - EIS를 쓸 때 정할 것: 요청이 처리되는 region(ECH는 가장 가까운 EIS region, 서울 배포는 도쿄로 감. self-managed는 Cloud Connect로 us-east-1), region preference(Stack GA 9.5), 데이터 보관 0일과 학습 미사용, 모델별 rate limit(요청 수와 token 수), token 단위 과금. 보안성 심의 대응은 7-5와 연결
6. hybrid
   - 공통: lexical이 이기는 질의(모델명, 코드, 고유명사, 짧은 키워드)와 semantic이 이기는 질의(서술형, 바꿔 말한 질의). 순위 기반 결합(RRF)과 점수 기반 결합(가중 합)의 차이, filter를 먼저 거는 이유
   - Elastic: `rrf`와 `linear` retriever, `semantic_text`의 pre-filter(9.3), Nori 필드와 `semantic_text`를 한 index에 두는 매핑, ES|QL `FORK`와 `FUSE`(상태 확인 필요)
7. reranking
   - 공통: cross-encoder를 앞단 결과 상위 몇 건에만 거는 이유, 지연과 비용
   - Elastic: `text_similarity_reranker` retriever와 EIS의 Jina reranker. `jina-reranker-v2-base-multilingual`(cross-encoder, 입력 1K token, 넘으면 자동으로 나눔), `jina-reranker-v3`, `jina-reranker-v3.5`(listwise, 131K token). `rank_window_size`는 기본값부터 시작. reranker rate limit(분당 요청 수)이 검색 동시성의 상한이 되는 점
8. 진행 방법
   - 질의 30에서 50개와 기대 문서를 먼저 정한다
   - lexical 기준선 → semantic → hybrid → rerank 순서로 한 번에 하나씩 바꾸고 같은 질의로 비교
   - 비교 방법: `rank_eval` 또는 스크립트(6-6 lab에서 retriever 지원 여부 확인)
9. 판단 기준 요약

### labs 실험 설계

- 데이터: MIRACL ko 부분집합(판정된 문서와 무작위 방해 문서, Apache-2.0, corpus는 Wikipedia 기반이라 출처 표기)과 직접 만든 한국어 운영 매뉴얼형 Markdown 문서 묶음(제목 구조가 있는 문서로 `recursive` 비교용)
- 실험 A, chunking: 같은 문서를 `sentence` 기본값, `sentence` 작은 크기, `recursive` markdown, 미리 자른 배열로 넣고 chunk 수, 색인 시간, 검색 결과 비교
- 실험 B, 한국어 길이와 token: Jina v5 tokenizer(Hugging Face 공개 모델)로 한국어 문서의 word 수 대비 token 수를 재고, 같은 문서를 영어로 쓴 경우와 비교. EIS는 token 단위로 과금하고 token 수로 rate limit을 걸기 때문에 색인 시간과 비용 예측에 씀
- 실험 C, 모델과 차원: Jina v5 text small(1024차원), v5 text nano(768차원), small에 `dimensions`를 줄인 endpoint, v3를 같은 질의로 비교. index 크기, 색인 시간, 검색 지연, 결과 순위
- 실험 D, hybrid: Nori lexical, semantic, `rrf`, `linear`(가중치 몇 가지)를 질의 유형별로 비교
- 실험 E, rerank: hybrid 결과에 Jina reranker v2, v3, v3.5를 걸었을 때 순위 변화와 지연, `rank_window_size` 기본값과 늘린 값 비교
- 실험 F, 운영: 대량 색인에서 EIS rate limit(429)에 닿는 조건과 bulk 크기, 재시도 동작
- 산출물: 데이터 준비 스크립트, 매핑과 endpoint 정의, `.console`, 평가 스크립트, 결과 JSON

### lab에서 쓸 수 있는 것 (2026-11-30 확인)

- ECH 9.5.5, Enterprise, ML node 32GB 1대(`use_auto_machine_memory_percent: true`, ML 메모리 약 24GB)
- EIS endpoint(미리 만들어진 것): `.jina-embeddings-v5-text-small`, `.jina-embeddings-v5-text-nano`, `.jina-embeddings-v3`, `.jina-reranker-v2-base-multilingual`, `.jina-reranker-v3`, `.jina-reranker-v3.5`, `.jina-embeddings-v5-omni-small`, `.jina-embeddings-v5-omni-nano`
- ML node는 필요하면 계속 늘려도 됨(2026-11-30 사용자 확인)

### 공식 출처

- [semantic_text reference](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-reference)
- [Configuring chunking](https://www.elastic.co/docs/explore-analyze/elastic-inference/inference-api#infer-chunking-config)
- [Set up and configure semantic_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration)
- [Hybrid search with semantic_text](https://www.elastic.co/docs/solutions/search/hybrid-semantic-text)
- [Linear retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/linear-retriever), [RRF retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever), [Text similarity reranker retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/text-similarity-reranker-retriever)
- [Jina models](https://www.elastic.co/docs/explore-analyze/machine-learning/nlp/ml-nlp-jina)
- [Elastic Inference Service](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis), [Region and hosting](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-region-and-hosting), [Rate limits](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)
- [Ranking evaluation](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-rank-eval)

### 확인할 사실

- [x] 기본 chunking: `sentence`, 250 word, 1문장 겹침. word와 문장 경계는 ICU4J로 판단 (2026-11-30)
- [x] `recursive`: Stack GA 9.1, markdown과 plaintext separator group, 사용자 정의 separator. 너무 크면 `sentence`로 내려감 (2026-11-30)
- [x] `chunking_settings`를 바꾸면 기존 문서는 재색인해야 반영 (2026-11-30)
- [x] `semantic_text` dense는 64차원 이상이면 `bbq_hnsw` 자동(9.1), float는 `bfloat16` 자동(9.4) (2026-11-30)
- [x] Jina v5 text small 1024차원, 32K token. v5 text nano 768차원, 8K token. reranker v2는 1K token에서 자동으로 나누고, v3.5는 listwise로 131K token (2026-11-30, Jina 모델 문서)
- [x] EIS region: 도쿄(ap-northeast-1)를 포함한 8개 AWS region. ECH는 가장 가까운 region으로 보내고 self-managed(Cloud Connect)는 us-east-1. region preference는 Stack GA 9.5. Jina 요청은 Elastic 인프라 안에서만 처리 (2026-11-30)
- [x] EIS Jina 모델의 데이터 보관 0일, 학습 미사용 (2026-11-30, 모델 목록 CSV)
- [x] rate limit(조직, 모델별): Jina v5 small과 nano는 검색 분당 60,000 요청과 6,000,000 token, 색인 분당 30,000 요청과 30,000,000 token. v3는 검색과 색인 모두 분당 6,000 요청. reranker v2, v3, v3.5는 분당 600 요청과 6,000,000 token. 넘으면 429 (2026-11-30, rate limit 문서)
- [x] Jina v5 text small 상태가 문서마다 다름: EIS 페이지는 Stack preview 9.4, 모델 목록 CSV는 GA 9.3. lab(ECH 9.5.5)의 endpoint metadata는 `status: ga`. 쓸 때 다시 확인하고 기준 블록에 적음
- [x] text small endpoint에서 `dimensions: 256`으로 endpoint를 만들면 256차원 vector가 나옴. 기본 endpoint는 1024차원, `cosine`, 처리 region `ap-northeast-1`, chunking `sentence` 250/1 (2026-11-30, lab ECH 9.5.5 실행)
- [x] `semantic_text` dense 질의의 자동 pre-filter는 Stack GA 9.3이다. match를 감싼 bool의 term은 적용되지만 nested는 제외한다. 직접 knn은 knn.filter를 지정한다. (2026-12-24)
- [x] `linear` retriever의 GA 버전과 normalizer 종류
- [x] ES|QL `FORK`, `FUSE`의 상태(`RERANK`는 다루지 않음)
- 다루지 않음: `rank_eval`에서 retriever 사용 가능 여부(비교는 스크립트로 함)
- 다루지 않음: MIRACL corpus의 Wikipedia 라이선스 표기 방법(직접 만든 문서 묶음으로 바꿈)

### 작업 항목

- [x] 데이터 준비(직접 만든 사내 IT 운영 매뉴얼 18개 문서, 질의 36개로 바꿈)
- [x] 실험 A에서 E 실행과 캡처
- [x] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)
- [x] 영어판

---

## 6-7. 검색 결과를 LLM context로 조립하기: context engineering layer

2026-12-21 [검색 07 재심](../reviews/evidence-103/batch-context-review.md). 06에서 찾은 매뉴얼에 예외가 있는데 답에서 왜 빠졌을까? 관련 절이 입력에 있었는가? 인증 주체가 바뀌었는가? [검색 크기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search), [절 반환 순서](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-search-retrieval)와 [도구 권한](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions)을 대조한다. [필수 절 비교](../../labs/editorial-103/record-sets/)는 순위를 고정한 후보 확인이다. 요청별 절 ID와 버전, 제외 이유를 남기고 전체 답의 평가는 10에서 다룬다.

상태: `발행` (2026-11-30)
예정 파일: `search/07-context-assembly.md`, `labs/search/context-assembly/`

### 방향 (2026-11-30)

검색은 맞는 문서를 찾았는데 답이 틀리는 경우가 많습니다. 원인은 대개 LLM에 무엇을, 얼마나, 어떤 형태로 넘겼는지에 있습니다. 이 글은 검색 결과와 prompt 사이의 계층을 다룹니다.
6-6과 같은 구조로, 공통 판단 기준을 먼저 쓰고 Elastic에서 하는 방법을 이어서 씁니다.

### 이 글이 답하는 질문

- 문서 전체, chunk, chunk와 앞뒤 문맥 가운데 무엇을 넘기나
- 몇 건을, 몇 token까지 넘기나. 비슷한 chunk가 겹치면 어떻게 하나
- 출처, 날짜, 문서 버전을 어떻게 붙여서 답에 인용하게 하나
- 사용자가 볼 권한이 없는 문서가 context에 들어가지 않게 하려면
- 문서가 바뀌거나 지워지면 검색 결과와 답에 언제 반영되나
- 대화가 이어질 때 질의를 어떻게 다시 쓰나
- agent가 검색을 tool로 쓸 때 무엇을 정해 주나
- 잘못된 답이 나왔을 때 어느 단계가 문제였는지 어떻게 찾나

### 목차 초안

1. 업무 문제: "검색은 맞는데 답이 틀린다"
2. context 조립 단계 (mermaid: 질의 재작성 → 권한 필터 → 검색 → 선택과 중복 제거 → 형식 맞추기 → LLM → 출처 표시 → 기록)
3. 넘길 단위: 공통 판단 / Elastic의 semantic highlighting으로 관련 chunk만 꺼내기, chunk offset, `_source` 필터링
4. 양과 다양성: token 예산, 상위 k, 같은 문서의 chunk 묶기 / Elastic `diversify` retriever(Stack preview 9.3)
5. 출처와 최신성: 메타데이터를 context에 넣는 형식, 갱신과 삭제 동기화
6. 권한: 질의 filter, filtered alias, DLS(7-2 연결), agent가 사용자 권한으로 검색하는지 / Agent Builder의 Kibana feature 권한과 Elasticsearch index 권한
7. 질의 재작성과 대화 맥락
8. agent tool로 내보내기: Agent Builder index search tool, ES|QL tool, MCP server. Context Engine은 Stack experimental 9.6이라 한 줄만
9. 기록과 실패 분석: 질의, 검색 결과, 넘긴 context, 답을 같이 남기기 / Agent Builder trace, LLM observability
10. 판단 기준 요약

### labs 실험 설계

- 6-6의 index를 그대로 씀
- 같은 질문에 문서 전체, 상위 chunk, chunk와 앞뒤 문맥을 넘겼을 때 context token 수와 답의 차이 기록
- 권한이 다른 두 사용자(DLS 역할)로 같은 질문을 했을 때 context에 들어간 문서 비교
- Agent Builder에 index search tool을 만들고 trace에서 tool 호출과 넘긴 결과 확인
- 산출물: 매핑, 역할 정의, 질의 묶음, 결과 기록, 캡처(semantic highlight 결과, Agent Builder trace)

### 공식 출처

- [semantic_text reference: highlighting](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-reference)
- [Diversify retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/diversify-retriever)
- [Agent Builder permissions](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions)
- [Agent Builder tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools)
- [RAG](https://www.elastic.co/docs/solutions/search/rag)
- [Context Engine](https://www.elastic.co/docs/explore-analyze/ai-features/context-engine) (Stack experimental 9.6)

### 확인할 사실

- [x] `diversify` retriever: Stack preview 9.3, `semantic_text` dense 대상은 preview 9.4 (2026-11-30)
- [x] Agent Builder 권한: Kibana feature 권한과 Elasticsearch cluster, index 권한이 따로 걸림 (2026-11-30)
- [x] Context Engine: Stack experimental 9.6, Serverless experimental (2026-11-30)
- [x] `semantic_text` highlighting의 버전, 반환 단위(chunk), 정렬 옵션
- [x] Agent Builder의 index search tool이 사용자의 권한으로 검색하는지, API key로 검색하는지
- [x] Agent Builder trace가 남는 위치와 읽기 권한(보존 기간은 다루지 않음)
- [x] `_source`에서 vector를 빼는 기본 동작(버전별)

### 작업 항목

- [x] 6-6 index 재사용 실험, DLS 역할 실험, Agent Builder trace 캡처
- [x] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)
- [x] 영어판

---

## 6-8. 외부 embedding, LLM 제공자가 바뀌어도 버티는 설계

상태: `발행` (2026-11-30)
예정 파일: `search/08-model-dependency.md`, `labs/search/model-dependency/`

### 이 글이 답하는 질문

- 외부 embedding 모델이 바뀌거나 출력이 조금 달라졌더니 색인이 거부된다. 왜 그런가
- `dot_product`와 `cosine` 중 무엇을 골라야 하나
- 모델을 교체할 때 서비스 중단 없이 재색인하려면
- 외부 LLM 제공자의 파라미터나 제한이 바뀔 때 영향을 줄이려면

### 독자와 전제

- 외부 모델 API로 vector search나 RAG를 운영하는 개발자
- 기준: Elasticsearch 9.x, dense_vector, inference endpoint

### 범위

다룸:

- 업그레이드만으로 모델이 바뀌는 경우: `inference_id`를 생략한 `semantic_text`는 버전마다 기본 endpoint가 달라, 업그레이드 뒤 새로 만든 index에 다른 모델이 들어갈 수 있음(공식 문서 경고). 첫 사례로 씀
- similarity 선택: `dot_product`가 요구하는 정규화 조건과 `cosine`의 차이 (공식 문서 기준)
- inference endpoint로 모델 의존성을 한곳에 모으는 구성
- 모델 범위: 6-6과 같이 EIS의 Jina 모델 기준. 교체 시나리오는 `jina-embeddings-v3` → `jina-embeddings-v5-text-small`(같은 1024차원이지만 다른 vector 공간), small → nano(1024 → 768차원), `dimensions`를 줄인 endpoint로 바꾸는 경우
- EIS 쪽 변화에 대비하기: 모델 EOL 날짜(모델 목록의 EOL 열), region preference를 바꿨을 때 모델을 쓸 수 없게 되는 경우(문서: 허용 region 밖이면 실패하고 다른 region으로 넘기지 않음), rate limit 429
- 모델 교체 절차: 새 필드나 새 index에 색인 → 검증 → alias 전환
- 차원 수와 quantization 선택이 교체에 주는 영향
- 외부 호출 실패와 지연을 감시하는 방법

다루지 않음:

- 특정 외부 제공자의 정책 변경 이력

### 목차 초안

1. 업무 문제: "모델 쪽이 바뀌었을 뿐인데 검색이 깨졌다"
2. 외부 모델에 의존하는 지점: 색인 시점, 검색 시점
3. 설계 결정: similarity, endpoint 구성, 교체 전략
4. 구현: 매핑 예시, alias 전환 절차
5. 검증: labs에서 정규화되지 않은 벡터 주입, 모델 교체 시나리오
6. 운영: 감시 지표, 교체 체크리스트
7. 판단 기준 요약

### labs 실험 설계

- 로컬에서 생성한 벡터로 재현 (외부 API 없이)
  - `dot_product` 매핑에 단위 길이에서 약간 벗어난 벡터를 넣어 동작 확인
  - 같은 데이터를 `cosine`으로 넣어 비교
- 모델 교체 시나리오: 차원이 다른 두 벡터 집합으로 새 index 구성 → alias 전환, 전환 중 검색 결과 확인
- 산출물: 매핑, 스크립트, 결과

### 공식 출처

- [Dense vector field type](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)
- [Dense vector search](https://www.elastic.co/docs/solutions/search/vector/dense-vector)
- [Semantic search with the inference API](https://www.elastic.co/docs/solutions/search/semantic-search/semantic-search-inference)

### 확인할 사실

- [x] `dot_product`: float이면 문서와 query 벡터 모두 unit length여야 함. 허용 오차 수치는 문서에 없음(lab에서 확인) (2026-11-30)
- [x] dense_vector 기본 similarity `cosine`(bit는 `l2_norm`), 색인 때 unit length로 정규화. 384차원 이상 기본 index_options `bbq_hnsw` (2026-11-30)
- 다루지 않음: inference endpoint의 재시도, timeout 관련 설정 공개 범위
- [x] semantic_text에서 inference endpoint를 바꿀 때의 제약

### 작업 항목

- [x] 재현 스크립트 작성과 실행
- [x] 교체 절차 체크리스트 작성
- [x] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)

---

## 6-9. Agent Builder, Workflows를 프로덕션에 올릴 때

상태: `발행` (2026-11-30)
기존 글 `search/09-agents-in-production.md`를 검색에 유지한다. [2026-12-22 재심](../reviews/evidence-103/batch-agentops-review.md)에서 검색 도구의 권한과 예약 회차별 수신 확인을 연결했다. 경보 전달은 탐지와 알림 01을 참조한다.

### 착수 조건 확인 (2026-11-30)

- [x] GA 상태: Agent Builder는 Stack preview 9.2, GA 9.3+. Workflows는 Stack preview 9.3, GA 9.4+. 둘 다 Serverless GA
- [x] 권한: Agent Builder `permissions.md`, Workflows `authorization.md` 공식 문서 있음
- [x] 확장과 실행: Workflows `settings`의 timeout, concurrency, max-step-size. 실행 기록을 보는 Elastic Workflows integration
- [x] 정의 백업과 복구: 공식 문서에서 찾지 못함. Kibana API로 정의를 내보내고 넣는 방법을 제 방법으로 쓰고, 그 사실을 밝힘
- [x] 스케줄 실행 누락: 놓친 실행을 다시 돌리는지 문서에 없음. 실행 기록으로 누락을 감지하는 방법으로 씀

### 답할 질문

- 어떤 권한 모델로 사용자와 agent의 접근을 제한하나
- 사용자와 실행 수가 늘 때 무엇이 병목이 되나 (concurrency, LLM connector 한도)
- agent, tool, workflow 정의를 어떻게 버전 관리하고 백업하나 (4-5, 4-6과 연결)
- 스케줄 실행이 누락되면 어떻게 알아채나
- 외부 LLM 연결을 바꿀 때 영향은 무엇인가 (6-8과 연결)
- 폐쇄망에서 쓸 LLM connector를 어떻게 구성하나

### 공식 출처

- [Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/elastic-agent-builder)
- [Workflows](https://www.elastic.co/docs/explore-analyze/workflows)
- [Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)
- [Elastic Workflows integration](https://www.elastic.co/docs/reference/integrations/elastic_workflows)

### 작업 항목

- [x] 기획안 작성과 확인
- [x] lab 실험(권한, concurrency, 정의 내보내기와 넣기, 실행 기록 감시)
- [x] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)
- [x] 영어판

---

### 6-9 개정의 공식 출처

2026-12-22 [이번 검토](../reviews/evidence-103/batch-toolscope-review.md)와 [두 회차 원본](../../labs/editorial-103/restart-and-tools/). 08에서 검토한 모델 의존성에 실행 계정과 회차별 수신 여부를 더한다. [Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/elastic-agent-builder)는 Stack 9.3부터, [Workflows](https://www.elastic.co/docs/explore-analyze/workflows)는 9.4부터 GA다. [EIS](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)의 요청 및 토큰 한도와 실제 호출 비용을 구분한다. 정상 신호가 미래 시각이면 수신처 기록부터 확인한다. 기존 원고의 사전 계획 여부는 미확인이다.

- [예약 권한](https://www.elastic.co/docs/explore-analyze/workflows/authorization) How to keep a user's privileges current에서 저장과 Enabled 전환이 모두 이후 실행의 키 갱신에 해당함을 확인했다. [서비스 계정 시험](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account)은 전체 저장본에 한정한다. 서비스 계정을 쓴 부모에서 자식으로 넘어갈 때와 외부 커넥터는 자격 증명을 별도로 확인한다. [에이전트 권한](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions)의 HTTP API tools도 실제 호출 작업 권한을 요구한다.
- [실행 이력](https://www.elastic.co/docs/api/kibana/operation/operation-get-workflows-workflow-workflowid-executions) Query parameters에서 시작·종료 시각의 필터와 실행을 일으킨 주체를 확인했다. 예정 구간만 조회하면 뒤늦게 시작한 회차는 빠질 수 있다. 현행 v9의 조회 방식이며 과거 9.5.5에서 모든 매개변수를 시험한 기록은 없다. [대시보드](https://www.elastic.co/docs/reference/integrations/elastic_workflows) Execution Overview의 기본 production 필터와 Requirements의 Enterprise, Kibana 9.6.0 이상을 명시했다. 패키지 0.1.0의 기술 미리 보기와 Workflows 자체의 단계를 분리했다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Workflows 행은 직전 구독표 검토와 대조했다. 개인 계약과 과금은 미확인이다.
- [동시 실행 설정](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings) Concurrency control은 스페이스 안에서 평가한 키를 공유한다. [경보 트리거](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers)의 첫 번째 호스트 표현식이 다른 호스트까지 각각 묶어 준다는 오해를 줄이도록 배치를 나누는 조건을 추가했다. [릴리스 노트](https://www.elastic.co/docs/release-notes/kibana) #303000의 활성 또는 일시 중지 실행이 있는 서비스 계정 워크플로 삭제 거부와 아래 ID 재생성 실패는 서로 다른 요청이다.

## 6-10. RAG와 agent 답 품질 평가

[2026-12-22 개정](../reviews/evidence-103/batch-raggrade-review.md)은 07·12에서 확인한 인용 근거와 10의 문항별 판정을 연결한다. 답을 고정하고 오류 방향과 실제 실행 ID를 대조한 뒤 11에서 호출 이력을 확인한다.

상태: `발행` (2026-12-15)
파일: `search/10-rag-evaluation.md`, labs: `labs/search/rag-eval/`

### 답할 질문

- 질문 세트를 어떻게 만들고, 무엇으로 채점하나 (결정론적 검사와 LLM judge)
- judge 점수를 얼마나 믿을 수 있나 (직접 붙인 라벨, 반복 채점, judge 모델 교체)
- 구성을 바꿨을 때 회귀를 잡는가, 아무것도 안 바꿨을 때 오탐이 나는가
- judge 비용은 얼마이고 어디서 세나

### 작업 항목

- [x] 9.6.0 ECH lab에서 네 구성(base, norerank, doc, flash) 실행, judge 세 모델로 재채점
- [x] base, flash 답 72개 직접 라벨
- [x] Workflows로 점수 index와 ES\|QL rule, 예약 트리거를 제거한 복사본의 수동 실행 확인. 일일 예약은 미확인
- [x] 초안, 영어판

### 6-10 개정의 공식 출처

2026-12-22 [개정 검토](../reviews/evidence-103/batch-gradepairs-review.md). 07과 12에서 확인한 근거와 답을 고정한다. 수동 판정이 같은 수라도 오류가 바뀔 수 있다. 문항별로 두 구성의 오류를 맞춰 보고 빠진 점수가 있으면 배포 비교를 보류한다. 최초 기획 시점은 미확인이다.

- [AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) 도입의 모델 지정과 Note에서 ai.prompt의 connector-id, ai.agent의 inference-id 선택, Generative AI 커넥터의 사용 중단 예고를 확인했다. [Kibana 9.6.0](https://www.elastic.co/docs/release-notes/kibana)의 변경 내역과 구분했다. 미지정 시 다른 환경의 기본 모델은 확정하지 않는다.
- [Workflows의 Setup and permissions](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting)에서 자체 구축과 Hosted의 Enterprise 조건, [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect)에서 Hosted Enterprise의 자동 설정과 자체 구축 EIS의 Enterprise 또는 무료 체험 예외를 확인했다. [EIS](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis)의 Monitor your token usage는 사용량 조회 절차다. [Hosted](https://www.elastic.co/subscriptions/cloud)와 [자체 구축](https://www.elastic.co/subscriptions) 구독표로 실제 청구액을 알 수 없다.
- [Rating Roulette, Findings of EMNLP 2025](https://aclanthology.org/2025.findings-emnlp.1361/)의 초록은 여러 과제에서 반복 판정의 변동을 다룬다. 여기서 같은 근거를 본 Sonnet 세 회차의 오답 ID 다섯 개는 일치했다. 이 표본으로 다른 구성의 변동 폭을 예측하지 않는다.
- [평균의 누락 처리](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-avg-aggregation)와 [값 수](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-valuecount-aggregation)를 대조했다. 두 문서에 점수가 하나면 평균의 분모는 1이다. [기존 실험](../../labs/search/rag-eval/)의 집계 시작 시각으로 저장 완료 시각은 알 수 없다.

## 6-11. Agent 실행을 trace로 관측하고 알림 걸기

2026-12-21 [개정 검토](../reviews/evidence-103/batch-trace-review.md). 에이전트 실행 상태와 호출자의 HTTP 응답을 분리한다. 도구를 호출하기 전 실패는 chat span과 대조한다. 사용량을 판단할 때 대화 차례와 대화 ID를 따로 기록하고 ID가 없으면 미확인으로 남긴다.

상태: `발행` (2026-12-15)
파일: `search/11-agent-traces.md`, labs: `labs/search/agent-traces/`

### 답할 질문

- 기본 설정에서 trace에 무엇이 남나
- trace로 agent 비용을 셀 수 있나
- 실패가 trace에 어떻게 찍히고, 공식 알림 예제는 무엇을 놓치나
- 미리 만든 대시보드에서 보이지 않는 것은 무엇인가

### 작업 항목

- [x] 6-10 평가 실행의 trace 집계, 실패 세 가지를 일부러 만들어 trace 확인
- [x] 공식 예제와 조건이 다른 규칙 두 개 실측(반복 일치와 경보 유지·복구), 대시보드 확인
- [x] 초안, 영어판

## 6-12. 검색 지표와 context 평가

2026-12-21 [개정 검토](../reviews/evidence-103/batch-metric-review.md). 06의 정답과 07의 전달 범위를 질문별로 연결한다. 이진 평점은 기준을 1로 바꾼다. 채점한 절과 전달한 절이 다른 경우를 적고 근거가 있는데 답에서 빠지면 10에서 생성과 인용을 확인한다.

상태: `발행` (2026-12-18)
파일: `search/12-context-metrics.md`, labs: `labs/search/context-metrics/`

- [x] ES 9.6.0 단일 노드에서 72개 질문을 두 번 검색하고 BM25, 벡터, RRF, 외부 재정렬 비교. 07편의 운영 DB 사례 및 10편의 답변 평가와 연결
- [x] 한·영 실습과 오프라인 채점기로 같은 검색 순위를 채점하고 누락 근거 확인
- [x] 상품 검색용 Dev Tools 예시, 한국어와 영어 본문

## 6-2. 필터를 추가한 뒤의 검색 대상

2026-12-21 [개정 검토](../reviews/evidence-103/batch-dsl-review.md). 01에서 쿼리 언어를 정한 뒤 결제 로그 검색 담당자가 고른다. 장애를 먼저 볼 것인가? 장애만 볼 것인가? 결과 수가 같아도 빠지거나 추가된 ID가 있는가? 필수 조건과 가점을 구분하고 포함·제외 ID 목록과 최종 요청을 남긴다. 비용 제한은 운영 06에서 다룬다.

- [Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query)의 기본값을 같은 절에 적용한다. [쿼리 캐시](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)와 [요청 캐시](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache)의 단위를 구분하고 [날짜 경계](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)의 포함 범위를 확인한다.
- [x] [기존 실험](../../labs/search/query-dsl/results/)의 준비 요청과 시간 통계 분모를 분리했다. [새 실험](../../labs/editorial-103/series-and-filters/)에서 세 문서로 조건을 바꿨다가 되돌렸다.
- [ ] 확인 필요. 기존 결과 D의 개별 ID, 캐시에 들어간 절과 숫자 ID 매핑별 성능이 뒤집히는 규모는 확인하지 못했다.

### 6-1 보완 · 2026-12-22

[일곱 표현](../../labs/search/query-languages/)의 건수와 필수 문서 목록을 분리한다. [MV_EXPAND](https://www.elastic.co/docs/reference/query-languages/esql/commands/mv_expand)로 값을 펼친 뒤 문서별 조치가 중복되는지 [네 문서](../../labs/editorial-103/scope-recheck/)로 대조한다. [기능별 검토](../reviews/evidence-103/batch-langcheck-review.md)에서 연계 기능 전체의 구독 조건과 실제 발송 결과는 확인 필요.

### 04 개정 검토 · 2026-12-22

상품 검색 운영자가 사전 변경 전후의 예상 ID와 구문 결과를 남긴다. 정확한 상태명으로 대상을 고를 때는 정상과 비정상이 한 토큰으로 합쳐지는지도 본다. 동의어 처리는 05에서 잇는다. [근거](../reviews/evidence-103/batch-norirecheck-review.md)

### 검색 08 개정 검토 · 2026-12-22

검색 담당자는 전환과 복귀 각각에 대해 필수 절의 허용 순위와 실제 순위를 기록한다. 07에서 사용할 문맥을 고르기 전에 필요한 절이 후보에 남는지 확인한다. 09에서는 에이전트 실행 결과를 대조한다. [근거](../reviews/evidence-103/batch-modelrank-review.md)

### 검색 03 개정 검토 · 2026-12-22

당직 검색 운영자가 오류율 패널의 식을 바꿀지 정한다. 빠른 요청이 같은 사건을 세는가? 서버 시계가 어긋난 행은 어느 구간에 들어가는가? 추출 실패가 늘었는데 p95가 낮아지면 개선인가? 검색 02는 매핑과 필터를 대조했다. 03은 시각과 유효 표본이 맞을 때만 비용을 대조하고 고정한 구간, ID, 전체와 유효 행을 남긴다. 다음 04의 한국어 분석, 실제 요청 실패율, 배포 용량은 범위 밖이다. 최근 15분의 시작·종료에 걸친 합성 반례로 시간 조건을 대조한다.

### 검색 12 개정 검토 · 2026-12-23

06의 검색 순위를 비교하는 담당자는 평점이 없는 문서를 분모에 넣었는가? 점수가 오르면 순위를 바꿔야 하는가? 같은 순위와 평점을 고정하고 채점 설정만 바꾼다. 미평가 ID와 비교에 사용한 분모를 남긴다. 07의 실제 모델 입력과 10의 답변은 별도로 본다. [근거](../reviews/evidence-103/batch-metric-review.md)

### 6-2 개정 검토 · 2026-12-23

[요청 단위 제외](../reviews/evidence-103/batch-pairing-review.md). 검색 01에서 조회 방식을 고른 개발자가 시도가 여러 개인 요청을 거른다. 한 시도라도 503이면 어떻게 제외할까? 시도나 상태가 없으면 어떻게 분류할까? 6-2의 기존 포함 목록에 제외·미확인 ID를 더한다. 쿼리 비용 판단은 운영 06에 남긴다.

- [x] 같은 bool 안에서 filter 추가 전후의 최소 일치 수, 노드와 샤드 캐시의 차이, gte와 lt의 포함 범위, nested 바깥 부정과 누락 조건을 대조했다.
- [ ] 확인 필요. 실험 D의 개별 ID와 캐시된 절, 성능 역전 규모는 기존 미결이다. 누락된 업무 결과는 검색 결과만으로 복원할 수 없다.

### 6-5 재검토 · 2026-12-23

04에서 토큰을 확인한 상품 검색 담당자가 05에서 배포 여부를 결정한다. 공통 단어만 맞아도 통과할까? 규칙을 지운 뒤에도 같은 상품이 남을까? [기본 검색과 AND](../../labs/editorial-103/tier-and-synonym/)에서 필수 ID와 제외 ID를 기록한다. 영문 대조와 Nori 검증을 분리하고 운영 사전 변경 전후의 품질은 확인 필요로 둔다. 06의 검색 계층 선택은 별도 판단이다. [사실 목록 재심](../reviews/evidence-103/batch-restore-review.md)

### 6-3 개정 검토 · 2026-12-23

02에서 고른 필수 조건을 여러 인덱스에 쓸 때, 검색 담당자는 같은 ID가 같은 문서인지, 메시지 조건을 서비스명으로 바꿔도 되는지 묻는다. [03](../reviews/evidence-103/batch-search-review.md)에서 기본 라우팅과 고정 시점에 인덱스·ID별 누락과 추가를 남긴다. 대상이 같아야 다음 비용 비교가 의미 있다. ECH 실험 H의 계산 열이 0건인 원인은 확인 필요다.

## 2026-12-23 개정 · [원고 05 검토](../reviews/evidence-103/batch-syn05-review.md)

검색 운영자는 토큰을 확인한 뒤 직전판을 복구할지 새 규칙을 배포할지 정한다. 두 시점의 기대 문서 ID와 규칙 본문을 따로 기록한다. 후보 조합 평가는 다음 글에서 다룬다.

### 2026-12-24 개정 범위

03에서 필터 교체 전후에 같은 로그가 남는지 대조한다. 12는 최종 순위가 같을 때도 모델에 전달한 절이 달라질 수 있어 요청별 입력을 확인한다. [대조 근거](../reviews/evidence-103/batch64-review.md)

### 2026-12-24 개정 범위

01·04의 결과 ID와 색인, 06의 단계별 절 순위, 10의 문항별 오판, 11의 대화 차례별 오류를 구분한다. 06과 11의 목차 문답을 함께 고쳤다. [대조 근거](../reviews/evidence-103/batch65-review.md)

### 2026-12-24 별도 대조 실험

06에서 결합 뒤 15위였던 절이 평가 대상에 들어가는지와 최종 10개에 남는지를 따로 기록한다. 07로 넘길 문맥은 실제로 반환된 절에서 고른다. [실험과 한계](../reviews/evidence-103/batch66-review.md)

### 2026-12-24 적용 조건과 판단 기록

06에서 찾은 후보 중 기본 기한과 예외가 같은 시점에 유효한지 07에서 확인한다. 요청별 검색 결과와 최종 입력의 문장 범위를 기록해 12의 필수 사실 평가, 10의 답변 평가에 사용한다. [검토](../reviews/evidence-103/batch67-review.md)

### 2026-12-24 후속 점검

07에서 원문을 찾았어도 절 인용이 틀린 경우를 따로 둔다. 최종 입력이 없는 요청은 원인 미정으로 남기고 12에서 필수 사실을, 10에서 답과 인용을 각각 대조한다. [근거와 반례](../reviews/evidence-103/batch68-review.md)

### 2026-12-24 후속 점검

04에서 분해 모드와 구문 결과(G), 접두사와 사전 규칙, 사전 갱신 전후(D)를 확인한다. 03의 질의 비교에서 출발해 구문별 기대 ID와 실제 별칭 대상 목록을 남기고 05에서 동의어를 다룬다. 확인 필요 · 네 상품 예시의 과거 반환 ID와 점수, 운영 사전의 적합성, 실제 Hosted 배포 조건. [근거와 반례](../reviews/evidence-103/batch72-review.md)

### 2026-12-24 후속 점검

08에서 06의 정답 절과 07에 넘기는 순위를 질문별로 대조한다. float 입력 길이, cosine 정규화와 9.6.0 기본 매핑의 차원 경계, semantic_text의 기존 벡터 재사용 조건을 확인했다. 확인 필요 · ECH 반복 편차, 실제 비용과 모델별 제공 단계, 동시 변경 중 가용성과 복귀 후 순위. [근거와 반례](../reviews/evidence-103/batch73-review.md)

### 2026-12-24 후속 점검

6-1은 결제 오류를 필터링한 뒤 02에서 조건과 가점을, 03에서 집계 전 입력을 확인한다. 기본 라우팅에서 두 인덱스의 ID 재사용, ES|QL METADATA와 STATS, 사용자 지정 라우팅 예외, SQL API와 드라이버 구독 차이를 확인했다. 확인 필요 · 과거 9.5.7 응답 전체와 부분 결과 여부, 기능별 화면·런타임 권한과 커넥터 구독 전수, 실제 중복 조치와 처리 비용. [근거와 반례](../reviews/evidence-103/batch74-review.md)

### 2026-12-24 후속 점검

6-10에서 07·12의 근거와 채점 시점의 원문이 같은지 대조하고 11에서 실행 내역을 확인한다. 36문항 중 q17과 u02의 판정, 재조회된 절의 보관 범위, 구성별 최신 점수, Workflows와 EIS 조건을 대조했다. 확인 필요 · 과거 답 전문과 채점 사유, 실제 커넥터와 청구액, 일일 예약과 수신, 미사용 문항에서의 변동과 오탐률. [근거와 반례](../reviews/evidence-103/batch75-review.md)

### 2026-12-24 후속 점검

6-06은 05의 필수 절을 07로 넘기기 전 후보 목록과 결합 순위를 보존한다. RRF 공식 문서 간 차이, size 2의 9.6.0 동작, 9.5.5의 요청 크기, Hit@3과 모든 절 포함 여부, RRF·EIS 구독표를 확인했다. 확인 필요 · 생략 시 정확한 상한, 과거 질의별 지연·순위, EIS 30/10 비교와 실제 비용, 장문·신규 질의의 품질. [근거와 반례](../reviews/evidence-103/batch76-review.md)

### 2026-12-24 후속 점검

6-09에서 07의 검색 권한과 08의 모델 선택을 전제로 운영자가 재실행할 회차를 정한다. 실행 주체와 스페이스, 시작·종료 필터, Workflows 구독표, 같은 이름·예정 시각에 독립된 두 보고서의 합계와 내역을 확인했다. 확인 필요 · 각 배포의 실제 권한, 과거 회차별 수신 내역, 대체 경로에서의 중복 제거. 답 품질과 호출 추적은 10·11에서 다룬다. [근거와 반례](../reviews/evidence-103/batch77-review.md)

### 2026-12-24 후속 점검

6-11에서 10의 답변 평가 뒤 요청별 누락을 살피고 12의 문맥 평가 전에 호출과 기록을 대조한다. 추적 기본값, Agent Builder 구독, 공식 예제와 임계값·합산 순서가 다른 등록 규칙, 실패 위치와 대시보드 분모를 확인했다. 확인 필요 · 원래 호출별 토큰 필드, 같은 시간대의 trace와 로그 전수 일치, 실제 청구액과 외부 통지. 도구 오류 2건은 공식 5건 초과 조건에 미달한다. [근거와 반례](../reviews/evidence-103/batch78-review.md)

### 2026-12-24 후속 점검

6-7 · 검색 담당자가 06에서 얻은 절을 모델에 넘길 때, 첫 페이지에 예외가 없으면 문서에도 없는가? 절 ID가 남으면 조건도 전달됐는가? [기본 검색 크기](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results)와 자체 구축 9.6.0의 반환 절, 별도 문자열 절단 결과를 대조했다. 요청별 판본과 권한, 반환 절과 최종 입력의 필수 문장 대조표를 남긴다. 12의 순위 평가는 이 표를 대신할 수 없다. 확인 필요 · Hosted 9.5.5 당시 전체 입력과 답, 실제 권한 변경과 생성 오류의 관계, 환경별 토큰 비용과 반복 변동. [근거와 반례](../reviews/evidence-103/batch79-review.md)

### 2026-12-24 후속 점검

검색 06 · 05에서 동의어로 후보를 늘린 검색 담당자가 07의 문맥 조립 전에 필요한 절의 순위를 확인한다. 어느 단계에서 필터가 적용됐는가? 결합 창을 바꾸면 어느 질의가 손해를 보는가? [필터 적용 예외](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-reference)와 RRF 창, Nori 가중치 실험의 개별 순위를 대조했다. 확인 필요 · 과거 EIS 질의별 전 순위와 소요 시간, 재정렬 전후 각 단계의 기여, 모델별 최신 처리 지역·요율·보관 조건과 계약, 모든 모델의 단계 표시 차이. 앞선 날짜의 모델 수치·처리 지역은 당시 기록으로만 본다. [근거와 반례](../reviews/evidence-103/batch80-review.md)

### 검색 01의 교체 조건 · 2026-12-24

검색 담당자가 Discover 조건을 서비스로 옮길 때 같은 ID가 다른 날짜의 문서를 가리키는가? 쿼리 실행과 자동화에 같은 구독을 쓸 수 있는가? 원본과 각 결과에서 문서 식별자와 조치 횟수를 먼저 대조하고, 실행 기능을 [구독표](https://www.elastic.co/subscriptions)에서 별도로 확인한다. 02의 필수 조건과 가점, 03의 처리 순서는 [여기서 확인한 문서 일치와 구독 범위](../reviews/evidence-103/batch81-review.md)만으로 결정할 수 없다.

### 검색 07 개정 · 2026-12-24

06에서 후보를 찾은 검색 담당자가 답변 누락을 조사한다. 절 ID가 있으면 예외 문장도 전달됐는가? 기본 시간 안내가 필요하다는 조건을 빼도 오답인가? 12의 순위 평가와 10의 답변 평가에 넘길 기록은 같은 요청의 허용 판본, 실제 전달한 문장과 요구한 사실이다. 02 접근 통제의 권한 설계를 여기서 반복하지 않는다.

[자체 관리형](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 DLS와 검색·추론 등급을 나눠 확인한다. [Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/monitor-usage)와 [Cloud Connect](https://www.elastic.co/docs/explore-analyze/elastic-inference/connect-self-managed-cluster-to-eis)도 따로 대조한다. [실험과 판단](../reviews/evidence-103/batch82-review.md)에서 기존 Hosted 결과와 새 로컬 실험의 경계를 확인한다.

### 검색 12 · 2026-12-24 개정 기록

11에서 요청을 찾은 운영자가 재정렬을 바꾸기 전에 어느 단계부터 조사할지 정한다. 문서 1위가 필요한 절의 전달까지 보장하는가? 절 ID만 있으면 당시 입력을 복원할 수 있는가? 07의 입력 구성과 10의 답 채점을 연결해 후보, 순위, 실제 입력과 인용 근거를 요청별로 남긴다. [기존 순위의 재계산](../reviews/evidence-103/batch84-review.md)으로 당시 생성 원인은 확정할 수 없다.

### 2026-12-25 · 04의 필수 구문

질의 목적을 정하고 동의어를 적용하기 전에 구문 사이에 다른 단어가 들어가도 허용할지 정한다. [위치만 달라지는 비교](../reviews/evidence-103/batch91-review.md)와 배포별 사전 제약을 확인하고 기대 ID를 전환 조건에 넣는다.

### 2026-12-25 · 02 필수 조건

01에서 쿼리 언어를 정한 다음 반드시 남겨야 할 ID와 제외할 ID를 기록한다. [같은 점검 항목을 두 절이나 세 절로 묶는 비교](../reviews/evidence-103/batch92-review.md)에서 후보를 먼저 확인한다. 순위를 바꾸기 전에 문서가 후보에서 빠졌는지 구분한다.

### 2026-12-25 · 검색 05

04에서 단어 분리를 확인한 검색 담당자는 [단방향 동의어 비교](../reviews/evidence-103/batch93-review.md)에서 원래 표현과 확장한 표현의 필수·제외 문서를 각각 남긴다. 직전 버전을 복구할 때와 새 버전을 배포할 때의 기대값을 나누고 기존 검색이 깨지면 배포를 멈춘다. 06에서 후보 검색 방식을 검토한다.

### 검색 05 · 2026-12-25 개정

04에서 분석한 토큰이 같으면 규칙을 양방향으로 바꿔도 될까? 복구 직후 빠져도 되는 표현은 어느 쪽인가? 상품 검색 운영자가 질의별 필수·제외 ID를 기록한다. 한쪽 결과만 보면 역방향 확장을 놓친다. [대조와 원복](../reviews/evidence-103/batch94-review.md)을 확인하고 06에서 후보 조합을 검토한다.

### 검색 01 · 2026-12-25 개정

문서 수와 ID가 같으면 검색 언어를 바꿔도 될까? 종료한 것만 빼면 상태가 없는 티켓은 남을까? 검색 담당자가 먼저 원본 조사 대상과 횟수를 적고 [누락 사례](../reviews/evidence-103/batch95-review.md)를 대조한다. 02에서 필수 조건과 가점을 구분한다.

### 2026-12-25 · 07 근거 조립 개정

검색 담당자는 예외 절 ID를 찾으면 생성 지시부터 고쳐도 되는가? 반환 필드에서 본문이 빠지면 어디에서 복구하는가? 앞에서 정한 검색 순서는 유지하고 응답 필드만 바꿨다. 검색 결과와 전달문에서 두 문장을 나란히 기록한다. 누락 지점을 고쳐 같은 요청을 확인한 뒤 생성과 인용을 검토한다. 운영 권한과 모델 교체는 09에서 다룬다. [근거](../reviews/evidence-103/batch97-review.md)

### 2026-12-25 · 08 모델 전환을 보류할 때

검색 운영자는 차원이 같으면 질의 모델만 교체해도 되는가? 두 버전이 동시에 검색되면 필수 절은 여전히 보이는가? 구 모델을 계속 호출할 수 있는가? 06의 정답 절을 고정하고 07의 입력 조립 전에 질문별 허용 순위와 실제 절 ID, 복귀 뒤 재조회 결과를 남긴다. 09의 연결 LLM 교체와 구분한다. [대조와 반례](../reviews/evidence-103/batch98-review.md)

### 2026-12-25 · 09 재시도할 회차

07의 검색 권한과 08의 모델 가용성을 확인한 당직자가 예약 회차별로 실행 계정·이력·수신 버전을 기록한다. ID 충돌만으로 끝내지 않고 필요한 버전이 도착했는지 대조한다. 다음에는 도착한 답변 자체의 품질을 10에서 평가한다. [근거](../reviews/evidence-103/batch99-review.md)

### 2026-12-25 · 검색 01의 교체 조건

검색 담당자가 화면 조건을 API로 옮기기 전에 원본에서 조사 단위와 횟수를 정한다. 한 인덱스에서도 사용자 지정 라우팅으로 문서 ID가 겹칠 수 있다. 원본 이벤트 키로 대조한 목록을 02의 Query DSL과 03의 ES|QL 검증에 쓴다. [근거](../reviews/evidence-103/batch100-review.md)
