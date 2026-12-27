# 검색 03 · 서비스 필터를 먼저 적용해도 되는 조건

2026-12-21 KST 09:59:32 착수, 10:10:37 검토 기록 저장. PR 100의 7e5f1635499ebe14d3c241d40497e5e8c2a252d2에서 기존 두 원고를 개정했다. 행 번호는 한국어/영어 순이며 최종 번역 커밋 이동 전 기준이다. 실험과 원고가 이미 있는 상태에서 설계와 결과를 역추적한 사후 검토다. 결과를 보기 전에 평가안을 등록한 실험이 아니다.

## 독자와 한 가지 선택

서비스별 오류 검색을 담당하는 운영자와 검색 개발자가 계산 열의 MATCH 앞에 서비스 필터를 추가할지 결정한다. 검색 01은 화면에 맞는 언어와 번역 시 문서 ID, 가장 가까운 검색 02는 bool의 필수 조건과 점수, 운영 06은 무거운 요청의 제한을 다룬다. 이 글은 ES|QL 안에서 조건 위치가 바뀌어도 같은 사건을 세는지 다룬다. 6-3은 별도의 공식 출처 목록 없이 범위를 표로 지정했다. 뒤의 6-6 이후 RAG 설계와 Serverless는 제외했다.

- payment가 메시지에만 있는 다른 서비스도 포함하는가?
- 두 집계 모두 한 행이면 대상 문서도 같은가?
- 처리 문서 수가 1인데 25,000건을 셀 수 있는가?
- 원래 query를 교체하려면 무슨 기록을 남겨야 하는가?

기대는 입력 생성 규칙에서 따로 계산했다. payment가 서비스명에만 있으면 두 식이 25,000건을 세야 한다. 실제 시스템 출력은 두 조건 모두 한 행, 집계값 25,000이다. 운영 문서의 일치와 배포 효과는 미확인이다. 서비스명만 찾으면 직접 비교한다. cart의 payment failed까지 찾아야 하면 사전 필터를 거절한다. 이는 새로 구성한 반례이며 실측에 포함하지 않았다. 산출물은 고정한 시간 범위, 두 query와 ID·중복·누락 차이, 집계값과 회차별 시간, 변경 또는 보류 근거다. 부분 응답·상한·집계 불일치 시 비교를 멈춘다. 모두 맞는데 지연이 남으면 운영 05에서 노드 부하를 확인한다.

## 문서와 적용 범위

공식 문서는 2026-12-21에 본문과 Stack 적용 배지를 대조했다. 출시 표와 첫 지원 버전을 구별했다. 자체 운영·ECH의 9.5.x와 표시한 9.6.0 관측만 다룬다.

- 19–72/16–69. [명령 목록](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands)과 [검색 기능표](https://www.elastic.co/docs/solutions/search/esql-for-search) 및 원고 38–53/35–50 각 링크의 Stack 배지. LOOKUP JOIN 9.1, CHANGE_POINT 9.2, INLINE STATS·COMPLETION 9.3, TS·FORK·RERANK 9.4, PROMQL·FUSE·SAMPLE 9.5 GA다. [자체 운영](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud) ES|QL 행은 각각 Basic·Standard를 포함한다. [CHANGE_POINT](https://www.elastic.co/docs/reference/query-languages/esql/commands/change-point)와 [CATEGORIZE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/grouping-functions/categorize)의 Note는 Platinum을 요구한다. Elastic Inference Service와 RRF 구독표 행은 Enterprise에 체크되며 개별 ES|QL 명령 전체에 이 등급을 전용하지 않았다. 외부 추론 호출·비용은 범위 밖이다.
- 74–152/71–149. [위치](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-position), [Runtime search](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search)의 When a search runs, Where, Supported types, Analyzers, Scoring 절. 9.5 preview의 제약과 9.6 GA의 FUSE 예외, 그룹 키와 실제 계산 열, MATCH의 반복 단어와 구 검색의 행별 점수, FORK 이후 점수 예외를 나눴다. [REST](https://www.elastic.co/docs/reference/query-languages/esql/esql-rest)의 documents_found와 [응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query)의 is_partial 및 profile 불안정성을 확인했다.
- 154–223/151–220. [성능 가이드](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance)의 Check your version, Filter early, Prefer fields backed by doc values, Profile API responses 및 [keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)의 ignore_above 표를 대조했다. 256자를 넘으면 직접 하위 필드 검색이 달라진다. [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text) 위치 정보와 구 확인을 설명하되 두 index의 크기도 달라 비율을 일반화하지 않았다.
- 225–272/222–269. [LIMIT](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit)의 반환량과 별도 시계열 설정, [terms](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)의 Document count error와 [캐시](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache)의 now 예외를 반영했다. [근사 집계](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-approximation)는 9.5 GA다.
- 274–390/271–387. [LOOKUP JOIN](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join)의 Parameters·Description에서 다중 값 불일치와 여러 일치 행을 구분했다. [Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity) Prerequisites의 조회 monitor/read, 취소 manage/all을 분리했다. [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs)의 9.4 preview·9.6 GA와 전용 파일 9.1을 구분했다.

## 원본 재검산과 반론

- 109–127/106–124. labs/repeat-96/console.py setup과 search의 64×5⁵ 및 서비스 여덟 개, [원본](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-runtime.json) 첫 분포와 나머지 28개를 1234567, 7654321, 3456712, 2176543 순으로 복원했다. 7행 중앙값은 각각 9, 496.5, 397, 735, 531.5, 1,822, 153ms다. 4·7행 범위는 592–967, 136–371ms다. 네 번씩 부분 응답 없이 같은 건수였다. 데이터 노드 3→4, 종료 시 shard 2개 이동과 캐시 영향은 분리하지 못했다.
- [측정 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/run.py) 31–180과 common.py 55–83, exp_a–h.json 대조. A 6쌍, B 7쌍, C 3쌍, D·E·G 각 2쌍 총 22개 회차별 중앙값 쌍을 양쪽 본문에서 찾았다. B의 직접 비교 7.5/12와 계산 열 156/69ms는 profile과 별개다. C는 UTF-8 재직렬화 크기다. D는 auth 표본만, E는 1위만, G는 st가 있는 12,536행만 맞았다. E는 gte와 >도 다르다. F는 검색어와 반환 열이 바뀌어 3.0을 모든 문서에 적용할 수 없다. H와 12월 14일 콘솔 주석은 반복 자료가 아니다. Pools를 붙이기 전부터 pool이 있어 어간 추출 효과를 단정하지 않았다.
- [COUNT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count) Parameters 및 labs/editorial-103/boundaries/cases.py 34–40의 3행·4값·2문서, reconciliation/cases.py 41–47의 전체/코드 있음/CASE/WHERE 순서로 [4,3,2,2], [1,1,0,0], [1,0,0,0], [0,0,null,0]을 대조했다. esql-limits/trial.py 20–44에서 반환량 1,000/10,000/10,003/1,000/17/20, LIMIT 전후 집계값 10,003과 5를 확인했다. 각 검산기로 두 회차씩 49·55·17개 요청을 오프라인에서 재검사했다. node labs/repeat-96/verify.mjs도 통과했다. 새 서버 실행은 없었다.
- 담당자 관점에서 735→153ms이면 배포하자는 반론에는 메시지 범위와 누락 비용으로 답했다. 시니어 검토 관점에서 같은 행 수면 충분하다는 반론에는 단일 행의 5 대 10,003을 제시했다. 외부 승인이나 실제 독자 시험은 아니다. 한국어는 서비스 범위, 영어는 입력과 결과 단위가 분명한지 따로 읽고 교차 확인했다. 392–414/389–411 핵심 판단 원문과 업그레이드 글의 담당 팀 링크를 유지했다. 절 구분자를 포함하면 각 언어 60개 주소가 일치한다. 절을 합치면 55개다. coverage.py, timings.py와 git diff --check가 통과했다.
- C12·13은 요약치만 있는 과거 측정과 단일 콘솔 기록, 시각 경계 불일치로 보류했다. C42·44는 모든 세부 문장과 최종 렌더링·외부 링크 전수 대조를 별도 검토한다. 모델 대리 시험과 빌드는 합본 단계다. 합격이나 자동 승인을 뜻하지 않는다.

## 통합 재심

[한국어 기준](https://github.com/Munsik/engineering-notes/commit/182a1bac141011f3a3412ff0cd2eaecf8bf5bada) · [영어 번역](https://github.com/Munsik/engineering-notes/commit/a37310f95d95c1e41547875acf5f415ed18a706f) · [대조 자료](batch-search-sources.tsv) · [판정과 보류 사유](decisions.tsv) · [질문](section-questions.tsv) · [원시 응답](batch-search-reader.jsonl)

- V03 search/03-esql.md [검색 기획](../../collections/06-search.md)과 [한국어](../../../src/content/docs/search/index.md)·[영어](../../../src/content/docs/en/search/index.md)에서 더 빨라져도 같은 문서를 찾는지 묻는다. 02의 매핑, 03의 집계 대상, 04의 분석 차이와 12의 순위 평가를 구분한다. 직접 진입해도 입력과 서비스 범위가 주어진다. 기대 문서와 비용·철회 조건을 적은 변경 기록이 종료 과제다. FAQ와 표는 언어별 같은 대표 글로 연결한다.

C05·06·07·15·27·43·45·47에 기재한 근거를 채택했다. 일반 FROM의 제한과 TS·PROMQL, 명령별 구독 조건을 분리했다. C08·21은 미확인 범위가 설명된 것과 전체 목록을 대조한 것을 구분해 보류했다. 사전 필터가 무조건 빠르다는 주장은 메시지에만 단어가 있는 다른 서비스 문서를 제외하는 반례로 기각했다. 결과 ID 자료가 없는 과거 비교는 등가성이나 운영 속도를 입증하지 못한다.

[실행 순서에 따른 시간 검산](../../../labs/editorial-103/recheck_search.py)과 [출력](batch-search-recheck.txt)은 같은 기록을 다시 읽은 값이다. Lucene pushdown 절 발췌 시험에서 125,063건 일치 여부, profile을 켠 상태의 시간인지, 운영 서비스명의 대문자 존재에 한영 모두 Y·N·U로 답했다. 첫 한국어 설명의 동사에 바이트 토큰이 그대로 출력돼 응답을 보존했다. 답 기호가 맞아도 설명 품질까지 통과한 것으로 보지 않는다. 실제 독자는 참여하지 않았다. 320px와 1280px에서 한영 표의 끝열, 도입·결과의 두 링크와 언어 전환을 로컬 Chrome으로 검사했다. 초기 모바일 자동화는 메뉴 선택자를 찾지 못해 렌더링한 사이드바 버튼으로 고쳐 재검사했다. 이 글은 콘솔 예제와 저장소 실험을 제공한다. 대화형 실습 전체의 직접 진입·초기화 검증을 대신하지 않는다.

보완표의 나머지 P는 미확인 상태다. 위의 질문과 반론은 기존 원고에 대한 사후 편집 기록이다. 기획 선행성, 효과를 뒷받침하는 문헌과 반대 근거, 자료별 권리와 메타데이터, 별도 반론 검토와 최종 독해 기록까지 일괄 승인하지 않는다.

## 2026-12-22 · 28c81f2 이후 개정

### 검색 03 개정 계획

당직 검색 운영자가 오류율 패널의 식을 바꿀지 정한다. 빠른 요청이 같은 사건을 세는가? 서버 시계가 어긋난 행은 어느 구간에 들어가는가? 추출 실패가 늘었는데 p95가 낮아지면 개선인가? 검색 02는 매핑과 필터를 대조했다. 03은 시각과 유효 표본이 맞을 때만 비용을 대조하고 고정한 구간, ID, 전체와 유효 행을 남긴다. 다음 04의 한국어 분석, 실제 요청 실패율, 배포 용량은 범위 밖이다. 최근 15분의 시작·종료에 걸친 합성 반례로 시간 조건을 대조한다.

### 검색 03 재심 · 2026-12-22

- 한영 ‘서비스별 오류율’부터 담당 팀 예제까지 여섯 곳의 시작 조건에 종료 미만을 더했다. [NOW 설명과 예](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/date-time-functions/now)는 현재 시각과 하한을, [WHERE](https://www.elastic.co/docs/reference/query-languages/esql/commands/where)는 참인 행 선택을 설명한다. 종료 미만은 인접 구간 중복을 피하기 위한 이 글의 선택이다. 10시 15분 마감에 10시 16분 오류를 포함하면 과대 집계할 수 있다. 마감 뒤에 도착한 과거 로그는 고정 시각으로 재조회해야 한다. 실험 D의 4시간 표본과 과거 Console은 변경하지 않았다.
- [COUNT 예제](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count)와 [PERCENTILE의 근사 계산](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/percentile)을 대조했다. 단일 duration 추출을 전제로 n 옆에 parsed를 실제 출력한다. 책임자가 p95 하락을 개선으로 보더라도 느린 요청만 변환에 실패할 수 있다. 엔지니어가 두 수가 같다고 반론해도 MATCH 앞에서 빠진 행과 잘못 읽은 숫자는 별도 대조해야 한다.
- [D 원본](https://github.com/Munsik/engineering-notes/blob/28c81f2e8aa1178c677add6348b65c61a24268e6/labs/search/esql/results/exp_d.json) 두 회차의 auth는 125,099·7,589·15,078건이다. CASE와 집계별 WHERE는 각각 193/121ms, 111.5/84ms다. [G 원본](https://github.com/Munsik/engineering-notes/blob/28c81f2e8aa1178c677add6348b65c61a24268e6/labs/search/esql/results/exp_g.json)의 DISSECT와 GROK은 1,764/1,714.5ms, 1,891.5/2,141ms이고 각각 st 12,536건이다. 이 기록으로 예제의 처리 시간 추출값을 검증할 수 없다. ECH 29개 응답의 partial은 모두 false다. recheck_search.py로 1234567, 7654321, 3456712, 2176543 순서를 적용한 중앙값은 차례로 9, 496.5, 397, 735, 531.5, 1822, 153ms다. 새 시험으로 세지 않았다. 전체 링크의 의미, 추론 서비스별 구독 조건, 실제 독해, 운영 지연 개선은 보류한다.

### 조정자 재심

- V01 search/03-esql.md main 8261b4a와 PR 28c81f2의 출처·한영 문체·용어·보안 기준은 같고 PR은 49개에 독자 관련 다섯 항목을 더했다. #101·102와 대상 경로가 겹치지 않는다. 두 언어의 시리즈 색인과 해당 본문을 대조했다. 콘텐츠 CC BY 4.0과 코드 MIT, [제3자 권리](../../../LICENSE) 구분을 유지하고 공개 시점은 다시 본다.
- V02 search/03-esql.md 당직 검색 운영자가 오류율 패널의 식을 바꿀지 정한다. 빠른 요청이 같은 사건을 세는가? 서버 시계가 어긋난 행은 어느 구간에 들어가는가? 추출 실패가 늘었는데 p95가 낮아지면 개선인가? 검색 02는 매핑과 필터를 대조했다. 03은 시각과 유효 표본이 맞을 때만 비용을 대조하고 고정한 구간, ID, 전체와 유효 행을 남긴다. 다음 04의 한국어 분석, 실제 요청 실패율, 배포 용량은 범위 밖이다. 최근 15분의 시작·종료에 걸친 합성 반례로 시간 조건을 대조한다.
- V06 search/03-esql.md 자정과 899초만 포함해야 한다. 900초와 901초의 오류를 포함하면 복구 뒤에도 3/4다. 두 회차 모두 종료 미만을 적용해 1/2을 확인했다. 정상 행 재처리 전에는 같은 조건도 1/1이었다. [STATS](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by)의 집계별 WHERE는 분자에만 걸었다.
- V10 search/03-esql.md 책임자가 빠른 응답을 택하기 전에 같은 구간의 ID와 표본을 대조한다. 엔지니어가 상한을 고정해도 늦게 복구한 행이 없으면 분모가 틀린다. COUNT와 PERCENTILE 예제는 변환 성공 수를 함께 보도록 바꿨다. 실제 요청 실패율과 처리 시간 개선은 보류했다. 절별 기호 4/6 일치.

[새 시험의 계획과 두 원본](../../../labs/editorial-103/partial-results/README.ko.md) · [한국어](https://github.com/Munsik/engineering-notes/commit/00349a25df7308186394bc3f0830aa053d78cc74) · [영어](https://github.com/Munsik/engineering-notes/commit/14eec05307505ffac8e0b2d2df930fe276b7a30b) · [모델 응답](coverage34-search-reader.jsonl). 세 번째 질문은 알 수 있는지 물어 N과 U를 구별하기 어렵다. 처음 정한 U로 집계하고 오독 여부는 보류했다. 실제 독자와 운영 효과는 미확인이다.

2026-12-22 [릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)와 [자체 구축](https://www.elastic.co/subscriptions)·[Hosted](https://www.elastic.co/subscriptions/cloud)를 대조했다. 새 노드는 9.6.0 Trial이다. 기본 ES|QL과 Logstash 행은 양쪽 네 등급에 표시된다. 추론, 중앙 관리와 필터별 구독은 별도다. 전체 문장별 의미와 버전별 예외는 미결이다.

[첫 시험](coverage34-search-initial-reader.jsonl)과 같은 입력을 다시 물어 두 번 모두 4/6이었다. 한영 모두 관측 단위는 설명했지만 실제 요청 수를 알 수 있는지 묻는 질문에 N을 골랐다. 두 응답을 독립 독자 수로 합산하지 않는다. 기본 언어와 달리 CHANGE_POINT와 CATEGORIZE에는 각 문서의 Platinum 조건이 있다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 언어 전환과 핵심 판단 직접 진입을 확인했다. 본문 이미지가 표시됐고 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 이 원고에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.

## 2026-12-23 · 검색 대상이 같은가

- V08 search/03-esql.md 검색 담당자가 결제 장애 문구를 찾다가 서비스 필터로 바꿔도 되는지 묻는 상황으로 시작한다. 한영 모두 메시지에 단어가 있는 사건과 해당 서비스가 남긴 사건을 분리한다. MATCH의 분석 대상과 keyword의 전체 값, 필터 추가와 교체를 예제에서 구별했다. 앞서 확인한 독자·인접 글·수집 범위와 반론을 컬렉션 6-3과 다시 대조했다.
- 운영 책임자는 건수가 같다면 빠른 쪽을 택하자고 할 수 있다. 원래 필요한 ID를 먼저 고정하면 합성 A·B·C에서 메시지 B·C가 서비스 A·C로 바뀐다. 두 번 모두 누락 B, 추가 A다. 서비스 소속이 목적이면 오히려 A·C를 받아들인다. 담당자는 누락·추가 ID를 남기고 목적과 일치한 조건끼리만 시간을 비교한다.
- 시니어 반론은 기존 비교의 4·7행에서는 조건을 더했으니 A가 생길 수 없다는 것이다. 맞다. 보관된 ECH 9.6.0 일곱 조건의 네 회차를 다시 읽었다. 두 행은 각 25,000건, 중앙값 735·153 ms지만 개별 ID가 없고 노드 상태가 달라 속도 차이의 원인을 분리할 수 없다. 새 비교는 조건을 교체한 경우만 다룬다. 시간은 새로 측정하지 않았다.
- [출처표](batch-search-sources.tsv)에서 ES|QL metadata fields의 _id, MATCH의 분석, REST 응답의 documents_found 추정 범위를 확인했다. 기본 단일 클러스터 질의와 별도 구독 조건이 있는 기능을 구분했다. 새로운 9.6.0 Trial 관측으로 Basic 사용권을 판정하지 않았다.
- C26 재개. 기존 한국어 단답 Y와 설명형 N이 갈렸다. 새 발췌 문항으로 이 차이를 덮지 않는다. C08·12·13·21·26·42·44는 미결이다. 화면 검토 대상은 언어별 표 12개와 그림 3개다. [발췌 응답](coverage40-search-reader.jsonl)

[격리 비교](../../../labs/editorial-103/membership-and-score/README.ko.md)와 [단답 형식 대조](../../../labs/editorial-103/reader/transfer/format40.md)는 각각 두 회차를 따로 기록했다. 한국어 fa6ea8a, 영어 f143fda의 해시와 번역 기준, 두 색인의 이동 경로를 재확인했다. 320·1280px에서 두 언어의 첫 화면과 요점 직행, 언어 전환, 표와 그림을 확인했다. 가로로 페이지가 넘치지 않았다. 본문에 별도 입력·초기화 위젯은 없다. 실제 독자의 독해는 미확인이다.

보조 모델의 기존 응답 두 개가 이전 발췌문을 가리켜 입력 해시 검사가 실패했다. 00:44:04~00:44:24에 같은 가중치로 두 문항만 다시 물었다. [9·10행](../../../labs/editorial-103/reader/challenge.jsonl)에서 한국어는 반환 행이 줄면 비교를 멈추고 ID별 건수와 집계값을 확인하자고 했고 영어는 행 수와 문서 구성이 달라지는지 묻는다. 두 답 모두 성능 개선으로 단정하지 않았다. 단답의 불일치는 여전히 남아 있다.

## 2026-12-23 · 여러 인덱스에서 같은 ID가 나올 때

438d283 이후 개정이다. 위 표와 당시 판단은 [이전 기록](https://github.com/Munsik/engineering-notes/tree/438d283ac5245ae2ef34074190b860ae304c795f/planning/reviews/evidence-103)에 보존했다. 새 비교에만 [실행 전 계획](../../../labs/editorial-103/index-and-filter/plan.ko.md)이 있다.

- C08 search/03-esql.md [6-3](../../collections/06-search.md)의 명령·GA, 검색과 점수, 필터 실행 위치, text, 잘못된 최적화 사례를 [한영 공통 출처 64개](batch-search-sources.tsv)와 기존 A–H에 대조했다. 구독표 566·567에서 자체 운영 Basic과 Hosted Standard의 ES|QL, 1348·1349에서 CHANGE_POINT와 CATEGORIZE의 Platinum 요건을 따로 확인했다. Trial에서 실행했다고 다른 등급을 판정하지 않았다.
- 계산 열과 원래 필드를 구분했다. 9.5.7 F는 EVAL x = 1 뒤 원래 message에 MATCH를 걸어 100,110건이다. ECH 9.5.5 H의 indexed_field 1건과 after_eval_col 0건은 관측치다. 1657의 원본에는 1658 코드에 있는 전체 값과 TO_TEXT 대조가 빠졌다. CONCAT(1656) 후 분석 방식 하나로 원인을 단정하던 설명을 거두고 양쪽에 확인 필요로 표시했다. 보관된 ECH 9.6.0의 28개 관측은 재검산이다. 중앙값 735와 153ms만으로 동등성을 판정하지 않았다.
- 책임자 반론은 ID별 건수까지 같으면 교체해도 된다는 것이다. [새 원본](../../../labs/editorial-103/index-and-filter/README.ko.md)은 매번 42 한 건인데 두 회차 모두 logs-a → logs-b → logs-a였다. 원래 조건에서 부분 결과도 없었다. 메시지 속 결제 오류를 찾는 담당자는 조건 교체를 보류하고 인덱스별 누락·추가를 남긴다. 서비스 소속이 목표일 때는 두 번째가 맞다. 시니어 검토에서 기본 라우팅 가정을 빼면 같은 인덱스 안에서도 ID가 겹칠 수 있어 고유성 확인을 추가했다(1653·1654·394). 고정 순서 두 요청군으로 속도 우위를 추정하지 않았다.
- V08의 기존 판단을 재검토했다. 한영 도입에서 서비스와 문구 선택을 먼저 묻고, 결과 건수에서 문서별 횟수와 집계값으로 이어지도록 했다. [발췌](section53-search-reader.jsonl) 한영 각 3개는 N·Y·U로 일치했다. 이전 한국어 단답과 달리 새 단답·설명형은 양 언어 모두 N이었다. 그러나 영어 자유 응답의 첫 조치는 점검 절차 대신 보류 문장을 되짚었고 실제 독자에게서 역전 조건을 확인하지 못했다. C26은 보류한다. C12·13·21·42·44도 유지한다.

2026-12-23에 [9.6.0 릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)와 [VeriEQL 시연 논문, PVLDB 2024, 4437쪽](https://www.vldb.org/pvldb/vol17/p4437-zhao.pdf)을 대조했다. SQL의 제한된 크기 내 동등성 검사와 달리 이 실험은 ES|QL의 한 입력에서 차이를 보인 것이다. 한 반례로 원래 목적의 교체는 거절할 수 있지만 두 번 일치하더라도 모든 입력의 동등성은 입증되지 않는다. 연구를 제품 동작의 출처로 쓰지 않았다.

## 2026-12-24 · 한영 재심

다른 서비스의 결제 오류도 필요한 당직자가 검색 01에서 고른 질의의 범위를 검토한다. B·C에서 A·C로 바뀐 교체와 메시지에 조건을 더하면 C만 남는 예측을 구분한다. 행 두 개가 같아도 ID가 다르면 시간 비교를 중단한다. LIMIT 5의 위치에 따라 10,003과 5가 된다. 요청별 결과 없이 오류 행 비율로 요청 실패율을 추정하지 않는다. [검산·독해·화면](batch64-review.md)에서 V02·03·06·08·10의 개정 범위와 V04·05·07·09·11의 확인 한계를 구분한다. C26을 보류한다.

## 2026-12-26 · 기능 조건과 화면 재심

- V11 search/03-esql.md · 시간 경계(종료 미만·시작만), 부정, 보류, 단위·수치, 사례 ID를 대조했고 대응 C 기준(C25, C33~38, C44~50)이 모두 E 또는 N이다. 320·1280px 한영 일반 진입, 요점 직행, 언어 전환, 표를 확인했다. 실제 독자, 편집 승인과 공개는 미확인이다. [114회차](batch114-review.md)

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 search/03-esql.md · 2026-12-26 Elastic 원문 41개를 다시 GET했다(동적 구독표 외 40개는 sha가 batch114와 같음). 명령·함수·runtime search·SCORE·근사 STATS·Query activity·Query logging 배지 22개, 자체 운영·ECH의 ES|QL 구독 행, CHANGE_POINT·CATEGORIZE Platinum과 근사 STATS Enterprise 조건을 정의·의무로 분류했다. labs/search/esql exp_a–h(버전 폴더 없는 단일 세트, README가 회차별 중앙값 출처 명시)와 repeat-96 ech-runtime.json을 GitHub raw로 받아 사본과 같음을 확인하고 수치를 재계산해 본문과 대조했다. 사전 필터 735→153ms, LIKE·MATCH, 계산 열 FilterOperator, KEEP, 집계별 WHERE, DISSECT 효과 주장이 실측 범위로 한정되고 ES|QL 대 Query DSL 우열은 보류됐음을 확인했다. MagicPush(SIGMOD 2023), PLAQUE(PACMMOD 2024), Pusharoo(PLDI 2026 채택), REI(arXiv, SIGMOD 2025 표기), 파이프 SQL(PVLDB 2024)과 ES|QL이 느렸다는 벤더 대조 결과를 대조했다(일반 웹 검색·초록 기준, ES|QL 동료 심사 연구는 없음). 135회차에 한국어 설명문의 '처리량이 달라집니다'를 성능 가이드 문구와 영어 설명문 강도에 맞춰 'ES|QL이 처리할 문서 수가 달라질 수 있습니다'로 좁혔다. 문헌은 일반 웹 검색과 초록 기준이며 학술 데이터베이스와 전문을 직접 확인하지 않았다. [135회차](batch135-review.md)

## 154회차 독립 환경의 보존본 검산

[근거와 반례](batch154-review.md) · [출처와 한계](batch154-sources.tsv)

- V05 search/03-esql.md 사전계획과 네 독립 노드의 ID·집계·필드·경고·거절·원복을 대조했다. 9.6.0 분석기 시험은 두 노드다. 입력·노드 독립성·기대 ID·부분 여부·예상 경고·오류·정리 중 하나가 어긋나면 해당 결론을 철회하고 원본을 보존한다.
- V07 search/03-esql.md 세 장의 과거 제품 화면을 제외했다. 원본의 ID와 연산자를 대조하는 표와 요청 확인 순서를 사용한다. 실행 코드는 보관된 합성 입력과 출력에서 추적했다.
- V09 search/03-esql.md 오래 걸려도 모든 결제 오류를 유지해야 한다는 조건을 적용했다. 빠른 결과라도 한 건이 빠지면 동일 작업으로 비교하지 않는다. 두 회차의 결과는 아래 기록에 남겼다.
- V11 search/03-esql.md 양 언어에서 링크 70종을 각각 86회 인용했다. 기존 제목과 코드, 요점으로 연결되는 두 위치를 대조했다.
