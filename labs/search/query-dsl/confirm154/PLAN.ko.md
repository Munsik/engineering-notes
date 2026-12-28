# 결제 로그 검색에서 빠져야 할 문서와 남아야 할 문서

[English](PLAN.md) · [입력과 요청](protocol.py) · [수집](record.py) · [검산](verify.py) · [이전 실험](../README.md)

한영 계획과 세 코드 파일을 첫 수집 전에 같은 커밋으로 고정한다. 아래는 사전 예상이다. 장애 후보만 보여 주는 화면에 일반 결제 기록이 하나라도 섞이거나, 가점만 주는 화면에서 일반 결제 기록이 사라지면 해당 변경을 보류한다. 검색 범위와 식별자 의미를 먼저 확인하고 캐시 통계와 시간을 검토한다.

이 실험은 새 합성 입력을 쓴다. D의 백만 건에 붙었던 실제 문서 ID를 알 수 없다. 로컬 9.5.7의 과거 중앙값, F의 30만 건 저장량과 시간, Hosted 9.5.5의 I·J는 이전 요약 그대로 남긴다. `run.py`의 `exp_i`는 로컬 비교 예제다. 그 함수가 ECH에서 사용됐다는 근거가 없고 J 함수는 없다. 이번 실행으로 그 코드나 표본을 복원하지 않는다.

## 예상과 대조 방법

1. **같은 bool의 일치 조건.** 2026년 11월 29일 UTC의 문서 일곱 건을 고정한다. a는 결제 ERROR 200, b는 결제 INFO 503, c는 결제 INFO 200, d는 장바구니 ERROR 503, e는 결제 ERROR 503, f는 장바구니 INFO 200, g는 결제 WARN 500이다. 후보 기준은 ERROR 또는 정확히 503이다. 각 쿼리에서 유효성 검사, 건수, 검색을 따로 실행하고 ID·점수를 확인한다.

| 입력 | 기대 ID | 양의 점수가 필요한 ID |
| --- | --- | --- |
| ERROR·503의 `should`만 | a b d e | a b d e |
| 위에 장바구니 `must_not`만 추가 | a b e | a b e |
| 결제 필터만 | a b c e g | 없음 |
| 결제 필터와 같은 `bool`에 두 `should` 추가 | a b c e g | a b e |
| 최소 일치 수를 1로 명시 | a b e | a b e |
| 별도 `bool`의 `should`를 결제 조건과 함께 필터로 사용 | a b e | 없음 |
| 같은 `bool`의 기본값으로 복귀 | a b c e g | a b e |

2. **날짜 경계.** 양끝을 포함한 09:15:30.000~10:15:30.000은 b·c다. 시작에만 `||/m`을 붙이면 a·b·c·g, 양끝은 a·b·c·d·g, 끝에만 붙이면 b·c·d, 원복하면 b·c여야 한다. e는 09:14:59.999, g는 09:15:00.000, d는 10:15:59.999, f는 10:16:00.000이다. 고정 시각으로 경계를 검사한다. 움직이는 `now`의 캐시 적중을 재현할 수 없다.
3. **매핑과 원문 템플릿.** x는 `host-00007`, `10.0.0.7`과 구문 `connection pool exhausted`를 갖는다. y는 다른 이름과 대역이고 마지막 두 단어를 바꾼다. 동적 매핑 → 호스트 이름만 keyword로 지정 → IP만 추가 지정 → 메시지만 match_only_text로 변경하는 순서다. 동적 이름은 `host`와 `00007` 두 토큰으로 나뉘어 원래 이름의 term은 비고 .keyword만 x를 찾아야 한다. keyword에서는 반대다. `10.0.0.0/24`는 ip 타입일 때만 x를 찾아야 한다. 구 검색은 네 곳 모두 x만 찾고, 256자 x와 257자 y 중 동적 `marker.keyword`가 있는 문서는 x뿐이어야 한다. 실제 매핑과 분석 토큰을 보존한다. 별도로 양언어의 일반 인덱스 템플릿·입력·세 필터 JSON을 그대로 쓴다. 입력 응답의 ID가 나와야 한다. CIDR, 숫자 하한, 사용자 중 하나씩만 빗나가게 하면 매번 0건, 처음 조건은 다시 1건이어야 한다. 내장 logs 데이터 스트림과 용량 효과는 재시험하지 않는다.
4. **숫자 식별자.** lead·plain·eight에 각각 문자열 `0007`·`7`·`8`과 숫자 7·7·8을 저장한다. 문자열 `7`은 plain, 숫자 7은 lead·plain, 문자열 목록 `0007`과 `8`은 lead·eight, 숫자 목록 7과 8은 세 건, 숫자 범위 [7,8)은 lead·plain이다. 문자열 `7`로 복귀하면 다시 plain이다. 버전별 기본 long을 먼저 시험한다. 새 인덱스에서 long에 `index_terms: true`만 추가한 매핑은 9.5.7에서 그 파라미터를 지목한 HTTP 400, 9.6.0에서 HTTP 200과 저장된 설정 및 동일한 ID 결과를 예상한다. 기존 필드는 바꾸지 않는다. 구현 방식이나 속도는 결과만으로 단정하지 않는다.
5. **정확한 건수와 상위 목록.** 문서 번호 0~16,383 중 4로 나눈 나머지가 3이면 dev, 나머지는 prod다. 시각은 ID 순서로 1ms씩 증가한다. 최신순으로 10건을 고정한다. `track_total_hits`는 기본 → true → false → 기본 순이다. true는 정확히 12,288건, false는 전체 건수 필드 생략, 기본값은 10,000건 하한 또는 정확한 12,288건을 구분한다. 최신 ID 열 개는 모두 같아야 한다.
6. **캐시 단위.** 위 16,384건을 기본 샤드 하나에 넣는다. 쓰기를 끝낸 뒤 해당 실험 인덱스만 세그먼트 하나로 병합한다. 16개 조합을 1,024번 반복한다. 결제 term, ERROR·WARN terms, 상태 코드 500 이상 range를 단독·두 개·세 개 조합의 일곱 `must`로 비교한다. 단독은 각각 8,192건, 두 조건은 각각 4,096건, 세 조건은 2,048건이다. 세 조건과 단독 term을 각각 `filter`로 옮기면 건수는 같고 최대 점수는 0이어야 한다. 각 조건은 별도 준비 요청 없이 40회씩, 요청 캐시는 끈다. 매 응답에서 정확한 전체 건수와 반환한 열 건의 출처·중복·조건 일치를 확인한다. 전체 ID 목록이나 동점 순서까지 대조하지 않는다.

각 묶음 전 실험 인덱스의 두 캐시를 비우고 전후 기본 샤드의 `cache_count`·`cache_size`·적중·미적중을 기록한다. 초기화가 사용 이력까지 지운다고 가정하지 않는다. 이전 I처럼 terms 유무와 삽입 증가가 동반되는지 관찰하되 캐시 항목 이름이나 적중 수를 미리 정하지 않는다. 요청 캐시를 끈 조건은 요청 캐시 적중과 미적중이 없어야 한다. 같은 본문의 `size: 0` 집계만 따로 요청 캐시 끔과 켬에서 각 네 번 실행한다. 양쪽 모두 결제와 장바구니 각각 8,192건, 전체 16,384건이 기대값이다. 켠 쪽의 재사용이 없으면 그 한계를 보고한다. 쿼리 캐시 조회 분모는 적중과 미적중의 합이다. 분모 0은 미산정이다. 세그먼트 적격성은 삽입을 보장하지 않는다.

## 실행과 중지 조건

신뢰하는 격리 장비에서 로컬 Docker Unix 소켓, 미리 준비된 공식 9.5.7과 9.6.0 이미지, Python 3.10 이상과 requests를 쓴다. `labs/search/query-dsl/confirm154`에 이 파일들을 둔다. 상위의 과거 입력이 고정 해시와 달라지면 중지한다. 결과 폴더는 새 이름이어야 한다.

```sh
python3 -B record.py inputs
python3 -B record.py capture
python3 -B verify.py
```

수집기와 검산기 모두 `--output`으로 별도 결과 경로를 지정할 수 있다. 기본은 `captures`다. 외부 주소·자격 증명을 받지 않는다. 이미지를 내려받지 않는다. 기본 보안과 ML을 끈 일회용 Basic 단일 노드를 9.5.7 A → 9.6.0 A → 9.6.0 B → 9.5.7 B 순으로 하나씩 생성한다. CPU 1개, 컨테이너 메모리 2,600MiB, 힙 1GiB, IPv4 루프백 임시 포트, 호스트 볼륨 없음이다. 직접 만든 인덱스는 기본 샤드 하나와 복제본 0개다. 원문 템플릿은 복제본 기본값을 그대로 두므로 클러스터가 yellow일 수 있다. 모든 검색에서 기본 샤드 성공과 시간 초과 여부를 확인한다.

회차마다 준비 상태, 요청 본문·응답·경고·시각, 노드와 이미지 식별 자료 및 정리 완료를 보존한다. 240초 준비, 회차별 900초 수집 시한에 진행 중인 호출의 대기 시간이 더해질 수 있다. Docker 명령은 120초, HTTP 연결과 읽기는 각각 4초·90초 제한이다. 통신 실패, 입력 변경, 노드 재사용, 예상 밖 응답과 잘못된 결과는 해당 기록을 보존하고 중지한다. 수집기는 `finally`에서 직접 만든 컨테이너와 익명 볼륨만 제거한다. 강제 종료가 있었다면 정리를 확인한다. 검산기가 회차별 자료를 대조하고 버전 안에서 B−A를 출력한다. 같은 자료를 다시 계산한 횟수는 독립 회차가 아니다.

`took`과 클라이언트 단조 시계의 요청 직전부터 응답 본문 수신까지를 구분한다. 중앙값은 모든 해당 요청을 포함한다. 시간 분포나 처리량, 다른 규모의 속도 순위 또는 과거 ECH 재현 여부는 판단할 수 없다. 두 버전의 시간과 카운터를 합치지 않는다. 회차별 판정 차이나 설명할 수 없는 경고가 있으면 해당 해석을 보류한다. 검산 성공은 발행 승인이 아니다. 공개 전에 기록의 환경 정보·경고·오류를 검토한다.

## Elastic 공식 문서

- [Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query) · [Range](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query) · [Validate](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query) · [Search](https://www.elastic.co/docs/solutions/search/the-search-api)
- [Dynamic mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping) · [Keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword) · [IP](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ip) · [Match-only text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)
- [Numeric fields](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/number) · [Elasticsearch release notes](https://www.elastic.co/docs/release-notes/elasticsearch) · [Profile](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile)
- [Node query cache](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings) · [Shard request cache](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache) · [Clear cache](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-clear-cache) · [Index statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)
