# 6. 원하는 데이터를 빠르고 정확하게 찾기

Observability, Security 중심 독자와 관심사가 달라서 별도 축으로 둡니다.
한국어 검색을 기본 시나리오로 씁니다.

- 폴더: `src/content/docs/search/`
- labs: `labs/search/`
- 배포 형태: self-managed와 ECH만 다룹니다. Serverless는 국내에서 제공되지 않아 범위에서 뺐습니다(2026-11-29).
- 순서: 검색 효율화(6-1에서 6-5)를 먼저, 검색 품질(6-6, 6-7)을 이어서. 6-1, 6-2였던 품질 글은 6-6, 6-7로 번호만 옮겼습니다(발행 전이라 URL 영향 없음, 2026-11-29).

---

## 6-1에서 6-5. 검색 효율화 (발행)

| 번호 | 파일 | labs | 요지 |
| --- | --- | --- | --- |
| 6-1 | `search/01-query-languages.md` | `labs/search/query-languages/` | 언어 일곱 가지, 고르는 순서, 기능별 언어, 옮길 때 차이 |
| 6-2 | `search/02-query-dsl.md` | `labs/search/query-dsl/` | filter context와 cache, `minimum_should_match` 함정, 매핑 세 가지 비교, 요청 시점 최적화 |
| 6-3 | `search/03-esql.md` | `labs/search/esql/` | command와 GA, 검색 함수와 점수, pushdown, text 필드 차이, anti-pattern 실측 |
| 6-4 | `search/04-korean-analysis.md` | `labs/search/korean-analysis/` | `decompound_mode`, 품사 필터와 stoptags 함정, 사용자 사전 변경과 재색인 |
| 6-5 | `search/05-synonyms.md` | `labs/search/synonyms/` | 사전과 synonym 역할, Nori와 조합 함정, lenient 시한폭탄, 검증 절차, request cache |

남은 일
- [x] 화면 캡처 13장(2026-11-29, ECH 9.5.5): `planning/captures/search-captures.md`
- [ ] 확인 필요로 남긴 것: synonym reload 뒤 request cache가 남는 이유(소스), 숫자 ID `keyword` 권장의 효과가 드러나는 규모, `must`에서 query cache에 들어간 절, 9.5 runtime search(preview)에서 계산한 열의 `MATCH`가 0건인 이유
- [x] 영문판 번역 때 `en/elastic/index.md`도 같이 갱신
- [x] 영문판

---

## 6-6. semantic search를 도입하기 전에 무엇을 측정해야 하는가

상태: `미착수`
예정 파일: `search/06-measure-before-semantic.md`, `labs/search/measure-before-semantic/`

### 이 글이 답하는 질문

- semantic search로 바꾸면 검색이 정말 좋아지나. 어떻게 확인하나
- 평가용 질의와 정답(judgment list)은 어떻게 만드나
- 한국어에서 Nori 기반 lexical, semantic, hybrid는 각각 어떤 질의에 강하고 약한가
- 오프라인 평가 이후 실제 사용자 반응은 어떻게 측정하나

### 독자와 전제

- 검색 서비스를 운영하거나 개선을 검토하는 개발자와 기획자
- 기준: Elasticsearch 9.x, Nori 플러그인, semantic_text

### 범위

다룸:

- judgment list 만들기와 ranking evaluation API로 지표 계산
- 같은 질의 세트로 lexical, semantic, hybrid(RRF 등) 비교
- semantic이 불리한 질의 유형: 짧은 질의, 코드나 모델명, 고유명사 (실측으로 확인한 범위만)
- 온라인 지표: click, conversion 측정 방법 (공개 Labs 시리즈 기준)

다루지 않음:

- 모델 학습이나 fine-tuning
- 비용 비교

### 목차 초안

1. 업무 문제: "semantic으로 바꾸자는데 근거가 없다"
2. 측정 없이 바꾸면 생기는 일
3. 설계 결정: 질의 세트 구성, 지표 선택(precision, recall, NDCG 등)
4. 구현: judgment list 형식, rank_eval 요청 예시
5. 검증: 한국어 데이터셋으로 세 방식 비교 실측
6. 운영: 온라인 지표 수집, 변경 전후 비교 절차
7. 판단 기준 요약

### 데이터와 모델 결정 (2026-11-30)

- synthetic 카탈로그만 쓰면 생성 규칙이 lexical 매칭에 유리하게 치우칩니다. 그래서 두 가지를 같이 씁니다.
  - MIRACL ko(Hugging Face `miracl/miracl`, `miracl/miracl-corpus`): 전문가가 판정한 질의와 qrels, Apache-2.0. corpus는 Wikipedia 기반이라 출처 표기를 같이 씁니다. 전체 corpus는 lab에 크므로 판정된 문서와 무작위 방해 문서로 부분집합을 만들고, 크기를 README에 적습니다.
  - 기존 `labs/search/catalog.py` 상품 카탈로그: 짧은 키워드, 모델명과 코드, 오타 질의처럼 MIRACL에 없는 유형만 맡습니다. 판정은 직접 만들고 기준을 README에 적습니다.
- 임베딩 모델: 한국 고객은 폐쇄망이거나 데이터 반출 심의가 있는 경우가 많아 EIS를 기본으로 두지 않습니다. 기본은 ML node에 배포한 `.multilingual-e5-small`이고, lab에서 쓸 수 있으면 EIS(Jina v5)를 비교용으로 둡니다.

### labs 실험 설계

- 질의 세트: MIRACL ko dev 질의 전체 또는 부분, 카탈로그 질의 유형별(짧은 키워드, 모델명과 코드, 오타 포함) 각 20에서 50개
- 비교: Nori 분석기 lexical / semantic_text / hybrid
- 지표: rank_eval의 precision@k, recall@k, NDCG 등, 질의 유형별로 분리
- 산출물: 데이터 생성 또는 출처, judgment list, 평가 스크립트, 결과

### 공식 출처

- [Ranking evaluation](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-rank-eval)
- [Korean (nori) analysis plugin](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori)
- [Semantic search with the inference API](https://www.elastic.co/docs/solutions/search/semantic-search/semantic-search-inference)
- Search Labs: [When hybrid search truly shines](https://www.elastic.co/search-labs/blog/elasticsearch-hybrid-search)
- Search Labs: [Search relevance tuning](https://www.elastic.co/search-labs/blog/search-relevance-tuning-in-semantic-search)
- Search Labs: [Search analytics with OpenTelemetry](https://www.elastic.co/search-labs/blog/series/search-analytics-opentelemetry)

### 확인할 사실

- [x] rank_eval 지표: precision@k, recall@k, MRR, DCG(정규화 옵션), ERR (2026-11-30, 공식 문서)
- [ ] rank_eval 요청에서 retriever(RRF, linear)를 쓸 수 있는지. 문서에 언급이 없으므로 lab에서 확인하고, 안 되면 평가 스크립트에서 지표를 직접 계산
- [x] semantic_text 기본 inference endpoint: ECH 9.0-9.2 `.elser-2-elasticsearch`, 9.3 `.elser-2-elastic`(EIS), 9.4+ `.jina-embeddings-v5-text-small`(EIS) (2026-11-30). self-managed 기본값은 확인 필요
- [ ] MIRACL corpus의 Wikipedia 라이선스 표기 방법
- [ ] hybrid 결합 방식(RRF, linear 등)의 버전별 상태
- [ ] Nori 사용자 사전 관련 제약
- [ ] 사용할 데이터셋의 라이선스

### 작업 항목

- [ ] 데이터셋 선정과 라이선스 확인
- [ ] 질의 세트와 judgment list 작성
- [ ] 평가 스크립트 작성과 실행
- [ ] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)

---

## 6-7. 외부 embedding, LLM 제공자가 바뀌어도 버티는 설계

상태: `미착수`
예정 파일: `search/07-model-dependency.md`, `labs/search/model-dependency/`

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
- [ ] inference endpoint의 재시도, timeout 관련 설정 공개 범위
- [ ] semantic_text에서 inference endpoint를 바꿀 때의 제약

### 작업 항목

- [ ] 재현 스크립트 작성과 실행
- [ ] 교체 절차 체크리스트 작성
- [ ] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)

---

## 6-8. Agent Builder, Workflows를 프로덕션에 올릴 때

상태: `미착수` (2026-11-30 보류 해제)
예정 파일: `search/08-agents-in-production.md`. 검색 컬렉션에 둘지, 탐지와 알림 쪽에 둘지는 기획할 때 다시 정합니다.

### 착수 조건 확인 (2026-11-30)

- [x] GA 상태: Agent Builder는 Stack preview 9.2, GA 9.3+. Workflows는 Stack preview 9.3, GA 9.4+. 둘 다 Serverless GA
- [x] 권한: Agent Builder `permissions.md`, Workflows `authorization.md` 공식 문서 있음
- [x] 확장과 실행: Workflows `settings`의 timeout, concurrency, max-step-size. 실행 기록을 보는 Elastic Workflows integration
- [ ] 정의 백업과 복구: 공식 문서에서 찾지 못함. Kibana API로 정의를 내보내고 넣는 방법을 제 방법으로 쓰고, 그 사실을 밝힘
- [ ] 스케줄 실행 누락: 놓친 실행을 다시 돌리는지 문서에 없음. 실행 기록으로 누락을 감지하는 방법으로 씀

### 답할 질문

- 어떤 권한 모델로 사용자와 agent의 접근을 제한하나
- 사용자와 실행 수가 늘 때 무엇이 병목이 되나 (concurrency, LLM connector 한도)
- agent, tool, workflow 정의를 어떻게 버전 관리하고 백업하나 (4-5, 4-6과 연결)
- 스케줄 실행이 누락되면 어떻게 알아채나
- 외부 LLM 연결을 바꿀 때 영향은 무엇인가 (6-7과 연결)
- 폐쇄망에서 쓸 LLM connector를 어떻게 구성하나

### 공식 출처

- [Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/elastic-agent-builder)
- [Workflows](https://www.elastic.co/docs/explore-analyze/workflows)
- [Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)
- [Elastic Workflows integration](https://www.elastic.co/docs/reference/integrations/elastic_workflows)

### 작업 항목

- [ ] 기획안 작성과 확인
- [ ] lab 실험(권한, concurrency, 정의 내보내기와 넣기, 실행 기록 감시)
- [ ] 초안 작성 → [공통 체크리스트](../ARTICLE-CHECKLIST.md)
- [ ] 영어판
