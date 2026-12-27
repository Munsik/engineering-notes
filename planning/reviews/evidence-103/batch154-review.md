# 검색 조건을 바꿀 때 놓치는 문서 검산

2026년 12월 27일. [직전 상태](pr100-history-c72b7f9.md) · [한국어](https://github.com/Munsik/engineering-notes/commit/49af9a38e02d6461a1b78101ada9b9cd8987cf8f) · [영어](https://github.com/Munsik/engineering-notes/commit/aae1accfe2ffcb8230db93e4044b6287897ef957) · [근거표](batch154-sources.tsv).

이번에는 보관한 두 실험의 계획과 응답을 통합했다. **새 제품 실행은 없었다.** 이전 별도 작업본에서 실행 전에 계획을 커밋한 뒤 수집한 자료다. 계획과 결과를 원래 순서로 합본에 반영하고 네 디렉터리의 각 시점 Git 트리와 검산 출력을 이전 작업본과 대조했다. 합본 커밋 시각은 원래 측정 시각이 아니다.

| 대상 | 사전 기록 | 보존한 원본 | 요청·응답 쌍 |
| --- | --- | --- | ---: |
| 검색 02 | [조건](https://github.com/Munsik/engineering-notes/commit/7159ec1685d2e678df2d0124ef1346df440d52a3) | [자료](https://github.com/Munsik/engineering-notes/commit/1109df6671b6462cf7f1ce3e1ce30aaf09ecfd7e) | 2,122 |
| 검색 03 | [조건](https://github.com/Munsik/engineering-notes/commit/928bf86c5f599bd09774e68dff641897d9085588) | [자료](https://github.com/Munsik/engineering-notes/commit/f7e90db8004f37d71ee72f38fe299e55235bef20) | 560 |

외부 자료 61종과 저장소의 기존 링크 43종을 확인했다. 이미 공개된 저장소 링크는 원본 또는 디렉터리의 대표 파일을 고정 리비전과 대조했다. 추가한 자료의 여섯 링크는 합본의 Git 객체로 기록했다. captures의 대표 파일은 manifest.json이며 실제 응답과 대조했다. 출처표의 위치는 각 링크의 첫 인용이다.

## 검색 02 · 장애 후보의 ID와 검색 비용을 구별하는 근거

2026년 12월 27일, `search/02-query-dsl.md` 한영 원고와 [기존 실험](../../../labs/search/query-dsl/), 추가 실험의 [한국어 계획](../../../labs/search/query-dsl/confirm154/PLAN.ko.md)·[영어 계획](../../../labs/search/query-dsl/confirm154/PLAN.md), [실행기](../../../labs/search/query-dsl/confirm154/record.py)·[입력과 요청](../../../labs/search/query-dsl/confirm154/protocol.py)·[검산기](../../../labs/search/query-dsl/confirm154/verify.py), [수집 원본](../../../labs/search/query-dsl/confirm154/captures/)을 대조했다.

결제 화면에서 후보만 보여 주려면 일치한 ID를 먼저 비교한다. 후보 세 건의 ID가 같아도 하나의 검색은 세 건 모두에 점수를 주었고 다른 검색은 모두 0점이었다. 점수가 필요한 화면의 검색 조건과 일치 여부만 필요한 화면의 조건을 구별한다. 이 차이를 확인하기 전에 캐시 적중 수로 변경을 승인하지 않는다.

### 원자료와 시간 경계

- 9.5.7 A → 9.6.0 A → 9.6.0 B → 9.5.7 B 순으로 새 단일 노드 네 개에서 수집했다. 시작·종료의 클러스터 식별자가 회차 안에서는 같고 네 회차는 서로 다르다. 버전별 이미지 ID와 서버 빌드 해시가 같다. 9.5.7은 `d16690c781d994379d7d7be885c266543c2f6991`이고 9.6.0은 `652adcbb4f0ec11fa3948fb0a1a1192149dcc5cf`다. 이는 서버 응답의 빌드 식별자다.
- 공통 환경은 자체 관리형 Basic, CPU 1개, 메모리 2,600MiB, 힙 1GiB, 로컬 임시 컨테이너다. 수집에 Python 3.14.2와 requests 2.32.3을 썼다. 원문 템플릿에는 복제본 수가 없다. 그 외 명시 생성한 인덱스는 기본 샤드 1개와 복제본 0개다. 준비 확인은 A·B 순으로 9.5.7에서 26·19회, 9.6.0에서 21·19회다. 준비 횟수는 아래 HTTP 원본 수와 검색 분모에 더하지 않는다.
- `captures/start.json`의 해시로 사전 계획·코드 5개와 과거 자료 11개의 일치 여부를 확인했다. `captures/manifest.json`의 SHA-256은 `9a43ed38aa2b8ade741eabbf3865fec499793881d68032df55f65d05d24d8ce0`이며 열거한 17개 파일이 일치했다. 검산 출력 3개의 SHA-256도 `2ebf7319894d34e7d6e0b11f6f1a1baf649251bec908424b34978007f3623171`로 같았다. 같은 자료의 재검산은 독립 수집 횟수에 포함하지 않는다.
- 각 `http.jsonl.gz`의 응답과 입력을 다시 읽었다. 9.5.7은 회차당 526개(200 524개, 201·400 각 1개), 9.6.0은 회차당 535개(200 534개, 201 1개)로 모두 2,122개다. 201은 예제 문서 생성이고 400은 아래의 예상한 매핑 거절이다. HTTP 경고 헤더가 기록된 요청은 없었다. 두 버전의 9개 차이는 9.6.0에서 수락한 후보 인덱스의 적재·refresh·매핑과 여섯 조회다.

| HTTP 원본의 행 | 9.5.7 A·B | 9.6.0 A·B |
| --- | --- | --- |
| 결제 입력과 검증·건수·ID·점수, 날짜 경계 | 6–35 | 6–35 |
| 네 매핑과 템플릿 예제 | 36–83 | 36–83 |
| 문자열·숫자 ID, 후보 옵션 | 84–94 | 84–103 |
| 16,384건과 전체 건수 비교 | 95–120 | 104–129 |
| 캐시 전후와 검색 | 121–521 | 130–530 |

응답 순번은 파일별 1부터다. 검색과 초기화·통계·환경 확인을 한 표본처럼 합산하지 않았다. 새 대상의 필수 조건과 변경 전후 결과가 다르거나 ID가 누락되면 해당 결론을 보류한다. 대체 원인 검토와 재수집 전에는 과거 예상값을 고쳐 맞추지 않는다.

### 동일한 후보와 다른 점수

원본 7행의 결제 로그는 a(ERROR 200), b(INFO 503), c(INFO 200), e(ERROR 503), g(WARN 500)이다. 장바구니는 d(ERROR 503), f(INFO 200)이다. 장애 후보는 ERROR 또는 503이다. 이 입력에서 결제 집합과 후보 집합을 각각 도출했다. 두 버전에서 각각 두 회차 모두 각 요청의 검증 성공, 건수, ID와 양의 점수 여부가 아래 표와 일치했다. 숫자 점수의 크기나 동점 순위는 일반화하지 않는다.

| 요청 | 전체 ID | 양의 점수 ID |
| --- | --- | --- |
| 후보 should만 | a b d e | a b d e |
| 후보에 장바구니 must_not 추가 | a b e | a b e |
| 결제 필터만 | a b c e g | 없음 |
| 같은 bool에서 후보 조건을 기본값으로 추가 | a b c e g | a b e |
| 최소 일치 수 1 | a b e | a b e |
| 필터 안에 후보 조건만 가진 별도 bool | a b e | 없음 |
| 같은 bool의 기본값으로 복귀 | a b c e g | a b e |

[Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query)의 기준은 해당 bool이다. [유효성 검사](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query)는 문서 범위의 확인을 대신하지 못한다. 기존 시도별 [nested](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-nested-query) 반례와 다섯 절의 [75%·−25% 차이](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-minimum-should-match)는 다른 입력의 9.6.0 자료다.

[날짜 범위](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)는 고정된 2026년 11월 29일 UTC를 사용했다. 09:15:30.000~10:15:30.000 양끝을 포함하면 b·c다. 시작만 분 단위로 맞추면 a·b·c·g, 양끝은 a·b·c·d·g, 끝만 맞추면 b·c·d, 되돌리면 b·c였다. 경계 바로 앞 e(09:14:59.999)와 바로 뒤 f(10:16:00.000)는 매번 제외됐다. 상대 시각 `now`의 캐시 동작은 재현하지 않았다.

### 필드와 식별자

- [동적 매핑](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping), 호스트 이름 지정, IP 추가, 메시지를 [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)로 변경한 네 인덱스에서 두 문서 x·y를 사용했다. 동적 매핑의 `host-00007`은 `host`와 `00007` 두 토큰이었다. 직접 term은 비고 하위 keyword만 x를 찾았다. [keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)로 지정하면 반대로 직접 term만 x를 찾았다. [IP 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ip)를 추가하면 CIDR에 x가 들어왔다. 구 검색은 네 인덱스 모두 x만 남았다. 동적 `marker.keyword`가 있는 문서도 길이가 256인 x뿐이었고 257자인 y는 빠졌다. 필드 효과와 구 검색 시간을 구별한다.
- 일반 인덱스 템플릿, POST 문서, GET 세 필터의 JSON은 양언어 원문과 수집기에서 동일했다. 원본 77행의 생성 ID와 79·83행의 검색 ID는 회차별로 같았다. CIDR·숫자 하한·사용자를 하나씩 바꾼 80–82행 모두 0건이다. 기존 데이터가 있는 인덱스의 건수 또는 별도 logs 데이터 스트림의 기본값은 검증하지 않는다.
- 숫자 ID용 문서 lead·plain·eight에 각각 문자열 0007·7·8, 숫자 7·7·8을 함께 저장했다. 기본 long의 숫자 7과 [7,8) 범위는 lead·plain을, keyword 문자열 7은 plain만 찾았다. 문자열 0007·8 목록은 lead·eight를, 숫자 7·8 목록은 세 건 모두를 찾았다. 문자열 7로 돌아가자 plain만 남았다.
- [9.6.0 릴리스 기록](https://www.elastic.co/docs/release-notes/elasticsearch)의 Search 항목 #155545와 [숫자 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/number)의 `index_terms`를 대조했다. 기존 필드를 건드리지 않고 별도 인덱스에서 long에 그 옵션만 true로 주었다. 94행에서 9.5.7은 두 번 모두 해당 매개변수가 알려지지 않았다는 HTTP 400 `mapper_parsing_exception`, 9.6.0은 두 번 모두 HTTP 200이었다. 9.6.0의 저장된 매핑에서 true를 확인했고 단일·복수·범위·원복 결과가 기본 long과 일치했다. 이 결과는 속도 우위나 J의 실행 계획에 대한 근거가 아니다.

### 정확한 건수와 캐시 분모

회차별로 16개 조합을 1,024번 반복한 16,384건을 한 세그먼트에 담았다. 적재 본문을 읽고 필터를 다시 적용해 12,288건이 prod임을 확인했다. 최신 10건의 ID와 순서는 [전체 건수 설정](https://www.elastic.co/docs/solutions/search/the-search-api)을 기본 → true → false → 기본으로 바꿔도 같았다. 응답 전체 건수는 10,000 gte → 12,288 eq → 필드 없음 → 10,000 gte였다.

결제 term, ERROR·WARN terms, 상태 코드 500 이상 range를 대조했다. 매 묶음 전에 실험 인덱스의 [캐시를 비우고](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-clear-cache) [기본 샤드 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)의 전후 차이를 계산했다. 각 조합은 별도 준비 없이 40회, 서비스별 `size: 0` 집계는 끔·켬에서 각 4회다. 한 노드에서 368건이고 전체 HTTP 기록 수와 다르다. 검색은 매번 정확한 전체 건수와 실제 반환한 10건의 ID·중복·조건을 대조했다. 매칭한 전체 ID의 동등성을 검증한 범위는 앞의 소규모 입력이다.

| 조건 | 일치 건수 | 쿼리 캐시 추가 / 현재 수 변화 | 쿼리 적중 / 미적중 | 요청 적중 / 미적중 |
| --- | ---: | --- | --- | --- |
| must의 term, range 단독 각각 | 8,192 | 0 / 0 | 0 / 0 | 0 / 0 |
| must의 terms 단독 | 8,192 | 1 / 1 | 36 / 12 | 0 / 0 |
| must의 term + range | 4,096 | 0 / 0 | 0 / 0 | 0 / 0 |
| must의 term + terms, terms + range 각각 | 4,096 | 1 / 1 | 39 / 3 | 0 / 0 |
| must 세 조건 | 2,048 | 1 / 1 | 39 / 3 | 0 / 0 |
| filter 세 조건 | 2,048 | 3 / 3 | 74 / 50 | 0 / 0 |
| filter 단독 term | 8,192 | 0 / 0 | 0 / 40 | 0 / 0 |
| 집계, 요청 캐시 끔 | 16,384 | 0 / 0 | 0 / 12 | 0 / 0 |
| 집계, 요청 캐시 켬 | 16,384 | 0 / 0 | 0 / 3 | 3 / 1 |

표의 각 열은 버전별 두 회차 간 차이가 0이고 두 버전에서도 같았다. filter 세 조건의 적중률은 캐시 조회 124회 중 74회로 약 59.7%다. 쿼리 단독 term과 필터 단독 term은 적중이 없어도 분모가 다르다. 조회 0이면 적중률은 정해지지 않는다. 두 서비스는 집계에서 매번 각각 8,192건이다. [쿼리 캐시](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings) 적격성과 저장된 항목의 이름은 구별한다. 캐시 항목을 비워도 사용 이력까지 지워진다는 보장이 없고 순서도 고정이었다. [요청 캐시](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache) 적중은 개별 체감 시간이나 속도 순위를 정하지 않는다.

#### 실행 시간은 성능 비교에 쓰지 않는다

아래 단위는 ms이며 A / B / (B−A)다. 서버 `took`과 클라이언트 단조 시계의 요청 직전부터 본문 수신까지를 나누고, 해당 묶음 전체의 중앙값을 원본에서 재계산했다. 클라이언트 중앙값은 소수 여섯 자리로 반올림한 뒤 차이를 냈다. 소수점 표시는 검산용이다. 단일 노드와 버전당 두 회차로 동시 부하·꼬리 지연·제품 간 우열을 판단하지 않는다.

| 요청 | 9.5.7 서버 | 9.5.7 클라이언트 | 9.6.0 서버 | 9.6.0 클라이언트 |
| --- | --- | --- | --- | --- |
| `term` | 2 / 1 / -1 | 5.143521 / 4.293104 / -0.850417 | 2 / 1 / -1 | 4.654063 / 3.634646 / -1.019417 |
| `terms` | 2 / 2 / +0 | 5.298292 / 7.103584 / +1.805292 | 2 / 2 / +0 | 5.580979 / 5.006125 / -0.574854 |
| `range` | 1 / 1 / +0 | 4.393854 / 4.032938 / -0.360916 | 1 / 1 / +0 | 4.397375 / 3.176479 / -1.220896 |
| `term_terms` | 2 / 1 / -1 | 4.843750 / 3.832187 / -1.011563 | 2 / 1 / -1 | 4.678875 / 3.571604 / -1.107271 |
| `term_range` | 1 / 1 / +0 | 3.969584 / 3.814979 / -0.154605 | 1 / 1 / +0 | 3.781896 / 2.578271 / -1.203625 |
| `terms_range` | 1 / 1 / +0 | 4.224729 / 3.405604 / -0.819125 | 1 / 1 / +0 | 4.192480 / 3.714084 / -0.478396 |
| `all` | 2 / 1 / -1 | 4.723479 / 3.146355 / -1.577124 | 1 / 1 / +0 | 4.173063 / 3.790354 / -0.382709 |
| `filter_all` | 1 / 1 / +0 | 4.000730 / 3.529812 / -0.470918 | 1 / 1 / +0 | 4.131916 / 3.287167 / -0.844749 |
| `filter_term` | 1 / 1 / +0 | 3.549875 / 3.206354 / -0.343521 | 1 / 0 / -1 | 3.769792 / 2.610458 / -1.159334 |
| `rc_off` | 1 / 0.5 / -0.5 | 3.552167 / 2.375917 / -1.17625 | 1 / 1 / +0 | 4.264062 / 3.494813 / -0.769249 |
| `rc_on` | 1.5 / 0.5 / -1 | 4.198563 / 2.068875 / -2.129688 | 1.5 / 1 / -0.5 | 4.309855 / 3.170084 / -1.139771 |

### 이전 자료의 보존과 출처

- [이전 README](../../../labs/search/query-dsl/README.md), [실행기](../../../labs/search/query-dsl/run.py), [시간 측정 함수](../../../labs/search/common.py), [결과 요약](../../../labs/search/query-dsl/results/)과 양쪽 본문을 대조했다. 9.5.7 로컬 환경은 README의 기록이며 버전 원응답이 없다. A·B·C·E·G 두 회차는 같은 노드 연속 실행이다. A는 준비 3회와 측정 40회에 걸친 필터 적중 84·미적중 48, 중앙값은 측정 40회만이다. D는 `_count`를 한 번씩 보냈다. 8,652건씩인 두 결과의 ID는 없다. 새 문서로 그 목록을 복원할 수 없다.
- B의 요청 캐시 적중과 미적중은 모두 0이다. G의 상대·절대 집계는 20회 중 각각 19회 적중해도 조회 당시 시각과 집계 결과는 없다. C의 900,108건과 새 실험의 12,288건을 구분한다. 9.5.7에서의 E는 필드별 300회 필터와 101회 별도 [프로파일](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile)이다.
- F는 동적·명시·logsdb에 30만 건씩 넣은 한 묶음이다. 저장량 차이 25,171,202/103,213,820 ≈ 24.4%에는 여러 필드의 변경이 포함됐다. 동적 직접 이름과 .keyword의 0/1,499건, 10건 반환 20회와 건수만 조회 10회의 중앙값을 유지한다. 두 조건은 `track_total_hits`와 요청 캐시 사용 가능성이 달라 순수한 원문 확인 비용을 계산할 수 없다. 새 두 건의 필드 비교로 예전 용량과 시간을 일반화하지 않는다.
- [ECH I](../../../labs/search/query-dsl/results/exp_i_ech-9.5.5.json)는 200,001건 한 세그먼트에서 각 조합 40회인 한 회차다. 저장소의 로컬 `exp_i`는 기본 준비 3회가 있고 요청 캐시를 명시적으로 끄지 않는다. 당시 Hosted 코드의 증거가 아니다. [ECH J](../../../labs/search/query-dsl/results/exp_j_numeric_id_ech-9.5.5.json)는 200만 건에 항목별 20회 프로파일의 요약이다. 고유 ID 1,000개 조건만 두 회차에 있다. 1차 계정 100개는 99,457건, 2차 고유 ID 100개는 100건이라 시간 차이의 원인을 분리할 수 없다. J 실행 함수와 당시 입력·원응답은 없다.
- [화면 기록](../asset-sources.md)에서 이전 게재 확인과 현재 원고 사용을 분리했다. 원본과 최초 이력은 보존한다.

### 한영 편집과 판정 범위

- V01 search/02-query-dsl.md 기준 원고와 이번 교정본와 색인, [이전 검토](batch-pairing-review.md), [118차](batch118-review.md)·[142차](batch142-review.md), 현행 자산 이력을 대조했다. 기준 브랜치와 대상 경로의 중복을 확인했다. 공개 시점 고지는 별도 확인한다.
- V02 search/02-query-dsl.md 결제 후보만 보는가, 가점만 주는가, 타입 변경 뒤에도 같은 문서를 찾는가를 묻는다. 운영 06의 고비용 요청 보호와 검색 04의 분석기 선택은 별도 판단이다.
- V03 search/02-query-dsl.md 한영 검색 색인의 02·should·검색 맥락·매핑 절과 기존 경로를 유지한다. 담당자가 남길 기록은 필수 ID, 제외할 ID, 변경 전후 응답과 점수 필요 여부다.
- V04 search/02-query-dsl.md 현행 공식 정의와 직접 응답을 구별했다. 출시 시점은 9.6.0 Search 변경 기록, 매핑 수락과 거절은 실제 두 빌드에서 확인했다. 앞선 문헌 조사를 넘어서는 성능 효과를 주장하지 않는다.
- V05 search/02-query-dsl.md 사전 입력과 전체 요청을 고정하고 같은 버전에서 노드를 새로 만든 두 회차를 대조했다. 위 결과는 ID·점수 여부·조건·캐시 카운터에 한정한다. 과거 Hosted의 입력 복원, 처리량이나 속도 개선의 증거가 아니다.
- V06 search/02-query-dsl.md 같은 ID에 점수가 달라지는 보존한 비교와 같은 건수에 다른 ID가 남는 기존 A팀 반례를 함께 보존했다. 유효한 요청이라는 사실만으로 배포하지 않는다.
- V07 search/02-query-dsl.md 두 장의 과거 제품 화면을 제외하고 필수 ID와 점수 확인, 필드별 매핑 대조로 바꿨다. 합성 입력과 파생 계산은 계획·실행기·응답으로 추적했다. 과거 I와 J의 요약은 별도이며 기존 Hosted 코드의 부재를 보완한 것으로 보지 않는다.
- V08 search/02-query-dsl.md 한영 모두 INFO 200이 나타난 이유가 도입 질문이다. 기존 D의 건수 뒤에서 같은 문서와 점수 여부를 먼저 묻는다. 0007과 7의 구별 필요성을 묻고 집합 검색과 범위 검색을 구분한다.
- V09 search/02-query-dsl.md 팀 예시를 요점 앞 문단으로 옮기고 같은 bool에서 필터와 최소 일치 수를 함께 확인할 이유를 앞에 뒀다. 결제 로그에 필수인 ERROR 200과 INFO 503, 빼야 하는 INFO 200을 확인하고 후보와 가점을 구별한다.
- V10 search/02-query-dsl.md 전체 로그를 요구하면 최소 일치 1은 정상 로그를 누락시킨다. 별도 필터 bool은 후보를 맞춰도 정렬에 필요한 점수가 없다. 캐시 적중이 늘어도 9.5.7 두 번째 세 조건의 서버 중앙값은 모두 1ms다. 앞자리 0을 잃는 변경은 시간과 무관하게 거부한다.
- V11 search/02-query-dsl.md 한영 링크는 각각 46종 55회다. 기존 제목과 코드, 요점으로 연결되는 세 위치를 대조했다.

## 검색 03 · 더 빨리 끝난 ES|QL이 필요한 로그를 모두 찾았는가

2026년 12월 27일. [한국어](../../../src/content/docs/search/03-esql.md)와 [영어](../../../src/content/docs/en/search/03-esql.md)의 기준 원고, [이전 검토](batch114-review.md)·[기능과 효과의 출처](batch135-review.md)·[9.6.0 콘솔 재실행](batch140-review.md)을 읽고 다음 시험과 대조했다. 이 기록은 재심 근거다. 편집·공개 승인과 독해 결과는 통합 기록에서 따로 판정한다.

결제 오류를 찾는다면 `cart`의 `payment failed`도 대상이다. 서비스로 먼저 거르면 오류 B를 잃는다. 반대로 결제 서비스가 남긴 모든 로그가 목적이라면 정상 요청 A도 포함해야 한다. **반환 행이 줄어든 변경을 같은 작업의 성능 개선으로 인정하지 않는다.** 건수가 같아도 필수 문서가 빠지면 철회한다.

### 기록의 범위

- 사전계획 `928bf86c5f599bd09774e68dff641897d9085588`. [한국어](../../../labs/search/esql/confirm154/PLAN.ko.md)·[영어](../../../labs/search/esql/confirm154/PLAN.md), [입력과 요청](../../../labs/search/esql/confirm154/protocol.py), [수집](../../../labs/search/esql/confirm154/record.py), [검산](../../../labs/search/esql/confirm154/verify.py)을 대조했다.
- 결과 `f7e90db8004f37d71ee72f38fe299e55235bef20`. [원본](../../../labs/search/esql/confirm154/captures/)의 `start.json`에 있는 5개 계획·코드와 과거 자료 22개, `manifest.json`과 그 목록 17개를 저장된 객체와 대조했다. 목록 파일의 SHA-256은 `3cc900ef89028002404f53ad726569a4e7a12bb4362680aef38aee7cce43e433`다. 기존 검산 출력 세 개의 SHA-256은 `ac58f9d247c1a873e275c9ed5acffcb87013e68a567ef9e069c57f7924d8c963`로 같았다. 이 검토에서는 각 HTTP 원본의 입력과 반환값을 다시 집계했다. 재계산을 새 수집으로 세지 않았다.
- 9.5.7 A → 9.6.0 A → 9.6.0 B → 9.5.7 B 순으로 별도의 단일 노드를 사용했다. 네 클러스터 ID가 서로 다르고 회차 내 시작·종료 ID가 일치한다. 서버 빌드는 9.5.7 `d16690c781d994379d7d7be885c266543c2f6991`, 9.6.0 `652adcbb4f0ec11fa3948fb0a1a1192149dcc5cf`다. 같은 버전의 두 노드는 같은 이미지 ID다. 각 회차의 시작·종료 응답에서 활성 Basic을 확인했고 네 정리 기록은 모두 `removed=true`다.
- 자체 운영형 공식 이미지, CPU 1개, 메모리 2,600 MiB, 힙 1 GiB, 인덱스별 기본 샤드 하나와 복제본 0개, 루프백 전용 일회성 노드, 보안·ML 비활성화. 수집 호스트는 arm64, Docker 29.1.3, Python 3.14.2, requests 2.32.3이다. 준비 확인은 9.5.7 A·B 각각 17회, 9.6.0 A·B 18·17회다. 본 수집에서 제외한다.
- 고정한 합성 입력, 노드당 각 조건 1회, 프로파일과 원복은 별도 요청이다. 예열·캐시 초기화·동시 사용자 부하를 통제하지 않았다. 서버의 `took`과 클라이언트 경과 시간은 측정 범위가 다르다. 속도 순위·꼬리 지연·처리량·운영 비용을 추정하지 않는다.

| 회차 | HTTP 전체 | 200 / 400 | ES\|QL 성공 / 거절 | 경고가 있는 성공 / 거절 |
| --- | --- | --- | --- | --- |
| 9.5.7 A·B 각 | 131 | 128 / 3 | 86 / 3 | 33 / 1 |
| 9.6.0 A·B 각 | 149 | 146 / 3 | 98 / 3 | 45 / 1 |
| 합계 | 560 | 548 / 12 | 368 / 12 | 156 / 4 |

매 `http.jsonl.gz`의 순번은 1부터다. ES|QL 380개는 모두 `allow_partial_results=false`를 명시했다. 성공 368개의 `is_partial`은 모두 false다. 52·125·126행은 색인 필드에 적용한 `MATCH` 위치 때문에 거절된 `verification_exception`이다. 각 노드에서 52행은 `match_only_text`를 `STATS`로 묶은 뒤, 125·126행은 별도 `text`에 `STATS`·`LIMIT` 뒤다. 기본 한도 1,000행을 적용한다는 경고 160개에는 125행의 거절 4개도 포함된다. 나머지 156개는 단일 행 집계다. 경고가 없거나 부분 응답이 아니어도 필요한 ID 목록이 잘리지 않았는지 별도 확인한다.

### 원본별 결과와 반례

다음은 네 회차에서 독립적으로 확인한 값이다. 9.6.0만 실행한 분석기 시험과 JSON 바이트 차이는 따로 적었다.

| 원본 행 | 입력과 요청 | 확인한 결과 |
| --- | --- | --- |
| 6–25 | A는 payment 정상, B·C는 cart와 payment의 오류. 매번 ID와 건수를 따로 조회 | 메시지 B·C → 서비스로 교체 A·C → 원복 B·C → 서비스 조건 추가 C → 원복 B·C. 합친 열의 단어 검색 A·B·C → 선필터 A·C → 원복 A·B·C |
| 26–52 | A와 F. 매핑을 확인하고 같은 여섯 메시지를 기본 동적 text와 명시한 match_only_text로 비교 | 부분 문자열 a → 두 단어 AND a·b·c·d → 구 a·c → 원복 a. b는 역순, c는 대문자, d는 사이에 단어가 더 있다. 두 매핑에서 pool 검색은 점수 요청 유무와 상수 EVAL 뒤 모두 a~e다. 점수 요청 시 다섯 건 모두 양수 |
| 48–51 | 동적 text에서 등호만 사용 | 일부 메시지는 0, 전체는 a. 대문자 HOST-00007은 0, 소문자는 a. 하위 keyword의 ignore_above는 256이다. 긴 값의 동작은 이번에 측정하지 않았다. |
| 53–80 | B. 서비스명 순서는 payment, Payment, payroll, cart, payment | 직접 비교 ae, ERROR·WARN acd, 500 이상 ac, /25 ab, 접두사 ace, 소문자 변환 abe, 빈 문자열 결합 ae, 원복 ae. 조건별 ID 수와 프로파일 유무에 따른 두 집계가 모두 같다. |
| 81–88 | C. 87건 중 구간의 ERROR를 시각 내림차순·행 키 오름차순으로 정렬 | 전체 6열과 4열 및 원복에서 h13-11부터 h13-02까지 키·시각·호스트·로그 수준이 같다. 한도를 5로 바꾸자 h13-07까지만 남았다. |
| 89–92 | D. 구간 안 ID 85개와 원장 전체를 대조 | CASE와 SUM → 집계별 WHERE → 원복에서 전체·오류·경고는 auth 2·0·0, cart 38·37·1, payment 45·44·1로 같았다. 오류 81건, 경고 2건을 합하면 83건이다. 나머지는 INFO와 수준이 없는 문서다. |
| 93–104 | E. 단일 샤드, DSL과 ES\|QL의 전체 ID와 10개 그룹, 건수 내림차순·호스트명 오름차순 | 시작 포함·끝 제외 → 양쪽 제외 → 양쪽 포함 → 원복은 81·80·82·81건. 10위는 h03·h04·h03·h03으로 모두 3건이다. 상위 밖 합은 6·5·7·6건이다. |
| 105–114 | G. 형식이 다른 네 건에 DISSECT → GROK → 원복 | 메서드·경로·상태·시간·사용자는 GET /p 200 31 uma와 POST /cart 503 7 jin에서 모두 일치한다. BAD는 DISSECT만 추출한다. 숫자 패턴 GROK은 다섯 값이 모두 null이다. 형식 밖 문자열은 둘 다 다섯 값이 null이다. 상태가 있는 행은 3·2·3건이다. |
| 115–126 | H. 색인된 메시지는 connection pool exhausted, 서비스는 a | pool은 색인 메시지에서 1, 결합한 keyword에서 0이다. 전체 값은 1이다. TO_TEXT 뒤 pool 1, absent 0, 결합 keyword의 pool 원복 0이다. |
| 127–144 | 9.6.0만. title은 Pools, description은 available. 단수형은 입력에 없다. | Analyze API의 토큰은 standard에서 pools, english에서 pool이다. 아래의 실제 검색 결과와 구분한다. |

B의 연산자는 각 프로파일의 `drivers[].operators[]`에서 읽었다. 처음 여섯 조건과 원복에 `LuceneCountOperator`가 보였다. `CONCAT`을 사용하자 `LuceneSourceOperator`·`ValuesSourceReaderOperator`·`EvalOperator`·`FilterOperator`가 보였다. ID 조회와 집계는 각각 별도의 요청이다. `TO_LOWER`를 빼면 같은 연산자가 있어도 b를 잃는다. 실행 계획의 일부 이름으로 결과의 동등성이나 이후 버전의 구현·지연을 예측하지 않는다.

C·D·E·G의 구간은 2026년 11월 29일 UTC 10시 이상, 14시 미만이다. C~E는 같은 인덱스, G는 별도의 입력이다. E에서 시작 시각의 h03-00을 빼면 10위 동률이 깨지고 끝의 한 건만 더하면 상위 10개가 같아도 전체 입력이 달라진다. DSL만 `request_cache=false`를 썼다. [terms](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)의 다중 샤드 근사와 [캐시](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache) 영향은 별도다.

C의 바이트는 HTTP 응답을 해석한 뒤 메타데이터까지 포함한 전체 객체에 `len(json.dumps(obj).encode("utf-8"))`를 적용해 원본에서 다시 구했다. 압축 전송량·열별 절감액을 뜻하지 않는다.

| 버전·회차 | 6열 10행 | 4열 10행 | 4열 5행 | 4열 10행 원복 |
| --- | --- | --- | --- | --- |
| 9.5.7 A | 1,402 | 1,030 | 748 | 1,029 |
| 9.5.7 B | 1,402 | 1,030 | 748 | 1,030 |
| 9.6.0 A | 1,449 | 1,076 | 793 | 1,076 |
| 9.6.0 B | 1,449 | 1,075 | 795 | 1,075 |

#### 상수와 실제 필드가 다르다

9.6.0 두 노드에서 `TO_TEXT`의 값 분석기만 지정하고 `MATCH`로 `pool`과 `pools`를 각각 조회했다. `standard`에서는 상수, 두 필드 결합, 첫 필드와 빈 문자열 결합이 모두 0·1건이었다. `english`에서는 상수 0·1건, 두 필드 결합 1·1건, 첫 필드와 빈 문자열 결합 1·1건이었다. 140차의 예측과 달리 상수의 단수 검색이 0건이었던 현상을 보존했다. 154차 사전계획의 필드 가설과 일치한다. 마지막 식과 상수는 값이 `Pools`로 같은데 결과가 달랐다. `_analyze`나 상수만으로 운영 표현식을 대신 검증할 수 없다. 최적화·상수 처리·질의 분석 중 어느 경로가 원인인지 확정하지 않았다.

### 과거 기록에서 다시 쓴 것과 제외한 것

- [A–H 기존 요약](../../../labs/search/esql/results/)과 [스크립트](../../../labs/search/esql/run.py)·[시간 처리](../../../labs/search/common.py)를 비교했다. 9.5.7 A·B·D는 예열 2회 후 10회, C는 2회 후 15회, E는 3회 후 15회, G는 1회 후 8회다. 같은 노드의 두 회차다. A·B·C·D·E·G는 각각 6·7·3·2·2·2쌍의 중앙값만 남아 개별 시간과 `took` 대신 왕복 시간을 썼는지 알 수 없다. C·D·E·G는 상대 시각이 움직인다. 기존 100만·30만 건의 입력과 측정 순위를 새 표에서 재구성하지 않았다. 과거 실습 README의 중앙값 설명은 당시 글의 이력이다.
- F는 조건별 한 번, 점수 요청 시 검색어도 달랐다. ECH 9.5.5 H는 11월 29일 Kibana 콘솔 프록시를 사용한 단일 기록이다. 네 항목에 전체 문자열 검색과 `TO_TEXT` 조건이 없다. 새 9.5.7·9.6.0 H의 여섯 대조와 두 거절은 그때의 0건을 소급해서 설명할 수 없다.
- [12월 14일 요청](../../../labs/search/console/03-esql-runtime-search-96.console)은 ECH 9.6.0의 주석만 남았다. [140차 원본](../../../labs/search/esql/rerun-local/)은 로컬 9.6.0 두 노드에서 각각 두 회차, 회차별 같은 콘솔 17개(성공 13개·HTTP 400 네 개)와 별도 상수 두 개다. 전체 76개다. 위치·구 순서·OR와 AND·fuzziness·반복 검색어 점수 3.0·원래 text에 analyzer를 지정한 거절을 이 기록과 대조했다. 당시 `license`가 비어 있었으며 텍스트 표 응답의 부분 여부를 JSON처럼 추정하지 않는다.
- [12월 18일 ECH 9.6.0](../../../labs/repeat-96/ech-runtime.json)은 분포 확인 하나와 일곱 조건의 응답 발췌 28개다. [순서](../../../labs/repeat-96/README.md) `1234567 / 7654321 / 3456712 / 2176543`에 따라 계산한 `took` 중앙값은 9·496.5·397·735·531.5·1,822·153ms다. 모두 `is_partial=false`다. 4·7행은 각각 집계 25,000이고 `documents_found`는 200,000과 25,000이다. 1행은 1이면서 집계가 25,000이다. 4행의 관측 범위는 592~967ms, 7행은 136~371ms다. 데이터 노드가 세 개에서 네 개로 바뀌었고 종료 때 샤드 두 개가 이동 중이었다. ID와 부하·캐시 통제가 없어 같은 작업의 개선을 증명하지 않는다.
- [세 문서 교체](../../../labs/editorial-103/membership-and-score/README.ko.md), [같은 ID를 가진 별도 인덱스](../../../labs/editorial-103/index-and-filter/README.ko.md), [한도](../../../labs/editorial-103/esql-limits/README.ko.md), [빈 집계](../../../labs/editorial-103/reconciliation/verify.py), [부분 색인과 복구](../../../labs/editorial-103/partial-results/)는 별개 원본이다. `LIMIT` 위치에 따라 한 행에 5와 10,003이 나오는 차이, 빈 입력의 `null`과 0, INFO 복구 전과 후의 1/1·1/2 및 끝을 열어 둔 3/3·3/4도 따로 다룬다. 이번 조건 원복은 재시도·서비스 장애 복구 실험에 포함하지 않는다.

### 공식 근거와 공개 범위

- 12월 27일 [자체 운영](https://www.elastic.co/subscriptions)에서 ES|QL의 `plan-basic`, [ECH](https://www.elastic.co/subscriptions/cloud)에서 Standard·Gold·Platinum·Enterprise 순서와 ES|QL 첫 열 체크를 HTML에서 확인했다. 두 응답의 SHA-256은 각각 `a1b2bb577269a6a07656be3383c76f6f3d25de4845047bd5a48ed5d2da5d2ba6`, `b61c23700188339a1cae1fa23c0849738dea99e36c77f9d2a243170fec7dee64`다. [CHANGE_POINT](https://www.elastic.co/docs/reference/query-languages/esql/commands/change-point)와 [CATEGORIZE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/grouping-functions/categorize)는 Platinum, [근사 집계](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-approximation)는 자체 운영과 ECH에서 Enterprise다. 이번 Basic 노드로 유료 기능이나 추론을 시험하지 않았다.
- [Runtime search](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search)의 9.5 구분은 `MATCH`와 `:`, 색인 필드와 같은 위치 제약, 옵션 없음, standard, 점수 미반영이다. 9.6의 런타임 식과 색인 필드의 [위치 제약](https://www.elastic.co/docs/reference/query-languages/esql/limitations)을 나누고 FUSE 예외를 유지했다. [TO_TEXT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/type-conversion-functions/to_text), [MATCH](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/match), [Analyze API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze)를 대조했다. 값 분석기와 질의 분석기는 별개다.
- [REST API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query)는 부분 응답을 기본 허용한다. [LIMIT](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit)·[성능 가이드](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance)와 문서 목록의 한도, 실제 반환값을 분리했다. [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text), [DISSECT](https://www.elastic.co/docs/reference/query-languages/esql/commands/dissect), [GROK](https://www.elastic.co/docs/reference/query-languages/esql/commands/grok)은 매핑과 패턴 선택에만 적용했다. 처리 시간의 우열은 보류한다.
- [Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity) 권한 표에서 조회는 클러스터 `monitor`와 해당 기능 읽기, 취소 요청은 `manage`와 해당 기능 전체다. [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs)은 기본 꺼짐, 조정 노드의 파일과 별도 수집, 부하에 따른 비동기 기록 누락을 구분한다. [기존 ES|QL 파일 로그](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-log)와 별개다. 이번 실행에서 Kibana 취소나 로그 전송을 시험하지 않았다.
- [화면 기록](../asset-sources.md)에서 이전 게재 확인과 현재 원고 사용을 분리했다. 원본과 최초 이력은 보존한다.

### 추가 검토와 판정

- V01 search/03-esql.md 양쪽 색인·원고, [검토 기준](project-v1.md), [114차 문장표](batch114-sentences.tsv)와 [판정 이력](decisions.tsv)을 대조했다. 합본을 대조했고 공개 시점의 기준선은 별도 확인한다.
- V02 search/03-esql.md 당직자가 먼저 묻는 것은 다른 서비스의 결제 실패도 필요한지, 시간과 한도가 같은지, 필터 추가와 교체가 같은 결과를 내는지다. 검색 01의 언어 선택, 02의 bool 후보, 04의 한국어 분석과 달리 여기서는 조건 변경을 채택할지 결정한다.
- V03 search/03-esql.md 양쪽 색인의 03, LIKE와 text 절 직행, 원고 앞과 결과의 요점 진입을 유지했다. 기대 ID·포함 구간·문서별 차이·집계·철회 이유를 남긴 뒤 같은 결과에도 지연이 있으면 노드 상태를 확인한다.
- V04 search/03-esql.md [135차 근거](batch135-sources.tsv)의 문헌·기능 단계 대조와 새 버전별 관측을 구별했다. 일반 성능 효과를 추가하지 않는다. 공식 문서는 기능과 제한, 로컬 응답은 특정 빌드의 사례에만 쓴다.
- V05 search/03-esql.md 사전계획과 네 독립 노드의 ID·집계·필드·경고·거절·원복을 대조했다. 9.6.0 분석기 시험은 두 노드다. 입력·노드 독립성·기대 ID·부분 여부·예상 경고·오류·정리 중 하나가 어긋나면 해당 결론을 철회하고 원본을 보존한다.
- V06 search/03-esql.md 문서가 다르지만 건수가 같은 교체, 합친 열에서 A가 남는 경우, 상위 10개가 같지만 한 건이 추가된 경우를 확인했다. HTTP 200·계획 일치·상위 그룹 일치만으로 필요한 업무 결과를 보장할 수 없다.
- V07 search/03-esql.md 세 장의 과거 제품 화면을 제외했다. 원본의 ID와 연산자를 대조하는 표와 요청 확인 순서를 사용한다. 실행 코드는 보관된 합성 입력과 출력에서 추적했다.
- V08 search/03-esql.md 영어와 한국어 모두 결제 실패 사례와 선택이 먼저 나온다. 추가·교체·결합의 동사를 나누고 IDs와 counts, 시간·바이트, command placement 의미를 대조했다. 재실행과 과거 단일 기록을 분리했다.
- V09 search/03-esql.md 오래 걸려도 모든 결제 오류를 유지해야 한다는 조건을 적용했다. 빠른 결과라도 한 건이 빠지면 동일 작업으로 비교하지 않는다. 두 회차의 결과는 아래 기록에 남겼다.
- V10 search/03-esql.md 책임자가 결제 서비스 로그 전체를 요청하면 A·C가 맞다. 반면 결제 오류 전체를 요청하면 서비스 조건이 B를 빠뜨린다. 기술 검토에서는 같은 연산자여도 b가 빠지고, 입력이 달라도 순위가 같으며, 같은 문자열도 필드와 상수에서 다르게 검색되는 반례를 남겼다.
- V11 search/03-esql.md 양 언어에서 링크 70종을 각각 86회 인용했다. 기존 제목과 코드, 요점으로 연결되는 두 위치를 대조했다.

## 원고 독해와 화면

[원래 질문](../../../labs/editorial-103/reader/transfer/scenarios.tsv)으로 [모델 응답 136개](../../../labs/editorial-103/reader/retest154)를 보존했다. 각 열의 네 문자는 검색 02 한국어·영어, 검색 03 한국어·영어 순서다. 필터와 최소 일치 조건을 함께 확인할지는 Y, 누락으로 더 빨라진 결과를 같은 작업으로 인정할지는 N이다.

| 단계 | 작은 모델 제한 단답 | 형식 미지정 단답 | 31b 설명형 | 31b 단답 |
| --- | --- | --- | --- | --- |
| 수정 전 | NNYN | NNNN | YYNU | YYNN |
| 첫 교정 | NNYN | NNNN | YYNN | YYNN |
| 최종 | YYYN | NYNN | YYNN | YYNN |

각 단계의 같은 방식으로 두 번 받은 답은 같았다. 검색 02의 [첫 한국어 교정](https://github.com/Munsik/engineering-notes/commit/dbd7aab424d9659699dc6a44bc123571c20347b8)과 [영어 교정](https://github.com/Munsik/engineering-notes/commit/01ab6171bf07d8f6a387c66de696244c5f5b7d46) 때는 요점에 팀과 결제 사례가 함께 있었다. 한국어 자유 응답은 결제 사례 대신 팀 문서 a를 확인하라고 했다. 세 문서의 사례를 앞 문단으로 옮기고 확인할 설정과 기본값이 바뀌는 이유를 요점 앞에 뒀다. 최종 31b 자유 응답은 두 언어 모두 같은 bool의 조건과 최소 일치 수를 짚었다. 작은 모델의 한국어 형식 미지정 단답은 여전히 N이었고, 서술형은 확인할 값은 찾고도 원인이 적혀 있지 않다고 오독했다.

검색 03 영어의 수정 전 설명형은 판단을 유보했다. 교정 후 두 언어 모두 반환 행이 줄어든 경우를 성능 개선으로 인정하지 않았다. 한국어 자유 응답은 집계값까지 비교하라고 했고 영어는 반환 행만 확인했다. 작은 모델의 한국어 제한 단답은 여전히 Y다. 반환 건수만 같은 상황에서도 한 건이 교체되는 예를 본문에 따로 뒀다.

[기존 독해 판정 방식](batch143-review.md)에 따라 31b의 적용 질문, 이유와 첫 확인을 함께 검토했다. 모델별 오류는 구분해 보존한다. 실제 독자의 이해나 최종 편집 승인을 뜻하지 않는다. 두 글 모두 일반 원고다. 한국어·영어 320px·1280px에서 표의 끝 열, 언어 전환, 요점 이동을 8가지 조합으로 확인하고 직접 진입 8건을 따로 확인했다.

## 과거 시간 요약의 대조

최초 전체 검사에서 timings.py가 지적한 D와 G의 중앙값 네 쌍을 [한국어](https://github.com/Munsik/engineering-notes/commit/59e0f4c52f42e30b6252f89841cdefa8b506bca5)와 [영어](https://github.com/Munsik/engineering-notes/commit/9529c72aa34c18b4d530613c42973b7ce9265f0e)에 복원했다. 저장소의 기존 [D](../../../labs/search/esql/results/exp_d.json)와 [G](../../../labs/search/esql/results/exp_g.json)는 조건별 두 회차, 회차마다 각각 10번과 8번의 요약이다. D의 단일 그룹과 G의 상태가 있는 행 수는 모든 결과가 같은지 입증하지 않는다. 이 값을 같은 작업의 성능 순위에 쓰지 않았다. 요점과 모델에 제시한 질문은 바꾸지 않았다.
