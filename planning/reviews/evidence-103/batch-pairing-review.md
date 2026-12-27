# 검색 02 · 결제 로그를 거르는 조건과 측정 단위

2026-12-22 10:35:30 KST 착수. 6f2dcb6e093494950bd8ba5aa4bedfd1167670ba의 [이전 검토](batch-boolquery-review.md), [기획 6-2](../../collections/06-search.md), [한국어](../../../src/content/docs/search/index.md)와 [영어](../../../src/content/docs/en/search/index.md) 색인을 먼저 읽었다.

## 편집 전 계획

- V01 search/02-query-dsl.md 기존 원고의 링크, 실험별 원본과 호출 코드를 재확인한다. [출처 기준](../../SOURCES.md), [한국어](../../style-guide.md), [영문](../../en-style-guide.md)과 [용어](../../en-glossary.md)를 적용한다. 브랜치와 열린 PR, 권리 고지는 통합 시점에 대조한다.
- V02 search/02-query-dsl.md 검색 01에서 Query DSL을 고른 결제 로그 화면 담당자가 장애 필터 변경을 배포할지 판단한다. INFO 200이 왜 보이는가? 두 요청에서 적중 건수가 같으면 결과도 같은가? 저장 공간과 반복 시간의 단위는 무엇인가? 같은 수에 ID가 바뀌는 반례와 전체 로그가 필요한 화면을 대조한다. 응답 속도 우열이나 접근 제어 효과는 범위 밖이다.
- V03 search/02-query-dsl.md 시리즈 출발 질문은 더 빠른 검색이 필수 문서를 유지하는가다. 02에서 포함·제외 ID와 원래 요청 및 후보 요청을 남기고, 03의 ES|QL에서 입력 문서와 집계를 대조한다. 04의 분석기 선택은 검색어를 토큰으로 분해하는 별도 판단이다. 12에서 상위 결과와 필요한 근거를 확인해 허용할 오류와 되돌릴 조건을 기록한다. 양 언어 색인의 기존 02 경로를 사용한다.

## C45 수치와 근거 재확인

2026-12-22 [실행 코드](../../../labs/search/query-dsl/run.py), [측정 함수](../../../labs/search/common.py), [환경](../../../labs/search/query-dsl/README.md)과 [A~G·I·J 저장값](../../../labs/search/query-dsl/results/)을 양쪽에서 대조했다. 아래는 기존 결과 재검산이다. 로컬 9.5.7 Basic 실험의 vCPU 1과 힙 1GB는 환경 설명에서 가져왔다.

- A. 두 회차 모두 세 조건에서 677건이다. 최대 점수 4.0789347을 4.08로 표시했다. 쿼리 캐시 추가·적중은 must 1·42, filter 3·84, 서비스 단독 0·0이다. 84/(84+48)은 63.6%다. 통계는 준비 3회 포함, 중앙값은 40회만 포함한다. 7/1ms에서 1/1ms로 달라졌다. 서비스만 남긴 응답은 두 번 모두 하한 10,000이다. D의 전체 125,063건을 A 응답에서 복원할 수 없다. ECH 9.5.5의 I는 200,001건, 7개 조합별 40회다. terms가 있는 네 조합만 추가 1이다.
- B와 G는 준비 없이 각 20회다. B의 size 10과 0 모두 서비스 집계가 있다. 상대 구간과 분 단위의 쿼리 캐시 적중·미적중은 19·24와 34·9, 다음 회차 19·24와 38·5다. size 0 요청 캐시 적중은 모두 0이다. G에서는 두 조건에서 각 19회 적중했다. 요청 시각과 집계 응답이 없어 같은 문서였다고 단정하지 않는다. 10시 15분 30초는 계산 예다.
- C의 30회 중앙값은 기본 14/14.5, 정확한 900,108건을 센 조건 13/15.5, 집계 생략 8/8ms다. D에서는 should 단독 69,434건, 결제 조건과 선택어 유무 각각 125,063건, 최소 1 또는 중첩 시 각각 8,652건이다. ERROR 200 등은 검증 예다.
- E는 ID 100만 건, 각 300회의 중앙값 0ms와 앞 101개 별도 프로파일 43.8/42.2 및 51.7/43.2µs다. 10,179,978 및 16,548,229바이트를 십진 MB로 반올림했다. F는 30만 건, 필드 55/38/45개, 저장 128,385,022/103,213,820/59,936,665바이트다. 명시 매핑 대비 증가율은 24.4%다. 호스트명 0/1,499/1,499건, CIDR 0/300,000/300,000건이다. 동적 하위 필드도 호스트명 1,499건이다. 구 검색은 최대 10건 요청 20회의 중앙값 6/357.5/322.5ms, 건수만 요청한 10회는 0.5/1/1.5ms다. 실제 반환 건수를 입증하는 응답은 없다.
- J의 고유 ID 200만 건에서 20회 프로파일 중앙값은 1개 0.052/0.043, 10개 0.152/0.163, 100개 1.046/0.183ms다. 1,000개는 8.028/0.828과 8.591/0.834ms다. 계정 100개 99,457건의 10.932/12.022ms는 1회차에만 있다. 고유 100개는 2회차에만 있어 같은 회차의 비교로 해석하지 않도록 수정했다.

## 반론과 검토 범위

- V06 search/02-query-dsl.md [세 문서](../../../labs/editorial-103/series-and-filters/)의 두 회차 모두 a,b → a,c → a → a → a,c다. 기대값 a 외에 들어온 문서가 바뀌었다. [다섯 조건](../../../labs/editorial-103/query-and-rollout/)도 75%에서 three·four, -25%에서 four였다. 별도 두 문서 시험은 [첫 회차](../../../labs/editorial-103/run1.ndjson)와 [둘째 회차](../../../labs/editorial-103/run2.ndjson)의 2행 및 17~19행에서 Trial, a → a,b → a를 확인했다.
- V10 search/02-query-dsl.md 책임자가 모든 결제 로그를 보려면 최소 1을 강제할 때 정상 기록을 잃는다. 실무자는 캐시 적중이 높으면 더 빨라진다고 반론할 수 있지만 A의 두 번째 중앙값은 같았다. 개별 지연, 부하와 ID 확인 없이 변경을 승인하지 않는다. 기존 검증 응답의 출처를 확인하기 어려워 특정 설명 문자열을 실제 반환값으로 인용하지 않았다.

2026-12-22 [Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query)의 기본 최소 일치 수, [비율 내림](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-minimum-should-match), [분 경계](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)의 gte와 lte, [쿼리 캐시](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)의 1만 문서·3%, 기본 최대 1만 쿼리·힙 10%, [요청 캐시](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache)의 size 0, [하한](https://www.elastic.co/docs/solutions/search/the-search-api), [동적 하위 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)의 256자, [릴리스](https://www.elastic.co/docs/release-notes/elasticsearch)와 [구독표](https://www.elastic.co/subscriptions)의 Query DSL 항목을 대조했다. 실제 계약과 Serverless, 과거 독립 반복, 전체 문장·버전 예외 및 독해는 남겼다. 코드 블록·절 제목·외부 링크를 양쪽에서 보존했다. C45를 확인하고 최종 승인은 보류한다.

2026-12-22 10:39:01 KST 원고·수치 대조 종료.

## 통합 재심

두 시도가 섞인 상황에서 결제 자체가 503인 요청은 a뿐이다. [nested 문서](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-nested-query)와 새 응답을 대조했다. 독립된 두 9.6.0 Trial 노드 모두 조건을 나누면 a와 b, 같은 시도 안에서 요구하면 a, 다시 나누면 a와 b였다. ID 집합 차이는 회차 간 0건이다. 장바구니에서만 503이 난 b도 조사 대상이라면 묶을 이유가 없다. 검색 결과로 실제 결제 실패나 조치 성공을 추론할 수 없다. 자체 관리형과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 Query DSL 행에서 각 등급의 제공 표시를 확인했다. 구독별 성능 검증은 하지 않았다.

C45는 두 언어에서 과거 통계의 분모와 단위, 예시, 신규 응답을 분리해 확인했다. C06·08·12·13·21·26·42~44는 미결이다. 모델은 절 질문 6/6, 전이 설명의 판정 2/2가 일치했지만 단답은 한국어만 맞았다. 자유 답변에서 한국어는 최소 일치 수 지정과 ID 확인 방법을 제시했으나 기본값 변경 이유를 빠뜨렸다. 영어는 1에서 0으로 바뀌는 조건을 설명했다. 적용 이유와 조치를 함께 재현하는지 다시 확인해야 한다.

[새 실험과 원본](../../../labs/editorial-103/pairs-and-values/) · [출처별 대조](batch-pairing-sources.tsv) · [절별 모델 응답](batch-pairing-reader.jsonl) · [전이 시험](../../../labs/editorial-103/reader/transfer/)

통합 검토에서 main 8261b4a와 PR의 기준 차이 및 [권리 고지](../../../LICENSE)를 확인했다. 자료 공개 시점의 확인은 남는다. 한영 색인에서 기존 대표 경로를 유지하고 위 인계 과제를 연결해 V03을 확인했다. V01·02·06·10은 위 범위에서 재검토했다. V04·05·07·08·09·11은 전체 근거, 비교 설계, 권리, 문체, 실습 및 독해 검토가 끝나지 않아 보류한다. 실제 초독자 시험은 하지 않았다.

한영 양쪽에서 일반 진입, 표와 언어 이동, 핵심 판단 직접 진입을 320px·1280px로 점검하고 390px에서도 판단 문구를 읽었다. 페이지 가로 넘침은 없었다. 영어판은 스크롤해 마지막 줄까지 확인했다.

## 2026-12-23 · 503이 없는 요청과 상태 미확인

- V08 search/02-query-dsl.md · 한국어 0e32e4a, 영어 7b2b670. 결제 필터 뒤 INFO 200이 나타나는 도입에서 후보 제한과 가점을 먼저 구별한다. 결제 실패라는 넓은 표현을 결제 시도의 503으로 좁혀 영어와 맞췄다. 두 언어에서 시도와 상위 요청을 구별하고 어느 절에서 제외할지 묻고 나서 ID를 공개한다. 결제 성공까지 추론하지 않는 조건도 같다.

C08 · [6-2](../../collections/06-search.md)와 [출처 목록](batch-pairing-sources.tsv)을 대조했다. 489에서 should만 있는 bool의 기본 1과 같은 단계에 filter를 넣은 경우 0, range의 gte 포함과 lt 제외, 노드 공용 쿼리 캐시와 기본 size 0의 샤드 요청 캐시를 구별했다. query-dsl의 과거 C 원본에서 회차당 조건별 30회 중앙값은 기본 14/14.5, true 13/15.5, false 8/8ms다. 정확한 수는 900,108이고 기본은 10,000 이상이다. G의 상대·절대 범위는 각각 두 번 모두 20회 중 19회 적중했다. 결과 집합의 동일성은 확인 필요. 기존 Basic 실험과 이번 자체 관리형 9.6.0 Trial을 구별한다. 다른 구독이나 Serverless에는 결과를 확대하지 않는다.

기존 pairs-and-values와 query-and-rollout을 재검산했다. 같은 시도에 두 조건을 요구하는 비교만으로는 요청 전체 제외를 검증할 수 없다. 1597의 must_not 절과 [사전 예상](../../../labs/editorial-103/conflicts-and-exclusions/plan.ko.md), 1634의 두 원본을 다시 열었다. 책임자가 503 기록이 없으면 채택하자고 해도 바깥 부정만 쓰면 5건 중 d와 e가 미확인인 채 남는다. 시니어의 반론대로 시도 유무만 확인해도 e에는 상태가 없다. 상태가 하나 이상 색인되고 누락과 503이 없는 c만 남겼다. 안쪽 부정으로 되돌리면 두 번 모두 a,b,c,e다. 미확인까지 조사 대상이면 d,e를 별도 목록에 보낸다.

[모델 응답](section47-pairing-reader.jsonl)은 선택 5/6 일치. 한국어가 a를 포함한 목록을 인용하고도 a가 남는지에 아니라고 답했다. 실제 독자는 미시험이다. C06·12·13·21·26·42~44와 최종 승인을 보류한다.

한영 합본에서 Chrome 320·1280px 일반 진입과 언어 전환, 표, 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침은 없었다. 390px에서도 판단 문단을 읽었다. 본문에 예측과 결과를 싣는 예제라 별도 조작형 실습의 초기화 시험은 수행하지 않았다.

## 2026-12-25 · 장부와 필수 조건 재심

- V11 search/02-query-dsl.md · 기본 0·1과 명시한 2, 세 절과 두 절, 요청 b의 탈락과 복구, 복제본 통계와 배포 보류 조건을 대조했다. 양 언어 단답과 설명이 갈려 V09는 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch92-review.md).

## 2026-12-26 · 단일 실행 범위와 요점 재심

- V09 search/02-query-dsl.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 Y인 전이 질문에 31b 단답·설명형이 한영 Y로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [118회차](batch118-review.md)

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 search/02-query-dsl.md · 2026-12-26 Elastic 원문 24개와 v9.6.0 QueryCacheStats, 구판(7.17 query cache·search speed·number, 2.x filter caching) 4개를 다시 받아(모두 200) 정의·의무(bool 기본 최소 일치 0·1, 비율 내림, took, track_total_hits 10,000, manage·monitor 권한, 구독표 자체 관리형 Basic, KQL 9.1 GA)와 구현 동작(term 제외·사용 이력·1만 건과 3% segment·힙 10%·10,000개, 요청 캐시 size=0·now, 동적 매핑 text+.keyword)을 효과 주장과 나눴다. 효과 주장(bool 중첩, now 반올림, match_only_text 구 검색, 숫자 ID keyword, track_total_hits, copy_to 등 튜닝, preference, Profile 오버헤드)은 Boolean query Note·Search speed·match_only_text·Numeric·The search API·Profile API 문장 강도 이하이고, 측정값(A·B·C·E·F·G·I·J)은 원본 results와 일치하며 회차·설정에 한정된다. 자체 C·J의 역전 결과를 본문이 공개한다. 2.x의 3% 기준(whichever is larger)이 현행 AND로 바뀐 개정과 keyword often faster 문장의 7.17 이후 유지를 확인했다. 관련도 효과 주장은 없다. 2023–2026 동료 심사 연구 중 Block-Max Pruning(SIGIR 2024)은 점수 기반 가지치기로 시각 정렬 실험과 범위가 다르고, 기능별 독립 평가와 반대 결과는 찾지 못했다. 프리프린트(arXiv 2611.28555)는 근거로 쓰지 않았다. 조정자가 Hosted 구독표 HTML에서 Query DSL 행이 Standard·Gold·Platinum·Enterprise 네 열 모두 체크임을 확인했다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [132회차](batch132-review.md)

## 154회차 독립 환경의 보존본 검산

[근거와 반례](batch154-review.md) · [출처와 한계](batch154-sources.tsv)

- V05 search/02-query-dsl.md 사전 입력과 전체 요청을 고정하고 같은 버전에서 노드를 새로 만든 두 회차를 대조했다. 위 결과는 ID·점수 여부·조건·캐시 카운터에 한정한다. 과거 Hosted의 입력 복원, 처리량이나 속도 개선의 증거가 아니다.
- V07 search/02-query-dsl.md 두 장의 과거 제품 화면을 제외하고 필수 ID와 점수 확인, 필드별 매핑 대조로 바꿨다. 합성 입력과 파생 계산은 계획·실행기·응답으로 추적했다. 과거 I와 J의 요약은 별도이며 기존 Hosted 코드의 부재를 보완한 것으로 보지 않는다.
- V09 search/02-query-dsl.md 팀 예시를 요점 앞 문단으로 옮기고 같은 bool에서 필터와 최소 일치 수를 함께 확인할 이유를 앞에 뒀다. 결제 로그에 필수인 ERROR 200과 INFO 503, 빼야 하는 INFO 200을 확인하고 후보와 가점을 구별한다.
- V11 search/02-query-dsl.md 한영 링크는 각각 46종 55회다. 기존 제목과 코드, 요점으로 연결되는 세 위치를 대조했다.
