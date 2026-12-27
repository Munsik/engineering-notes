# 검색 01 · 두 검색이 같은 로그를 빠뜨리는 경우

## 개정 전 계획 · 2026-12-22 14:33:28 KST 착수

- V01 search/01-query-languages.md 475588f01f3b3cfcdc8239a1ccc5c1cb5f25dcda의 [앞선 검토](batch-lang-review.md), [기획](../../collections/06-search.md), [한국어](../../../src/content/docs/search/index.md)·[영어](../../../src/content/docs/en/search/index.md) 색인, 두 원고와 실험 기록을 확인한다. 열린 PR과 main의 기준·권리 고지는 통합 검토에서 대조한다.
- V02 search/01-query-languages.md 결제 오류를 찾아야 하는 개발자가 Discover 조건을 옮기고 기존 검색을 교체할지 결정한다. 같은 개수면 충분할까? 두 결과의 ID까지 같아도 같은 필수 문서를 누락할 수 있을까? 응답이 잘렸는지는 무슨 기록으로 확인할까? 선행 글 없이 실행할 인터페이스와 필수 로그를 정한다. 02는 가점과 필수 조건, 03은 파이프 순서를 바꾼 결과를 다룬다. 이번에는 같은 두 결과에 독립된 정답을 대조한다. 순위와 응답 시간, 결제의 실제 성공 여부는 별도다.
- V03 search/01-query-languages.md 시리즈는 어떤 언어로 필요한 결과를 얻을지 묻고, 12에서 상위 결과와 답변 근거를 평가한 뒤 허용 비용과 철회 조건을 남긴다. 검색에서 바로 온 독자는 실행 위치, 매핑, 대상 인덱스와 시간 범위, 필수 ID를 알아야 한다. 여기서 예상·누락·추가 ID를 남기고 02·03에서 조건과 처리 순서를 확인한다.

## 편집 후 원본 대조 · 2026-12-22

- V06 search/01-query-languages.md [태그 네 건](../../../labs/editorial-103/search-scope/)에서 독립 기준은 a,b다. term은 a,b, 등식은 a, 행 확장 후 등식은 a,b, 확장을 제거하면 a였다. 두 검색 모두 단일값만 조회해 a를 반환하면 차집합은 비어 있어도 기준에서 b가 빠진다는 가정을 덧붙였다. 이 가정은 새 실행이 아니다. 알림 전송과 실제 결제 결과는 모두 미확인이다.
- V10 search/01-query-languages.md 책임자는 기존 결과와 ID까지 일치하면 교체하자고 할 수 있다. 독립된 필수 목록을 빼면 양쪽의 누락을 놓친다. 실무자는 서비스명이 결과에 있으므로 결제에서만 일어난 순서라고 볼 수 있다. [Console](../../../labs/search/console/01-query-languages.console)은 서비스명을 돌려주되 필터링하지 않는다. [수집 코드](../../../labs/search/query-languages/run.py)는 사용자와 수준만 요청한다. 두 요청을 분리했고 서비스가 달라도 일치할 수 있음을 예시로 제시했다. 기존 3개가 실제로 다른 서비스였다고 추정하지 않았다.

C45 한영 수치 대조

- [환경](../../../labs/search/query-languages/README.md)의 자체 관리형 9.5.7 Basic, 단일 노드 1 vCPU·heap 1GB·보안 끔과 [적재](../../../labs/search/query-dsl/results/load.json)의 100만 건을 대조했다. [일곱 표현](../../../labs/search/query-languages/results/result.json)은 공식 문서의 일곱 언어 중 Query DSL 3개, ES|QL 3개와 SQL 하나다. payment·ERROR 또는 WARN·500 이상 각 677건, SQL 변환은 단일 서비스 조건과 LIMIT 5 요청, EQL은 maxspan 30초·최대 3개·반환 3개다. EQL 서비스 필터 추가는 제안이다.
- [9.6.0 재생](../../../labs/replay/language.py)의 100만 건과 [생성기](../../../labs/_datagen/loggen.py)의 기본 seed 42를 확인했다. 5,000은 size·LIMIT·fetch_size다. SQL 커서는 코드가 검사하며 원래 응답 상태는 저장하지 않았다. 두 language 파일의 각 배열은 고유 순번 677개로 bool과 대칭차 0이다. [LIMIT 검산](../../../labs/editorial-103/esql-limits/) 두 회차에서 기본 1,000·상한 10,000 및 LIMIT 5 위치별 10,003과 5를 확인했다. 위 순번, 한도, 태그(LIMIT 10) 기록을 각각 두 번 재검산했고 차이는 없었다. [두 팀](../../../labs/editorial-103/cases.py)의 minimum_should_match 1과 ES|QL은 a만 남겼다. 모두 보관 기록이다.
- [LIMIT 설명](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit), [다중값 함수](https://www.elastic.co/docs/reference/query-languages/esql/esql-multivalued-fields), [EQL maxspan](https://www.elastic.co/docs/reference/query-languages/eql/eql-syntax), [규칙 시간대](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query) 대조. 서울 09시 포함·18시 제외와 현재 시각 15분 전 하한은 코드 예시다. [자체 관리형 구독표](https://www.elastic.co/subscriptions)의 SQL APIs는 Basic에 표시되고 JDBC·ODBC Client는 Basic에 표시되지 않는다. 연계 기능·배포별 전수 확인, 실제 독자와 최종 승인은 보류한다.
2026-12-22 14:36:44 KST 편별 검토 종료

## 통합 재심 · 2026-12-22

[실험 계획과 두 원본](../../../labs/editorial-103/scope-recheck/) · [출처별 해시](batch-langcheck-sources.tsv) · [절별 독해](batch-langcheck-reader.jsonl) · [전이 응답](../../../labs/editorial-103/reader/transfer/)

열린 PR #100·101·102와 작업 트리를 대조했다. main 8261b4a와 기준 475588f에서 출처·문체·용어·보안 지침은 같았다. PR의 다섯 추가 항목과 제3자 자료 고지를 포함했다. 양 언어 색인의 대표 경로와 앞뒤 과제를 확인해 V03을 기록했다. V01·02·06·10을 개정 범위에서 재심했다. 전체 문헌·기존 실험 설계·권리·문체·요점·독자 검증을 마치지 않아 V04·05·07·08·09·11은 보류한다.

[MV_EXPAND](https://www.elastic.co/docs/reference/query-languages/esql/commands/mv_expand)와 두 회차의 응답을 대조했다. 네 문서 중 두 문서가 필수다. r로 시작하는 값이 두 개인 b는 각 회차에 2행, 단일 인덱스에서 ID로 묶으면 1행, 묶기를 제거하면 다시 2행이다. 태그마다 조치한다면 묶기가 오히려 누락을 만든다. 여러 인덱스에서 ID만으로 같은 문서라고 볼 수 없다. 9.5.7의 일곱 집계, 9.6.0의 두 순번 기록 각 일곱 목록과 기준 목록 간 대칭차 0, 최대 세 시퀀스와 필터 차이, 행 제한을 대조해 C45를 확인했다. 과거 기록을 새 실행과 분리했다.

절별 6/6이 예상과 일치했다. 한국어 자유 답변은 예상 목록과 대조하라고 했지만 먼저 같은 건수를 다시 확인하라고도 했다. 새 상황에서 같은 건수만으로 교체를 허용하는 한국어 단답 Y가 나왔다. 영어 단답과 한영 설명형은 N이었다. 모델 대리 시험이며 실제 초독자와 담당자 승인은 미확인이다. C26은 보류한다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 도식, 언어 전환과 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 두 글에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.

## 2026-12-24 · 보관 자료와 개정본 재심

검색 전환 전 원본에서 조사할 ID와 조치 횟수를 먼저 정한다. 합성 로그 100만 건에서 조건에 맞는 677개의 ID를 두 회차 일곱 방식과 대조했다. 같은 ID가 두 결과에서 함께 빠져도 상호 비교로는 찾지 못한다. 부분 응답은 보류한다. [대조 기록](batch65-review.md)에서 V02·03·06·10의 추가 근거와 나머지 검토 범위를 구분한다. C26 P · 한국어 단답에서 건수가 같고 ID가 다른 결과를 동일하다고 답했다.

## 2026-12-24 · 문서 식별과 datafeed 재개 경계 재심

- V08 search/01-query-languages.md 오늘 빠진 결제 오류와 어제 잘못 잡힌 주문 오류로 시작한다. 문서와 결제의 단위를 나누고 기본 라우팅과 사용자 지정 라우팅의 예외를 구분했다. 한영 제목과 절, 용어와 반복을 재독했다.
- V11 search/01-query-languages.md 두 인덱스의 a·b·c, 677건, 두 필드의 묶음과 처리 횟수, 부분 응답의 재조회, 도식 한 개와 이미지 세 개를 대조했다. 한영 320·1280px 일반 및 요점 직행, 표와 언어 전환을 확인했다. 독립 웹 실습 없음. [근거와 독해 미결](batch74-review.md).

## 2026-12-24 · 요점과 근거 재심

- V11 search/01-query-languages.md 기본 라우팅에서 문서 출처가 바뀐 b와 부분 응답 재조회, Basic과 유료 기능의 구분을 대조했다. 한영 320·1280px 일반 진입과 핵심 판단 직행을 확인했다. V04와 V05는 이번 범위만 재심했다. V09와 C26은 단답과 설명 불일치로 보류한다. 실제 독자와 승인은 미확인이다. [원전과 비교](batch81-review.md).

## 2026-12-25 · 수집과 검색의 누락 재심

- V11 search/01-query-languages.md · 677개 순번과 누락·명시적 null, 교체 보류와 기존 오류 수정의 차이를 대조했다. 제한 단답과 설명형이 갈려 V09를 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch95-review.md).

## 2026-12-25 · 승인 대상과 문서 식별 재심

- V11 search/01-query-languages.md · 상태 코드 500 포함, PIT, 677건의 순번, b·b와 b·c의 그룹 수와 조치 단위를 대조했다. 제한 단답과 설명이 달라 C26·V09를 남긴다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch100-review.md).

## 2026-12-25 · 기능표 출처와 동등성 판단 재심

- V04 search/01-query-languages.md · 구독표·API 기본값(정의·의무), EQL·ES|QL·라우팅 동작(구현)을 나눠 출처를 달았고 효과 주장이 없다. 기능표 모든 셀을 현재 문서의 상태·버전·Serverless 배지와 대조했다. [110회차](batch110-review.md)
- V09 search/01-query-languages.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 31b 진단이 한영 N으로 두 회차 같고 31b 설명형과 gemma4:latest 자유 단답도 한영 N이다. gemma4:latest 제한 응답의 한국어 Y·영어 U는 불일치로 기록한다. 320·1280px 일반 진입과 직행을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.

## 157회차 기존 관찰과 적용 범위

[재검산](batch157-review.md) · [출처](batch157-sources.tsv)

- V05 search/01-query-languages.md 110차에서 지적한 [9.5.7 집계](../../../labs/search/query-languages/results/result.json)는 표현별 한 번이며 원래 ID가 없다. [9.6.0 목록 생성](../../../labs/replay/language.py)은 같은 인덱스에 대한 두 차례의 정렬된 순번뿐이다. 일곱 표현의 우열이나 일반적인 동치를 판단하지 않았다. 별도 [74차의 실험 기록](../../../labs/editorial-103/identity-and-restart/README.ko.md)과 [실제 1회차](../../../labs/editorial-103/identity-and-restart/run1.json)·[2회차](../../../labs/editorial-103/identity-and-restart/run2.json)를 사용했다. 9.6.0 Trial의 네 합성 문서에서 두 조건은 모두 a와 b를 한 번씩 반환했지만 b의 출처가 logs-24에서 logs-23으로 바뀌어 결제 오류가 한 건 빠진다. 응답 네 건 모두 is_partial은 false다. 이 사례는 현재 남은 기록의 사후 대조다. 가상의 응답을 다룬 query-plan을 제품의 선행 비교로 쓰지 않았다. [다중값](../../../labs/editorial-103/search-scope/plan.ko.md)·[반복 행](../../../labs/editorial-103/scope-recheck/plan.ko.md)·[라우팅](../../../labs/editorial-103/targets-and-routing/plan.ko.md)의 사전 예상과 각 두 회차도 대조했다. 시간 초과·실패 샤드·부분 응답이나 누락·중복이 있으면 교체를 보류한다. 실제 조사와 성능은 미확인이다.
- V07 search/01-query-languages.md [로그 생성기](../../../labs/_datagen/loggen.py), [기존 세 조건과 집계](../../../labs/search/query-languages/run.py), [저장 순번](../../../labs/replay/results/language1.json) 및 [둘째 목록](../../../labs/replay/results/language2.json), 직접 지정한 네 문서와 실제 ES|QL의 인덱스·ID별 횟수를 대조했다. 기존 Discover 언어 메뉴와 KQL 함수, Elasticsearch 쿼리 규칙 화면 세 곳은 공식 모드·조건·경보 단위 설명으로 바꿨다. 화면 속 별도 시간 범위·건수·호스트·경고를 세 조건 실측에 합치지 않았다. [기존 파일과 출처](../asset-sources.md)는 보존하고 제삼자 제품 화면의 재배포나 재허락은 인정하지 않았다.
- V09 search/01-query-languages.md 교체하려는 조건이 다른 문서를 찾으면 건수가 같아도 중지한다.
- V11 search/01-query-languages.md 한영 각 86회 인용을 대조하고 같은 주소의 절별 링크를 구별했다.
