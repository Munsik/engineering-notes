# 데이터 설계 06 · 매핑 한도와 검색 누락 재심

> 아래는 한영 초안 검토다. 마지막 절에 통합 후 변경과 재심을 기록했다.

검토 시작 2026-12-22 09:34:38 KST. PR #100의 기준 커밋은 4659628b437c7160bd1f86bae8cfdc77a166b488이다.

## 수정 전 계획

- V01 data/06-mappings-and-fields.md [공통 기준](../../ARTICLE-CHECKLIST.md)과 [추가 기준](project-v1.md), [직전 검토](batch-mapper-review.md)를 읽고 지정 리비전의 한영 본문과 목차, 실험 기록을 대조한다. C45의 수치 출처와 예외가 이번 범위다. 다른 브랜치와 열린 PR 상태, 권리·공개 이력은 통합 때 별도 확인한다.
- V02 data/06-mappings-and-fields.md 수집 장애를 복구하는 운영자가 원문 보관 기한 안에 매핑 변경과 재전송 범위를 결정한다. 성공으로 집계한 문서가 정말 검색되는가? 검색 1건은 내가 보낸 그 문서인가? 필드를 미리 정의하면 인덱스 생성까지 포함해도 빠른가? 한도만 늘려도 되는 고정 키를 반례로 둔다. 단일 노드 기록에서 다중 노드 처리량이나 운영 비용을 추정하지 않는다.
- V03 data/06-mappings-and-fields.md [한국어](../../../src/content/docs/data/index.md)와 [영어](../../../src/content/docs/en/data/index.md) FAQ의 두 진입점에서 바로 읽을 수 있게 한다. [1-6 계획](../../collections/01-data-design.md)에 따라 05의 보관 기한과 03의 원문 재구성 여부를 확인하고, 입력 키·예상 ID와 값·항목별 응답·실제 검색 ID·보류 사유를 남긴다. 수집 06의 비율은 이상 징후를 찾는 데 쓰고 07의 기기와 시각별 중복 판정은 별도로 둔다. 이전 검토의 재처리 실험을 반복하지 않고 비교의 분모와 표본, 생성 비용을 다시 계산한다.

## C45 수치 재검산 · 2026-12-22 KST

- V06 data/06-mappings-and-fields.md [9.5.5 실행 코드](../../../labs/data/mappings-and-fields/run.py)와 [A~D 결과](../../../labs/data/mappings-and-fields/results/)를 대조했다. A의 다섯 JSON 크기 2,882·28,083·140,083·560,084·1,400,084바이트를 1,024로 나눠 소수 첫째 자리로 반올림했다. 노드 통계 차이는 차례로 117·1,017·5,017·20,017·50,017 KiB다. 마지막 행의 300배는 14.31 GiB라는 계산 예다. 실제 heap은 미측정이다. 두 번의 POST는 동일 내용의 별도 요청이다. 각 시간은 한 번의 관측이다.
- B의 400과 두 201 중 하나는 failure store로 갔다. logsdb는 498개가 등록되고 702개 이름이 무시됐다. 문서는 1건이다. 996 ÷ 2는 선점한 mapper를 4개로 가정한 설명이다. C에서 3,000개 중 3개씩 고른 입력 2,000건에 대해 응답 항목 수에서 상태 300 이상을 빼면 기록된 성공 수는 123·2,000·2,000이다. 상태가 없으면 코드가 200을 대입하므로 모든 응답의 실제 상태라고 단정하던 표를 고쳤다. 997·999·4는 하위 properties를 포함하고 multi-field를 뺀 값이다. 첫 표본 1·1·1과 끝 표본 0·0·1은 건수만 남았다. D의 두 조건은 7 + 30과 0 + 30이며 검색은 각각 1건이다.
- [9.6.0 실행 코드](../../../labs/replay/storage.py)의 mapping 함수와 [20행](../../../labs/replay/results/mapping.json)을 대조했다. 각 행은 숫자 필드 외에 시각 하나가 있다. 두 번째 회차에서 바뀐 것은 각 크기 안의 실행 순서다. 50,000개와 1,000개에서 동적·사전 정의 각각 두 회차의 생성, 첫 쓰기, 두 번째 쓰기와 앞 두 요청의 합을 재계산해 한영 표의 32개 값과 대조했다.
- [기본 한도 비교](../../../labs/editorial-103/)의 extra-false와 extra-true는 두 회차 모두 400과 201, 후자는 y 검색 0건이다. [길이 제한](../../../labs/editorial-103/boundaries/) 원본 29~36행에서 ASCII 3자만 exists, 4자만 무시된 이름 검색에 일치했다. [한도 4](../../../labs/editorial-103/review-denominators/)의 두 회차에서 원문 3건씩, k3의 두 검색은 각각 0건에서 1건이 됐다. [기존 ID](../../../labs/editorial-103/keep-matches/) 두 회차에서 한도를 1에서 2로 바꾼 뒤, 새 쓰기 뒤, 덮어쓴 뒤 extra가 7인 ID는 없음, new, new와 old 순이었다. 모두 보관 기록 재검산이다.

## 문서와 반론

[한도](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)의 Counting mappers와 초과 무시 설정, [dynamic](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dynamic)의 9.7 생성 경계, [ignore_above](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-above)의 columnar 예외를 분리했다. [Fleet](https://www.elastic.co/docs/reference/fleet/data-streams)의 100바이트와 component template 순서, [내장 template](https://www.elastic.co/docs/manage-data/data-store/templates)의 100·200, [ES|QL](https://www.elastic.co/docs/reference/query-languages/esql/esql-multi-index)의 Union types 기술 미리 보기와 변환 제약을 확인했다. 구독표 등급은 아래 통합 검토에서 대조했다.

- V10 data/06-mappings-and-fields.md 책임자는 첫 쓰기가 빠른 사전 정의로 통일하자고 할 수 있다. 1,000개에서 생성까지 합친 1회차는 사전 정의 95.66 ms가 동적 151.86 ms보다 짧지만 2회차는 동적 85.51 ms가 사전 정의 115.48 ms보다 짧다. 대기 구간에 생성이 포함되는지 먼저 결정한다. 시니어 운영자가 기존 ID를 그대로 data stream에 다시 보내자는 경우 [단건 갱신 절](https://www.elastic.co/docs/manage-data/data-store/data-streams/use-data-stream)에 따라 실제 backing index와 변경 번호를 확인하고 충돌하면 다시 읽는다. 일반 index의 실험을 확장하지 않았다.

한영 원고에 기존 절과 앵커를 유지했다. 분담 초안의 외부 링크 순서, 표의 숫자로 시작하는 행, 두 연결과 하나의 요점을 확인했다. [문체](../../style-guide.md)와 [영문 기준](../../en-style-guide.md), [용어](../../en-glossary.md), [출처](../../SOURCES.md), [고지](../../../LICENSE)를 대조했다. 코드의 해당 줄은 아래에서 다시 확인했다. 17개의 구성과 C의 누락 원인, 실제 rollover, 최종 빌드와 화면, 독해 결과 및 공개 승인은 미확인이다.

초안 인계 2026-12-22 09:39:27 KST.

## 통합 후 재심 · 2026-12-22

[이전 근거](batch-mapper-review.md)와 4659628의 원고 해시를 대조했다. main 8261b4a의 49개와 PR의 54개, 출처·문체·용어·권리 고지, 열린 PR과 양 언어 색인을 확인했다. 새 이미지와 외부 데이터는 없다. 공개 시점 고지는 다시 확인한다. [출처별 대조](batch-fieldcopy-sources.tsv)와 [편집 결정](decisions.tsv)을 함께 본다. 기존 수치 재검산과 아래 [새 비교](../../../labs/editorial-103/source-and-retry/)는 별개다. 후자는 Elasticsearch 9.6.0 Trial에서 같은 합성 입력으로 두 노드를 한 번에 하나씩 실행했다.

시리즈 첫 질문은 원하는 보관 기간과 비용 안에 어떤 구조를 둘지다. 05에서 정한 보관 기한 안에 원문을 읽을 수 있어야 한다. 06의 필드별 검색 결과와 복구 목록을 07의 기기·시각 단위 재처리와 보존량 판단에 넘긴다. 한영 색인에서 기존 06으로만 연결했다.

[9.5.5 IndexService](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/IndexService.java#L373)의 numFields × 1024는 추정식이다. [구독표](https://www.elastic.co/subscriptions)의 자체 관리형 열을 다시 열어 logsdb 기본 제공과 synthetic 원문 Enterprise를 구분했다. columnar 기술 미리 보기 예외는 이번 표준 인덱스 실험에 적용하지 않았다.

[원문 필드의 포함·제외](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)와 [재색인 전제](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)를 대조했다. 문서 두 건이 생성되면 전환해도 될까? 두 회차에서 각각 원문 전체 보관 시 abc→a, abcd→b가 일치했다. code를 매핑에서 제외한 원본도 복사 전에는 abc로 a를 찾았지만 복사 뒤 두 조회 모두 빈 결과였다. ID 자체는 두 건 모두 남았다. 원문 제외만으로 필수 값 일치가 2/2에서 0/2로 바뀌었다. 두 회차의 건수 차이는 0이다. 원본이 없으면 전환을 보류한다. Serverless에서 이 제외 설정을 쓸 수 있다고 쓰지 않았다.

절 문항 5/6. 영어 답이 rollover를 재지 않았다고 쓰고도 정보 부족 대신 부정으로 분류했다. 전이 설명 2/2, 단답은 영어만 실패했다. 한국어 자유 답변은 키를 값으로 옮기라고 하고서 해법이 없다고 했다. 영어는 두 필드로 나누는 방법을 찾았다. C45만 확인한다. C13은 과거 C의 개별 응답과 누락 원인이 없어 유지한다.

[절별 모델 응답](batch-fieldcopy-reader.jsonl)과 [전이 시험](../../../labs/editorial-103/reader/transfer/)은 실제 초독자 시험을 대신하지 않는다. C26은 보류한다. C06·08·21·42~44는 전체 주장과 인용 위치, 버전별 예외를 끝까지 확인해야 한다. V01·02·06·10을 개정본에서 재검토하고 V03을 추가 확인했다. V04·05·07·08·09·11은 연구와 반대 근거, 과거 실험 한계, 공개 범위, 양 언어 교정과 독자 동선을 더 확인해야 한다. 최종 승인은 보류한다.

최종 한영 원고를 Chrome에서 320px·1280px로 열어 표와 이동 경로를 확인했다. 핵심 판단으로 직접 들어간 두 화면 폭 모두 문서 가로 넘침은 0px였다. 390px에서 해당 단락의 문장과 코드가 잘리지 않는지 별도로 읽었다. 독립형 실습 대신 본문에 입력과 질문 및 관측 결과를 실었다.

## 2026-12-23 · 배열의 필수 값 대조

[한국어·번역 기준](https://github.com/Munsik/engineering-notes/commit/ad293cb5814910c46694d56388f2b6a8cd858478) · [영어](https://github.com/Munsik/engineering-notes/commit/a8087cdd4700739830bdc86908165544cef201bf) · [실행 전 계획](../../../labs/editorial-103/clock-and-arrays/plan.ko.md) · [원본 1633](../../../labs/editorial-103/clock-and-arrays/README.ko.md)

- C08 · [1-6](../../collections/01-data-design.md)의 확인 목록과 [출처표](batch-fieldcopy-sources.tsv)를 대조했다. 384의 동적 필드 한도와 327의 실패 저장소, 330·395의 원문 복원 방식은 개별 값의 색인 여부를 보장하지 않는다. 566 자체 관리형 구독표에서 logsdb는 Basic, 해당 synthetic _source는 Enterprise다. 393의 columnar 설명은 1590의 생성 시점 예외를 함께 읽어야 한다. 9.6 이전에 생성하면 기존 동작을 유지한다. 9.6+ columnar 기술 미리 보기는 이번 일반 인덱스 시험의 범위 밖이다. 1533 다섯 행의 추정 바이트를 1,024로 나누면 모두 숫자 필드 수보다 17이 크다. 1535의 1,200개 키 중 등록 498개와 무시 702개는 한 문서다. 1444·1594의 저장 응답도 다시 검산했다. 과거 대량 쓰기 항목별 실패와 마지막 키 누락 원인은 확인 필요다.
- 운영자가 존재 검색 두 건을 보고 재처리를 끝내면 both의 긴 값을 놓친다. 시니어 실무자가 무시된 두 문서 전부를 필드 누락으로 세면 both의 짧은 값을 놓친다. 두 실행에서 존재 검색과 무시된 이름 검색은 모두 두 건이지만 공통 ID는 both뿐이었다. abc는 both와 short, abcd는 빈 집합이었다. 짧은 값이 없는 long은 존재 검색에서 빠진다. 필수 값 전부를 ID별로 찾을 때만 이 사유로 인한 재처리를 생략한다.
- V08 data/06-mappings-and-fields.md · 요청 ID로 어제 로그를 찾는 상황부터 한영 원고를 각각 읽고 키 증가, 원문 보존, 재색인 뒤 검색과 판단 기준을 대조했다. 무조건 적용되지 않는다는 표현을 생성 버전으로 좁히고 단일 값 예제 뒤에 배열 반례를 넣었다. [모델 응답](section46-fieldcopy-reader.jsonl)은 무시된 이름 Y, 긴 값 검색 N, 실제 운영 문서 수 U로 양 언어 모두 근거가 맞았다. 과거 원본 한계와 요점 독해를 포함해 C06·13·21·26·42·43·44와 V04·05·07·09·11을 보류한다.

06:36:59~06:40:21 합본 빌드, 링크 251쪽, SEO 250쪽, 번역과 저장 응답을 확인했다. 로컬 320·1280px에서 한영 일반 진입과 언어 전환, 표 마지막 셀, 판단 링크와 직접 진입을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 읽었다. 두 글 모두 별도 조작형 웹 실습은 없다. 모델 발췌문 시험으로 기존 요점 독해 미결을 닫지 않았다. 표 8개를 확인했다. 추가 이미지와 Mermaid 도식은 없다.

## 2026-12-24 · 한영 재심

어제 쓰기 성공 후 요청 ID를 못 찾는 운영자가 한도를 높일지 값으로 바꿀지 결정한다. 03의 원문 보존 조건도 확인한다. 배열 문서 both는 exists와 _ignored 모두 일치해도 abcd를 찾지 못했다. 필수 값별 기대 ID를 확인한다. 고정된 키의 일회성 증가라면 한도 검토가 가능하다. 과거 일괄 응답과 실제 rollover 시점은 미확인이다. [검산·독해·화면](batch64-review.md)에서 V02·03·06·08·10의 개정 범위와 V04·05·07·09·11의 확인 한계를 구분한다. C26을 보류한다.

## 2026-12-24 · 원문과 검색 결과 대조

- V11 data/06-mappings-and-fields.md 일반 인덱스의 old·new, Red Cup 검색 전후, 기본 200과 150에 각각 50을 더하는 조건, unmapped와 타입 충돌을 구분했다. 표와 한영 조치, 도식이 없는 구성을 확인했다. 320·1280px에서 일반 진입과 요점 직행, 언어 전환, 두 요점 링크를 확인했다. 조작형 실습은 없다. 실제 독자는 미확인이다. [재시험과 남은 범위](batch87-review.md).

## 2026-12-25 · 근거 범위와 요점 판정 재심

- V07 data/06-mappings-and-fields.md · 입력은 합성 데이터(UUID는 seed 7 생성기)이고 코드와 원본이 저장소에 있다. 그림·스크린샷·제3자 화면이 없다. [112회차](batch112-review.md)
- V09 data/06-mappings-and-fields.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 31b 진단이 한영 Y로 두 회차 같고 31b 설명형과 gemma4:latest 자유 단답도 한영 Y다. gemma4:latest 제한 응답의 한국어 N은 불일치로 기록한다. 320·1280px 일반 진입과 직행을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 data/06-mappings-and-fields.md · 원고 해시가 matrix와 같아 112회차 출처·기본값표를 재사용했다. 2026-12-26 출처 42개가 HTTP 200이고 해시가 바뀐 4개(9.5.5 추정식 raw L372–373, mapping 갱신 API, 기존 필드 변경 불가 절, 자체 관리형 구독표의 logsdb Basic·synthetic _source Enterprise)는 내용이 같았다. 효과 주장 13건을 정의·구현 동작과 나눴다. 한도 상향보다 입력 구조 변경을 앞세우는 권고는 Mapping explosion 문서와 2022년 Elastic 블로그로 이어지는 공급사 계보이고, 같은 문서의 '10000은 사용 사례에 따라 영향이 작다'는 고정 목록에서만 한도를 시험하라는 본문과 충돌하지 않는다. total_fields.limit 기본 1,000은 7.17~현행이 같고 ignore_dynamic_beyond_limit은 8.13에 생겨 8.x 문서는 false만, 현행은 logsdb true를 적는다. 실험 A(exp_a_field_count.json 51217408바이트=50,017 KiB)와 9.6.0 시간(replay/results/mapping.json)을 원값으로 대조했다. 일반 웹 검색 범위에서 Elasticsearch 필드 수·입력 구조 효과를 다룬 2023~2026 동료 심사 연구와 반대 결과는 찾지 못했고 μSlope(OSDI 2024)는 인접 연구다. 131회차에 출처 없는 빈도 주장('흔한 원인')을 Mapping explosion 문서 표현으로 바꾸고, flattened의 Kibana 미완전 지원과 통합 자산 덮어쓰기·@custom 위험을 공식 문서 문구로 한영 모두 더했다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [131회차](batch131-review.md)

## 2026-12-27 · [144회차의 독립 확인](batch144-review.md)

- V05 data/06-mappings-and-fields.md 7044287, 370c08f, 5a4cdee, a13e5db와 ea8badd에서 비교별 기준을 실행 전에 정했다. [독립 반복](../../../labs/data/mappings-and-fields/confirm144)은 조건당 새 노드 두 곳씩이다. 항목 12,000개, 마지막 ID의 표본 대조와 5만 필드 노드 추정량의 불일치를 남겼다. 시간 비교는 다섯 크기와 두 순서, 각 노드 세 주기, 쌍별 중앙값·범위와 역전 횟수를 사용했다. 생성 포함 5만 필드에서는 3/12에서 동적 매핑이 빨라 전체 구간 우위를 주장하지 않는다. 거부·누락·재색인·복구는 노드당 63개 요청의 응답을 재검산했다. 운영 성능과 당시 입력의 복원은 범위 밖이다.
- V11 data/06-mappings-and-fields.md HTTP 400과 201, 123건과 1,877건의 분모, 세 UUID 경로와 한 표본, 노드와 인덱스의 KiB, 6쌍씩 두 노드의 역전 방향과 후속 조치를 양 언어에서 대조했다. 실제 독자 검증과 공개 승인은 미확인이다.
