# ES|QL이 빨라졌지만 필요한 로그가 빠졌다면

[English](PLAN.md) · [입력과 요청](protocol.py) · [기록](record.py) · [검산](verify.py) · [기존 실습](../README.md)

수집 전에 두 계획과 스크립트 세 개를 함께 커밋한다. 새 합성 입력으로 문서 범위·경계·관측 동작을 확인한다. 기존 로컬 9.5.7은 서로 다른 매핑의 100만 건·30만 건 인덱스를 썼고 C·D·E·G의 시각이 이동했다. 당시 설치에는 analysis-nori도 있었다. 당시 입력·개별 응답 시간·실행 계획 원문·캐시 상태는 복원할 수 없다. Hosted 9.5.5의 H에는 전체 값과 텍스트 변환 대조가 없다. 그때 0건이 나온 원인은 계속 미확인이다.

[기존 9.6.0 콘솔 기록](../rerun-local/README.md)은 별도로 쓴다. 위치·옵션·점수는 새 노드 두 곳에서 각각 두 회차의 원본이 있다. 당시 라이선스 조회는 비어 있었다. 이번에는 Basic 활성화를 기다리고 실제 필드에서 만든 표현식의 분석기를 대조한다. 이전 콘솔 전체를 다시 돌리거나 그때 등급을 추정하지 않는다.

## 판단과 사전 예측

반환해야 할 행이 줄면 수행한 일이 달라진다. 빨라져도 같은 작업의 성능 개선으로 인정하지 않는다. 건수가 같을 때도 먼저 별도 기대 목록과 문서별 횟수·필드·집계값을 대조한다. 누락·추가·부분 응답·문서 목록 잘림·설명하지 못한 차이가 있으면 비교를 멈춘다. 의도한 상위 N개 결과는 전체 입력 원장과 대조한다.

| 비교 | 고정 입력과 바꿀 조건 | 회차별 기대값 |
| --- | --- | --- |
| 범위 | A는 payment의 정상 요청, B·C는 각각 cart와 payment의 `payment failed`다. | 메시지 검색 BC, 서비스 조건으로 교체 AC, 원복 BC, 서비스 조건 추가 C, 원복 BC. 메시지와 서비스명을 합친 텍스트 검색 ABC, 서비스로 먼저 거르면 AC, 원복 ABC. 매번 건수도 따로 확인한다. |
| A | 같은 여섯 건을 dynamic text와 match_only_text로 구성한다. a는 `connection pool exhausted`, b는 두 단어 역순, c는 `POOL exhausted now`, d는 사이에 `almost` 삽입, e는 `pool healthy`, f는 `request handled`다. | 대소문자 구분 부분 문자열 a, MATCH의 AND abcd, 분석한 구 ac, 부분 문자열 원복 a. 매핑만 바꿔 비교한다. |
| B | a~e의 서비스는 payment, Payment, payroll, cart, payment, IP 마지막 자리는 0·127·128·255·130, 상태 코드는 500·499·503·200·201이다. | 일치 ae, ERROR나 WARN acd, 500 이상 ac, /25 ab, 접두사 ace, 소문자 변환 abe, 빈 문자열 결합 ae, 원복 ae. profile을 켰을 때와 껐을 때의 건수를 맞춘다. 연산자 이름은 기록하되 동일한 계획을 전제하지 않는다. |
| C | 고정 구간 ERROR를 시각 내림차순·행 키 오름차순으로 정렬한다. 전체 열에서 네 열로 줄이고, 한도만 5로 바꾼 뒤 10으로 돌린다. | 최근 10개 ID는 h13-11부터 h13-02까지다. 네 열의 값이 모두 일치한다. 5개는 h13-07까지다. 바이트는 Python JSON 재직렬화 크기이며 실제 전송량은 미확인이다. |
| D | 같은 구간에 WARN·INFO와 수준이 없는 행을 포함한다. CASE와 SUM, 집계별 조건부 COUNT, CASE 원복 순서다. | 85개 ID 전체. 전체·오류·경고는 auth 2/0/0, cart 38/37/1, payment 45/44/1이다. |
| E | 단일 primary에서 전체 ID와 상위 10개 그룹을 함께 본다. 정확한 합계, 건수 내림차순·호스트 오름차순을 고정한다. 시작 경계만, 끝 경계만, 둘 다 원복 순으로 바꾼다. | ERROR 81·80·82·81건. 10위 동률은 h03이 먼저이고 시작 시각을 빼면 h04가 들어온다. 끝 시각을 포함하면 한 건 늘어도 상위 10개는 같다. 제외한 그룹의 건수 합계도 맞춘다. |
| F | A에 같은 `pool` 검색어를 쓰고 점수 메타데이터 유무와 앞선 상수 EVAL 삽입을 대조한다. 기본 text에서 등호 비교는 별도로 한다. | 모두 abcde이며 점수 요청 시 양수다. 부분 메시지와 대문자 호스트는 0건, 전체 메시지와 소문자 호스트는 a다. STATS 뒤 색인 메시지의 MATCH는 HTTP 400이다. |
| G | 같은 구간의 payment 로그 네 건. GET /p 200 31 uma, POST /cart 503 7 jin, 첫 행에서 상태만 BAD로 변경, 형식 밖의 문자열이다. DISSECT·GROK·DISSECT로 비교한다. | 앞 두 행의 모든 필드는 일치한다. DISSECT는 BAD도 문자열로 읽고 GROK은 숫자만 받는다. 관계없는 문자열에는 추출값이 없다. 상태가 null이 아닌 행은 3·2·3건이다. |
| H | 색인된 메시지 `connection pool exhausted`와 keyword 서비스 `a` 한 건이다. | 색인 필드 단어 1, 계산한 keyword 단어 0, 계산 결과 전체 1, 텍스트로 변환한 단어 1, 없는 단어 0, keyword 단어로 원복 0. STATS·LIMIT 뒤 색인 필드에 적용한 MATCH는 각각 관련 명령과 MATCH가 있는 HTTP 400이어야 한다. |

C·D·E·G 구간은 2026년 11월 29일 UTC [10:00, 14:00)다. C~E의 87건은 구간 내 ERROR 81건과 그 외 4건, 시작 1ms 전·끝 시각의 ERROR 2건이다. h01부터 h13까지 건수는 1·2·3·3·4·5·6·7·8·9·10·11·12다. 시작 시각에 h03-00이 있다. 홀수 호스트는 payment, 짝수는 cart다. 끝 시각의 호스트는 `other`다. G는 별도 네 건의 인덱스다. ES|QL 문서 목록과 DSL hits는 각각 200행을 한도로 둔다. 기본 행 수 한도와 빈 입력은 [기존 한도](../../../editorial-103/esql-limits/README.ko.md)와 [기존 집계 대조](../../../editorial-103/reconciliation/verify.py) 기록을 사용한다.

**9.6.0에만 적용하는 분석기 대조.** 원본 필드에는 `Pools`와 `available`만 있고 단수형은 없다. `_analyze`의 예상 토큰은 standard에서 pools, english에서 pool이다. 상수 `Pools`, 두 필드를 연결한 식, 첫 필드에 빈 문자열을 더한 식에서 각각 pool과 pools를 찾는다. 과거 상수의 단수 검색은 둘 다 0건이었다. 필드에서 만든 식은 standard에서 0·1건, english에서 1·1건으로 예상한다. 가설과 다른 0·1 결과도 보존하고 두 회차를 모두 수집한다. 가설과 어긋난 항목은 결론을 보류하고 원인 설명 전에 실제 필드와 요청을 대조한다. 검산기는 해당 결과를 따로 내고 반복 일치를 확인한다.

## 격리와 검산

파일은 `labs/search/esql/confirm154`에 둔다. 신뢰하는 호스트에서 Python 3.10 이상, requests, 로컬 Unix 소켓을 쓰는 Docker와 미리 확보한 공식 Elasticsearch 9.5.7·9.6.0 이미지를 사용한다. 실행기는 클러스터 주소를 받지 않고 호스트 데이터를 마운트하거나 이미지를 받지 않는다. 이 디렉터리에서 새 출력 폴더로 진행한다. 기본값은 `captures`다.

```sh
python3 -B record.py inputs
python3 -B record.py capture
python3 -B verify.py
```

각 노드는 CPU 1개, 메모리 2,600 MiB, heap 1 GiB, 인덱스마다 primary 1개·복제본 0개다. 임시 IPv4 루프백 포트만 열고 이 일회성 노드의 보안·ML·GeoIP 다운로드를 끈다. 9.5.7 A, 9.6.0 A, 9.6.0 B, 9.5.7 B 순서로 한 곳씩 실행한다. 시작 전 Basic 활성·노드 1개·데이터 파일시스템 여유 15% 초과 및 1 GiB 이상을 요구한다. 중단 뒤에는 새 출력 위치를 사용한다. 통신 실패, 과거 해시 변경, 예상 밖 상태, 부분 응답, 불완전한 기록, ID 불일치, 노드 재사용, 정리 누락이 있으면 중지한다. 최초 실패를 보존한다. 실행기가 만든 컨테이너와 익명 볼륨만 제거하고 강제 종료 시 남은 자원을 점검한다.

노드당 준비 240초·수집 900초와 진행 중 요청 시간을 허용한다. HTTP는 연결 4초·읽기 90초, Docker 명령은 120초가 한도다. 라이선스 준비 반복을 제외한 예상 HTTP 기록은 9.5.7 노드당 131건, 9.6.0 노드당 149건이다. 각 기록에 요청·응답 본문·상태·경고·시간을 저장한다. 요청 이력, 환경, 이미지 식별자, 정리·파일 목록을 남긴다. 공개 전 경고와 원본을 검토한다. 버전 차이가 있으면 각각의 결과로 제한한다. 오프라인 재검산은 별도 회차로 세지 않는다.

서버 `took`과 클라이언트 경과 시간을 구분한다. 후자는 요청 직전부터 본문 수신까지이며 이후 JSON 해석은 제외한다. 예열·캐시 초기화 없이 노드마다 각 조건을 한 번 실행한다. 프로파일과 원복은 별도 요청이다. 이 작은 네 회차로 속도 순위·처리량·운영 부하·Hosted 동작이나 과거 중앙값을 입증하지 않는다.

## Elastic 공식 문서

- [Runtime search](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search) · [MATCH](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/match) · [TO_TEXT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/type-conversion-functions/to_text) · [Limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [ES|QL API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query) · [Performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance) · [LIMIT](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) · [Terms aggregation](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)
- [DISSECT](https://www.elastic.co/docs/reference/query-languages/esql/commands/dissect) · [GROK](https://www.elastic.co/docs/reference/query-languages/esql/commands/grok) · [Analyze API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze)
