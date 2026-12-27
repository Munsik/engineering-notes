# 검색 대상과 한국어 구문을 보존하는 조건

2026-12-28 KST. [직전 상태](pr100-history-39ada1e.md) · [한국어](https://github.com/Munsik/engineering-notes/commit/511f7b160fa2d302751041bc1f7bd952a427f8cf) · [영어](https://github.com/Munsik/engineering-notes/commit/1b45130026c092f441312d06871144dc737a4ec4) · [출처](batch157-sources.tsv) · [독해 응답](../../../labs/editorial-103/reader/retest157).

제품을 새로 실행하지 않았다. 원본에 있는 정답과 실패 조건, 실행기의 대조식, 최초 보관본의 작성 순서와 실제 응답 두 묶음을 비교했다. 일부 계획과 결과는 함께 커밋됐다. 이 경우 커밋 시간만으로 선후를 정하지 않았다. 이전 계획을 입증하지 못한 비교는 사후 관찰로만 남긴다. 116개 주소의 원문과 각 글의 첫 인용을 확인했다. 디렉터리 링크는 고정 리비전의 대표 파일로 대조했다.

## 검색 01

- V05 search/01-query-languages.md 110차에서 지적한 [9.5.7 집계](../../../labs/search/query-languages/results/result.json)는 표현별 한 번이며 원래 ID가 없다. [9.6.0 목록 생성](../../../labs/replay/language.py)은 같은 인덱스에 대한 두 차례의 정렬된 순번뿐이다. 일곱 표현의 우열이나 일반적인 동치를 판단하지 않았다. 별도 [74차의 실험 기록](../../../labs/editorial-103/identity-and-restart/README.ko.md)과 [실제 1회차](../../../labs/editorial-103/identity-and-restart/run1.json)·[2회차](../../../labs/editorial-103/identity-and-restart/run2.json)를 사용했다. 9.6.0 Trial의 네 합성 문서에서 두 조건은 모두 a와 b를 한 번씩 반환했지만 b의 출처가 logs-24에서 logs-23으로 바뀌어 결제 오류가 한 건 빠진다. 응답 네 건 모두 is_partial은 false다. 이 사례는 현재 남은 기록의 사후 대조다. 가상의 응답을 다룬 query-plan을 제품의 선행 비교로 쓰지 않았다. [다중값](../../../labs/editorial-103/search-scope/plan.ko.md)·[반복 행](../../../labs/editorial-103/scope-recheck/plan.ko.md)·[라우팅](../../../labs/editorial-103/targets-and-routing/plan.ko.md)의 사전 예상과 각 두 회차도 대조했다. 시간 초과·실패 샤드·부분 응답이나 누락·중복이 있으면 교체를 보류한다. 실제 조사와 성능은 미확인이다.
- V07 search/01-query-languages.md [로그 생성기](../../../labs/_datagen/loggen.py), [기존 세 조건과 집계](../../../labs/search/query-languages/run.py), [저장 순번](../../../labs/replay/results/language1.json) 및 [둘째 목록](../../../labs/replay/results/language2.json), 직접 지정한 네 문서와 실제 ES|QL의 인덱스·ID별 횟수를 대조했다. 기존 Discover 언어 메뉴와 KQL 함수, Elasticsearch 쿼리 규칙 화면 세 곳은 공식 모드·조건·경보 단위 설명으로 바꿨다. 화면 속 별도 시간 범위·건수·호스트·경고를 세 조건 실측에 합치지 않았다. [기존 파일과 출처](../asset-sources.md)는 보존하고 제삼자 제품 화면의 재배포나 재허락은 인정하지 않았다.
- V09 search/01-query-languages.md 교체하려는 조건이 다른 문서를 찾으면 건수가 같아도 중지한다.
- V11 search/01-query-languages.md 한영 각 86회 인용을 대조하고 같은 주소의 절별 링크를 구별했다.

## 검색 04

- V05 search/04-korean-analysis.md 111차의 [옛 A–H](../../../labs/search/korean-analysis/)는 각각 1회다. [로컬 9.6.0 첫째](../../../labs/replay/results/nori1.json)·[둘째](../../../labs/replay/results/nori2.json)는 A·B·C·H만 담으며 C의 역색인 바이트는 다르다. 사전 계획 없는 자료를 별칭 전환의 증거로 쓰지 않았다. [실행 전 대상과 철회 기준](../../../labs/editorial-103/stored-terms/plan.ko.md)에 따라 9.6.0 Basic 새 노드마다 합성 제목 도시교통 한 건을 색인한 [첫 회차](../../../labs/editorial-103/stored-terms/run1.json)·[둘째 회차](../../../labs/editorial-103/stored-terms/run2.json)를 대조했다. 분리와 결합 질의 순으로 before에서 a·없음, after에서 없음·a였다. 재색인 생성 1건·충돌 0건·실패 없음이어도 splitko를 계속 쓰면 새 인덱스에서 필수 ID를 놓친다. term_vector yes는 단어 집합, 질의 분석은 위치, 구문 실행은 ID의 근거다. [slop 복귀](../../../labs/editorial-103/page-and-position/plan.md)와 [별칭 대상](../../../labs/editorial-103/alias-and-version/plan.ko.md)도 각 두 번 대조했다. 복사 중 변경분 또는 필수 구문별 새 인덱스 결과가 미확인이면 전환을 보류한다. 성능·재현율·실서비스 전환 성공은 미확인이다.
- V07 search/04-korean-analysis.md [합성 상품 생성기](../../../labs/search/catalog.py), [문장·모드·사전·품사 목록](../../../labs/search/korean-analysis/run.py), [실험 A](../../../labs/search/korean-analysis/results/exp_a.json)의 전체 문장 토큰과 [실험 B](../../../labs/search/korean-analysis/results/exp_b.json)·[실험 H](../../../labs/search/korean-analysis/results/exp_h.json)의 접두사 결과를 대조했다. 화면 두 장 대신 요청에서 확인할 속성과 원문에 보존된 토큰을 구분했다. 상세 화면은 문장의 앞부분만 분석했고 실험 A에는 각 품사 값이 없다. 별도 합성 제목의 분석기와 저장 단어, 구문 검색 ID는 요청과 응답으로 확인했다. [기존 자산 이력](../asset-sources.md)은 보존하고 화면의 촬영 환경, 제삼자 자료의 공개·재허락 권리는 별도다.
- V09 search/04-korean-analysis.md 색인과 질의 양쪽을 분석하고 새 인덱스 단독으로 필수 구문마다 확인한다.
- V11 search/04-korean-analysis.md 한영 각 67회 인용을 대조했다. 원고별 세 경로가 같은 요점으로 연결된다.

### 재검산의 범위

11회차의 저장 단어와 14회차의 다중값은 별도 보관본의 계획과 실행기, 두 응답을 대조했다. 검색 01은 14·30·100회차의 문서별 횟수와 업무 키 대조, 검색 04는 11·31·72·91회차의 저장 단어·구문·최종 별칭 확인을 근거로 삼는다. 74회차의 인덱스별 결과는 고정된 응답의 사후 대조다. 이력에 있는 가상 응답 계획으로 제품 실험의 선행 여부를 입증하지 않았다.

## 한영 독해

두 편의 핵심 판단과 원래 질문을 유지했다. [적용 질문](../../../labs/editorial-103/reader/transfer/scenarios.tsv)에서 왼쪽 두 글자는 search/01-query-languages.md의 한영, 오른쪽 두 글자는 search/04-korean-analysis.md의 한영 응답이다. 기대값은 NNYY다. 두 번의 응답 원문을 각각 보존했다.

| 단계 | 작은 모델 제한 단답 | 형식 미지정 단답 | 31b 설명형 | 31b 단답 |
| --- | --- | --- | --- | --- |
| 수정 전 | YUNN | NNYY | NNYY | NNYY |
| 수정 후 | YUNN | NNYY | NNYY | NNYY |

검색 01은 원본에 있는 조사 대상과 대상별 조치 횟수가 각각 일치하는지를 먼저 보도록 했다. 31b 설명형은 한국어에서 대상과 조치 횟수를, 영어에서 같은 건수라도 결제 실패를 놓칠 수 있는 예를 들었다. 자유 응답도 화면과 API 결과를 원본과 대조하거나 원본 목록부터 확보하라고 답했다.

검색 04는 두 언어의 설명형 모두 같은 복합명사를 두 분석기로 나눠 확인했다. 한국어 자유 응답은 기존 문서의 저장 단어와 분석기의 단어·위치를 비교했고, 영어는 비교 결과가 없어 재색인을 결정할 수 없다며 저장 단어를 먼저 확인했다.

두 글 모두 요점을 보존했다. 작은 모델의 제한 단답은 네 경우 모두 기대와 달랐다. 같은 모델의 형식 미지정 단답과 31b 설명형·단답은 네 경우 모두 일치했다. 두 번씩 반복한 각 방식의 응답도 같았다. 변경 전후의 요점 독해를 새 본문 전체에 대한 검증이나 실제 독자 승인으로 해석하지 않는다.

두 글을 한국어와 영어로 각각 320px와 1280px에서 열어 표의 끝 열과 요점, 언어 전환을 확인했다. 일반 진입 8건과 요점 직접 진입 8건을 따로 검사했다.

## Discover의 버전 표시

[공식 실습](https://www.elastic.co/docs/explore-analyze/discover/try-esql) 원문의 article 안에서 [출처 1914](availability.tsv)의 표시 네 곳을 확인했다. 앞 두 곳은 페이지의 적용 범위이고, 뒤 두 곳은 별도 팁에 붙은 미리보기 표시다. 검색 01의 인용은 FROM으로 조회 대상을 정하는 절차에 한정했다.
