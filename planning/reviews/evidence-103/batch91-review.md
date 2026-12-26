# 전체 작업 수와 배정 수, 검색 건수와 필수 구문

2026-12-25 한국 시각 02:32:58 시작. PR #100 head 2085bdc, GitHub 표시 base 8261b4a, main bc6c19e. 열린 #101·102와 공유 작업 트리의 미완료 경로를 피했다. base에서 main까지 변경은 기획·권리·실험·선정 원고 및 색인을 바꾸지 않았고 현재 head와 충돌 없이 합칠 수 있는지 확인했다. main의 49개와 PR의 54개, 출처·문체·용어집, 보안 기준 및 권리 고지 차이는 [기존 대조](project-v1.md)를 재사용한다. 이번 글은 보안 시리즈 밖이다. 지정 리뷰의 ID·제목·커밋, 7f1a678 기준본 28개와 순서별 교체 해시를 대조했다. [이전 본문](pr100-history-2085bdc.md) · [인계 기록](handoff-7f1a678.md)

## 이번 개정 범위

개별 계획과 근거 작성이 02:35:13~02:37:57에 겹쳤다. 65회차의 합계와 별칭 사례를 반복하지 않고 새 조건을 [실행 전 계획](../../../labs/editorial-103/page-and-position/plan.md)에 적었다.

- 이상 탐지 11. 03에서 작업별 메모리를 추정한 운영자가 재시작을 나눌지 결정한다. 작업 목록의 개수가 배정 수인가? 이미 배정된 작업도 opening에 남는가? 06에서 알림을 점검하기 전 작업별 배정과 입력 처리 기록을 남긴다. 새 비교에서 시작 시간 단축이나 노드 추가 효과를 추정하지 않는다.
- 검색 04. 02에서 질의 목적을 정한 검색 담당자가 사전과 검색 설정을 바꿀 때 구문 결과를 유지할 수 있는가? 사전 파일에도 플러그인 업로드 등급이 필요한가? 05의 동의어 적용 전 필수 구문·기대 ID와 허용 간격을 적고 전환을 결정한다. 전체 관련성이나 비용을 예측하지 않는다.

## 공식 문서 재확인

12월 25일 [배포별 출처·원본 목록](batch91-sources.tsv)의 ID를 쓴다. 한영에서 이상 탐지 31개, 검색 46개 주소가 일치했다. 최근 3년 검색에서 이 두 입력과 같은 조건으로 용량·관련성 효과를 정량화한 동료 심사 자료는 확인하지 못했다.

### 이상 탐지 11

- [Anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection), 302 설정과 282 확장. 이상 탐지는 Stack과 Serverless에서 정식이지만 371 Machine learning settings의 노드 설정은 Hosted와 자체 관리형 범위다. 설정별 max_open_jobs(기본 512, 이상 탐지와 데이터 프레임 분석 합산), 메모리 제한과 동시 시작(기본 2)을 구별했다. 운영자 권한 기능이 활성화되면 마지막 설정의 변경은 운영자에게 한정된다. 497 Elasticsearch 릴리스 노트의 9.2.8·9.3.0 #139668에서 opened 상태 전환을 다시 시도하는 수정도 확인했다. 대기 상태만으로 원인을 확정하지 않는다.
- 566·567의 Machine learning anomaly detection과 Anomaly detection rule types, 자체 관리형 각주 5·18과 Hosted 각주 4를 확인했다. 양쪽 모두 Platinum·Enterprise이며 자체 관리형 신규 Platinum 가입 제한을 유지했다. 실제 계약은 확인하지 않았다. 290 Classic Alerting의 작업 상태 규칙은 soft_limit과 hard_limit을 확인하되 오류 메시지는 규칙 생성 이후만 본다.
- Stack 통계 140·1426의 monitor_ml, from·size와 노드 필드, 147·151 생성·수정, 145 달력, 292 규칙과 293 모집단 기능을 대조했다. 164 Sync saved objects의 기본 Space와 ML All 권한, 232 준비 및 148 업그레이드 모드의 manage_ml, 1427·1661·1497·1363의 실시간 입력과 확정 버킷을 구분했다. 886·887 두 환경 통계의 요청 메모리와 실제 적용 한도, 최고치가 같다는 근거는 없다.
- 772 alloc_first_open에서 최대 512개에 기존 13개가 남아 600개 중 101개가 대기했다. 담당자가 분산 기동으로 해결하자고 해도 빈자리는 늘지 않는다. 반대로 메모리가 모자라면 더 일찍 막힌다. alloc_reopen의 49.7초는 요청 종료다. 113초에 384개, 132초에 480개 배정을 관측했다. upgrade_mode의 494개 중 480개 재배정 96초·124초의 차이는 28초다. 실시간 처리나 나머지 14개의 실패를 단정하지 않는다. 동기화한 객체 602개도 실패 수로 쓰지 않았다.

### 검색 04

- 404·1748의 핵심 분석 플러그인과 1747의 Serverless 지원 절, 1749 인덱스 생성 스키마를 대조했다. 자체 관리형은 모든 노드에 맞는 버전을 설치하고 다시 시작한다. Serverless는 핵심 분석 플러그인을 포함하나 사전 파일·확장 업로드는 지원하지 않는다. nori_tokenizer의 user_dictionary_rules는 인라인 대안이며 해당 배포에서 실행하지 않았다. ECE의 번들과 ECK의 설정 마운트를 구분했다.
- 1431 Add plugins와 194 Upload an extension using the API. 담당자가 사전을 위해 플러그인 업로드 등급을 구매하자고 하면 번들 여부부터 확인한다. Hosted의 직접 플러그인 업로드는 Gold·Platinum·Enterprise, 사전 번들은 모든 등급이다. 20 MB와 Platinum·Enterprise의 8 GB 상한 안에서도 200 MB 초과는 API가 필요하다.
- 338·339·340 분석과 토큰 그래프, 405·408 기본 분석기와 분해, 407 품사, 406 숫자와 1662 읽기 변환, 1448·1663 match 및 구문을 대조했다. [MATCH](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/match)와 [MATCH_PHRASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/match_phrase)의 기본 형태는 Stack 9.1+ 및 Serverless 정식이다. 콜론은 MATCH의 축약이다. [제약](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-keyword-fallback)에서 일반 동등 비교와 전문 검색의 차이 및 WHERE 위치를 확인했다. 본문의 직접 필드 비교를 모든 표현식에 확대하지 않는다.
- [9.6.0 REST 명세](https://github.com/elastic/elasticsearch/tree/v9.6.0/rest-api-spec/src/main/resources/rest-api-spec/api)에서 1397 analyze, 1437 termvectors, 1664 close, 1667 update_aliases, 153 reindex, 154 search, 1258 update_by_query는 stable이다. 129 indices.disk_usage는 experimental이며 공식 참조의 7.15+ 표기와 일치한다. 911·912에서 title 역색인 바이트의 절대 차이는 discard 321, mixed 411, none 499다. 작은 인덱스의 오차와 전체 크기를 구분했다.
- 941·942에서 부분어 폰의 14,304건은 유지돼도 휴대폰케이스 구문이 7,131→0건이므로 전환을 보류한다. 1746의 Hosted 9.5.5는 50건씩 두 집단에서 OR 100건, AND·100%·구문 각각 50건이다. 이 결과로 10만 상품에서 어느 ID가 일치했는지 추론하지 않는다.

## 새 비교와 독해

[합성 비교와 원본](../../../labs/editorial-103/page-and-position/) 5e81441, ID 1745. 처음에는 소스 인덱스 누락으로 HTTP 400, 다음은 플러그인 심볼릭 링크 복사 실패였다. 소스를 만들고 검증한 ZIP 파일을 복사했다. 02:38:23~02:39:33에 자체 관리형 9.6.0 Trial 노드 두 대를 한 대씩 새로 실행했다. 회차별 22개 요청 입력이 같고 아래 결과의 편차는 0건이다. 별도 recount1·2는 기존 원본 재집계다.

- 작업 두 건이 보였다는 반론에서 ID를 빼면 첫 페이지 중복을 놓친다. offset 0·0에서는 a·a, 0·1에서는 a·b로 나왔고 2에서는 필터링 후 count만 남았다. 두 ID 모두 stopped여서 배정은 0건이다. 작업 시작·재배정이나 시점이 다른 조회의 일관성은 검증하지 않았다.
- 도시와 교통을 모두 포함하면 된다는 반론에서 인접 조건을 제거하면 도시 버스 교통까지 허용하게 된다. 두 제목에서 교통의 위치는 1과 2다. slop 0·1·0에서 a → a와 b → a로 돌아왔다. 중간 단어를 허용하면 두 번째 문서의 판단도 달라진다.
- [요점만 읽은 대리 시험](../../../labs/editorial-103/reader/retest91/) 02:41:30~02:42:35. 같은 문항으로 두 번씩 실행했다. 네 한영 조합 모두 선택 제한 N, 설명형 Y였다. 제한을 풀면 이상 탐지 N, 검색 Y였다. 자유 응답에서 이상 탐지 영어는 확정 버킷을 짚었으나 여유 메모리만으로 결정을 내리지 못했다. 검색 한국어는 분석 단계와 저장 단어를 구분했다. 실제 독자와 새 질문에 대한 검증은 없다.
- 한영에서 작업별 13·499·101, 494와 480, 새 입력 확인과 보류, 사전 제한, 구문 결과·허용 간격·전환 철회 조건을 대조했다. 이번 추가 판정은 각 C06뿐이다. C26·V09는 미결이다. 기록되지 않은 과거 응답과 실제 적용 한도, Console 전체 실행, 모든 인용의 의미와 발행 시점 조건, 최종 승인은 별도 확인한다.
- 02:41:30~02:44:04 최종 원고 빌드와 링크, SEO, 번역, 보관 원본 및 Chrome 320·1280px 한영 일반 진입과 요점 직행 각 8건을 확인했다. 표 끝 열, 그림·도식, 언어 전환과 요점 링크도 확인했다. 두 글 모두 독립 조작형 실습은 없다.
