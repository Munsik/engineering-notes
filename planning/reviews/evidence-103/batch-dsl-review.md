# 검색 02 Query DSL 한영 원고 검토

2026-12-21 12:35:07 UTC 착수. 기준 리비전 2b1d15363dc9d2e29d4c1ca8588f4e57b2f5c27d. 원고 수정 전 계획.

결제 로그 검색을 바꾸는 개발자가 검색 01에서 Query DSL을 선택한 뒤 확인할 질문이다.

1. 서비스 필터를 추가했는데 ERROR도 503도 아닌 로그가 왜 보이나요?
2. 결과에 남을 조건과 순위만 바꿀 조건을 어떻게 구분하나요?
3. 캐시 적중 84회는 요청 40회 중 몇 건이 빨라졌다는 뜻인가요?
4. 숫자로 된 주문 번호도 검색 방식에 따라 매핑을 달리해야 하나요?

두 언어의 도입과 예외를 따로 읽고 공식 문서의 기본값, 구독, 캐시 단위와 기존 합성 실험 원본을 대조한다. 같은 건수라도 문서가 달라질 가능성, 순위가 업무 요건인 경우와 단일 노드 시간을 일반화할 위험을 먼저 검토한다. 요청과 예상 문서, 실제 일치 여부를 대조한 뒤 비용 보호는 운영 06, 한국어 분석은 검색 04로 넘긴다. 새 성능 평가, 운영 용량 산정, 보안 정책 검증은 범위 밖이다.

## 원고 수정 후 대조

- V02 search/02-query-dsl.md 검색 01은 언어를 고른다. 이 글은 같은 DSL에서 어떤 문서가 남아야 하는지 고른다. 양쪽 색인과 Console 첫 요청을 확인했다. Console에는 시간 필터가 추가되므로 실험 D의 전체 기간 건수를 그대로 기대하지 않는다. 운영 06의 보호 설정은 여기서 재설계하지 않는다.
- V04 search/02-query-dsl.md 2026-12-21 Elastic [Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query)의 minimum_should_match와 [Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)의 대상·세그먼트 기준, [Shard request cache](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache)의 무효화와 now 예외를 대조했다. [구독표](https://www.elastic.co/subscriptions)의 Query DSL과 실험 README의 로컬 Basic을 구분했다. [릴리스 기록](https://www.elastic.co/docs/release-notes/elasticsearch) 조회본에 9.5.8이 표시됐다. 9.6.0은 기존 로컬 기록 범위다. 공식 단계 근거가 불분명한 KQL 출시 시점과 다른 언어의 최적화 단정을 뺐다.
- V05 search/02-query-dsl.md labs/search/common.py의 timed_search와 query-dsl/run.py, results의 A~G, I, J를 대조했다. 새 실행이 아니다. A는 준비 3회 포함 43회에서 적중 84, 미적중 48로 조회 단위 63.6%다. 시간만 40회 기준이다. B는 분 단위 적중 34·38회, G는 전체 구간에서 상대·절대 모두 19회다. F의 건수 조회는 캐시 효과를 배제하지 못하며 field caps에는 세 곳 모두 text가 남았다.
- V08 search/02-query-dsl.md 두 도입에서 결제 장애만 보는 화면과 장애를 먼저 보는 화면을 구분했다. 영어판에서도 INFO 200 제외 여부와 같은 bool의 기본값, 시간 경계가 달라질 때의 예외를 재독했다. 한영 외부 URL 집합이 일치했다.
- V10 search/02-query-dsl.md 운영 책임자가 정상 결제까지 보고 싶다면 필수 OR을 철회한다. 실무자가 두 결과 모두 8,652건이라 같다고 주장해도 D에 ID가 없어 예시 문서의 포함과 제외를 따로 확인해야 한다. J의 계정 100개는 99,457건에 일치해 고유 ID와 순서가 뒤집혔다. 일률적인 속도 권고를 뺐다.

신규 실험, 최종 핵심 판단, 검색 색인의 캐시 보장 표현, 전체 링크·화면·권리와 발행 검사는 별도 확인이 필요하다. 보안 전용 기준은 검색 구문과 성능 해석을 다루는 이 글에는 해당하지 않는다.
2026-12-21 12:38:53 UTC 원고 검토 종료.

## 합본 재심

- V01 search/02-query-dsl.md 2026-12-21 main 8261b4a와 Draft 2b1d153의 49개·54개 기준 및 권리 고지 차이는 [대조 기록](project-v1.md)을 따른다. 출처 규칙, 한영 문체와 용어, 두 언어의 색인과 본문, 실험과 열린 #101·#102의 변경 범위를 확인했다. 이 비교는 보안 통제 실습을 다루지 않는다. 공개 시점의 고지는 다시 확인한다.
- V06 search/02-query-dsl.md A팀 운영 문서만 남겨야 한다. 요청 5개에서 a,b → a,c → a → a → a,c가 두 회차 모두 재현됐다. 변경 전후 두 건은 각각 환경이 다른 b, 팀이 다른 c를 포함한다. 최소 일치 수 1 또는 별도 내부 bool에서는 오포함 0, 누락 0이다. 기존 실험 D의 두 8,652건은 ID 목록이 없어 같은 결과 집합인지 미확인이다.
- V10 search/02-query-dsl.md 책임자가 모든 팀의 로그를 보려면 A팀을 필수로 만들 경우 c가 잘못 빠진다. 시니어 실무자의 캐시 영향 반론에는 같은 세 문서와 요청 캐시 해제, 시간 초과와 샤드 실패 없음, 최소 일치 수를 제거한 원래 요청에서 c가 다시 들어온 사실을 대조했다. 지연 단축이나 순위 개선은 별도 실험이 필요하다.

6-2의 공식 문서에서 같은 bool의 최소 일치 수, 쿼리 캐시의 사용 이력과 세그먼트 조건, 문서 변경을 반영한 refresh와 요청 캐시 무효화, gte와 lte의 날짜 반올림을 확인했다. 자체 관리형 Query DSL은 Basic 열에도 표시된다. ECH 실험 J의 계약 조건이나 Serverless 동작으로 확대하지 않았다. 조건표에는 필터 안쪽 bool 대안을 유지했고 요점에는 우선 같은 bool의 최소 일치 수와 문서 ID를 대조하도록 썼다.

기존 실험 A의 84 / (84 + 48)은 63.6%다. 40회 시간 측정과 캐시 조회 분모를 분리했다. F와 J의 원본과 프로파일링 조건, 캐시 내부 절과 매핑별 성능의 다른 부하에 대한 적용 한계는 계속 검토한다.

[원전과 객체 목록](batch-dsl-sources.tsv) · [입력과 원본](../../../labs/editorial-103/series-and-filters/) · [첫 응답](batch-dsl-first.jsonl) · [절별 응답](batch-dsl-reader.jsonl)

ae5c05a 이후 필터 추가로 기본값이 1에서 0으로 바뀌는 원인을 한영 요점에 보완했다. 한국어 c25ffb4 기준으로 번역했다. 모델 대리 시험은 새 절의 한영 6문항이 모두 일치했다. 발췌문 해시가 같아 요점 수정 후 해당 절의 응답은 재사용했다. 요점은 별도로 [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl)과 [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 다시 받았다. 설명형은 양쪽 모두 Y, 단답은 수정 전후 모두 한국어 Y와 영어 N이다. 수정 후 한국어 자유 응답은 기본값 변화를 설명하고도 답이 빠졌다고 했다. 실제 독자는 시험하지 않았다. C26 재개. 이 두 원고의 새 비교는 정적 결과와 재현 코드이며 예측·초기화가 있는 대화형 화면은 없다. 나머지 [미결](matrix.tsv)과 V03·04·05·07·08·09·11은 보류한다. 분야별 최근 연구와 반론 조사, 과거 원본의 반복 조건, 전체 문장의 적용 범위, 권리·문체와 최종 독해를 이번의 국소 검증으로 대체하지 않는다.

2026-12-21 21:49:37 KST. 최종 한영 본문을 로컬 Chrome 320px와 1280px에서 열어 표, 요점으로 가는 두 링크와 언어 전환을 확인했다. 빌드, 링크, SEO, 번역, 재생 및 대조 검사를 마쳤다. [과거 수치 검산](../../../labs/editorial-103/series-and-filters/historical.py)은 저장된 응답만 읽는다. 2024~2026년 공개 검색에서 같은 조건의 동료 심사 연구는 이번에 확보하지 못했다. 제품사 성능 자료를 독립 연구로 세지 않았다. 발행 보류.
