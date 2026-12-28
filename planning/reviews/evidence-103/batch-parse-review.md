# 수집 02 · 저장과 필드 복원

## c957d6c 이후 재심 · 2026-12-21

- V01 ingest/02-where-to-parse.md main 8261b4a와 PR c957d6c의 출처·문체·영문 용어 및 보안 기획 기준은 같다. main 체크리스트 49개에 PR의 독자·판단·실습 관련 다섯 항목을 더했다. 열린 #101·102의 변경 경로에 이 원고는 없다. 한영 목차의 파싱 위치와 통합 업그레이드 범위에서 개정했다. 영문 지침의 main 기준과 달리 미병합 원고라 한글 커밋을 먼저 고정하고 영문이 이를 가리키도록 했다. 콘텐츠 CC BY 4.0과 코드 MIT는 같으며 PR의 [권리 고지](../../../LICENSE)는 제3자 자료와 상표를 구분한다. 발행 시점 별도 확인이 남는다.
- 기획과 결정은 아래 기록을 이어 쓴다. [출처 목록](batch-parse-sources.tsv)의 기존 응답 해시와 Git 객체를 대조했다. 두 원고의 외부 URL 중 저장소 밖 35개를 다시 읽어 응답을 받았다. 링크 응답만으로 본문 전수 대조와 C44를 승인하지 않았다. 변경하지 않은 절의 모델 질문 6개는 입력 해시를 다시 계산해 기존 응답과 대조했다.

- V09 ingest/02-where-to-parse.md 필수 값으로 찾지 못하면 적재 완료를 보류한다. 짧은 값만 남은 배열이 존재 검사를 통과하므로 같은 ID의 원문, 변환, 저장값을 대조하고 재처리 뒤 검색한다. 도입과 재처리 결과의 두 링크가 언어별 판단 한 곳에 도달했다. 내장 실습이 없어 예측과 초기화 동작은 적용하지 않는다. 기존 요점과 문항의 해시가 같아 한영 단답·설명의 N을 재사용했다. 실제 독자는 미확인이다.

### C07 · 통합 패키지의 복구 조건

기존에는 특정 구독이라는 설명만 있었다. [공식 절](https://www.elastic.co/docs/reference/fleet/roll-back-integration)은 Stack 9.3+에서 구독 제한과 모든 공간의 관련 정책 접근권, 기본 7일과 Hosted·자체 구축의 TTL 설정을 구분한다. [Logstash 통합 필터](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-elastic_integration)의 Enterprise 조건을 다른 기능의 증거로 쓰지 않았다.

Kibana 9.6.0의 [단건 L936](https://github.com/elastic/kibana/blob/7cd2c77d4e30b20bab895da66b523614d1df4931/x-pack/platform/plugins/shared/fleet/server/routes/epm/handlers.ts#L936-L938)과 [일괄 L251](https://github.com/elastic/kibana/blob/7cd2c77d4e30b20bab895da66b523614d1df4931/x-pack/platform/plugins/shared/fleet/server/routes/epm/bulk_handler.ts#L251-L253)은 모두 [공통 검사](https://github.com/elastic/kibana/blob/7cd2c77d4e30b20bab895da66b523614d1df4931/x-pack/platform/plugins/shared/fleet/common/services/license.ts#L50-L58)를 호출한다. 출처 1433–1435에서 가용·활성 상태 및 Enterprise 이상 검사를 확인해 C07을 이 구현 범위에서 해소했다. 책임자가 구독만 보고 복구 가능하다고 결정하면 관련 정책 권한이 없는 경우 실패한다. 운영자가 Agent 바이너리도 복원된다고 보는 오해를 막기 위해 별도 작업임을 밝혔다. 실제 배포 계약, 서버리스 등급과 실제 복구 결과는 추론하지 않는다. [이전 두 원본](../../../labs/editorial-103/field-visibility/README.ko.md)의 판정식을 다시 실행했으며 새 수집 시험은 아니다. C13·21·42–45는 유지한다.

## c957d6c 당시 기록

2026-12-21 · 012bf2b · [한국어](../../../src/content/docs/ingest/02-where-to-parse.md) · [영어](../../../src/content/docs/en/ingest/02-where-to-parse.md)

- V02 ingest/02-where-to-parse.md 수집 담당자는 [01에서 고른 경로](../../../src/content/docs/ingest/index.md)를 따라간다. 실패가 어디에 남을까? 재색인만 끝나면 사용자별 집계를 재개할까? 05의 송신·저장 ID 대조에 앞서 필드가 검색되는지 확인한다. 파서 간 처리량은 비교하지 않았다.
- V03 ingest/02-where-to-parse.md [영어 목차](../../../src/content/docs/en/ingest/index.md)와 한국어 목차, 02 재처리 FAQ를 대조했다. 처음부터 원문·변환·저장을 대조해 누락 필드와 실패 시각을 남기고 03에서 경로 중단, 05에서 송신 ID별 누락·중복을 확인한다.
- V06 ingest/02-where-to-parse.md 사용자별 보고가 목적이면 사용자 필드가 필요하다. 전체 문서는 300건이어도 user.name이 색인된 문서는 270건이다. 단순 보관이 목적이라도 ID별 중복과 누락은 집계만으로 알 수 없다.
- V10 ingest/02-where-to-parse.md 책임자 관점에서 복구율 100%는 사용자별 집계까지 복원했다는 뜻으로 읽힌다. 분모를 문서 생성 60/60과 필드 존재 270/300으로 나눴다. 운영자 관점에서 남은 실패 60건을 다시 보내면 이미 처리한 문서가 섞일 수 있다. 실행 시각과 실패 이력을 빼면 과거 실패와 새 실패를 구별할 수 없다.

## 원본 대조

[9.5.5](../../../labs/ingest/failure-remediation/results/remediation.json)와 [생성 코드](../../../labs/ingest/failure-remediation/run.py)에서 expected_good 240은 생성 기준이다. 적재 직후 대상의 실측값으로 쓴 표를 수정했다. [9.6.0 첫째](../../../labs/replay/results/failure1.json)와 [둘째](../../../labs/replay/results/failure2.json)는 각각 created 60, 충돌 0, 실패 목록 비어 있음, 최종 300, labels.response_raw 30, user.name 270으로 차이 0이다. 기존 요약을 대조했다. 필드값의 정확성과 30건의 개별 ID는 확인할 수 없다.

## 기획과 출처

[2-2](../../collections/02-ingest.md)의 [파이프라인](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines), [실패 저장](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)의 보존 기한, [Logstash 통합](https://www.elastic.co/docs/reference/logstash/using-logstash-with-elastic-integrations)의 첫 필터, [Streams](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality)의 오류 유형을 확인했다. 기획의 처리량 실험은 이 글의 근거로 삼지 않았다.

[Elasticsearch output](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch)의 Retry policy에서 요청 413을 별도 DLQ 설정으로 처리할 수 있어 문서별 400·404와 분리했다. [Fleet 정책](https://www.elastic.co/docs/reference/fleet/upgrade-integration)의 자동화 예외와 [rollback](https://www.elastic.co/docs/reference/fleet/roll-back-integration)의 기간 변경 및 Space 권한을 추가했다. [Logstash 9.6.0](https://www.elastic.co/docs/release-notes/logstash)의 [필터 9.6.1](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-elastic_integration)은 Enterprise, Java 21 이상이다. Streams 유형별 상태와 배포별 롤백 등급, 과거 화면의 개별 응답, 전체 인용 재심은 남는다.

## 통합 재심 · 2026-12-21

[출처와 해시](batch-parse-sources.tsv) · [독립 시험](../../../labs/editorial-103/field-visibility/README.ko.md) [8a613d0](https://github.com/Munsik/engineering-notes/commit/8a613d0c803ce6225110dd9a980a1715031deb5e) · 한국어 [216afbd](https://github.com/Munsik/engineering-notes/commit/216afbde3bc37351d1432b83e1af8e04d63a650b) · 영어 [b604419](https://github.com/Munsik/engineering-notes/commit/b6044199cee8361969132139edaaa336d88b739c) · 재심 [ec3af3e](https://github.com/Munsik/engineering-notes/commit/ec3af3eb98f9574c0689f41ef5b6bbb62841d64a) / [2d7a4e5](https://github.com/Munsik/engineering-notes/commit/2d7a4e5921e953306294a4eb4bd0d288f72e7940)

새 입력의 b는 긴 값 하나, c는 짧은 값과 긴 값, d는 필드가 없다. 한도 4에서 exists로 빠진 집합은 b·d, 무시 목록은 b·c였다. 길이 한도만 5로 바꾸고 다시 색인하니 b·c에서 긴 값을 찾았다. 필드 존재만 보면 c를 놓친다. 두 회차에서 집합 차이는 없었다. 이로써 과거 30건의 정체를 확인할 수는 없다.

[Streams](https://www.elastic.co/docs/solutions/observability/streams/get-data-in)의 Stack 9.2+ 화면과 Ingest new data with wired streams 절의 preview를 대조했다. [Data Set Quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)는 beta다. [Fleet](https://www.elastic.co/docs/reference/fleet/data-streams)의 8.12 맞춤 단계와 [업그레이드](https://www.elastic.co/docs/reference/fleet/upgrade-integration)의 강제 자동 갱신 세 항목을 대조해 Elastic APM도 넣었다. 롤백은 Stack 9.3+ 문서에서 특정 구독으로 제한한다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 일반 Fleet integrations 행만으로 세부 등급을 정하지 않았다. C07을 다시 열었다.

첫 영어 자유 답변은 무엇을 볼지 불명확했다. ID와 필수 값을 구체화하자 한영 모두 원문과 변환 결과, 저장본을 대조했다. 단답과 설명은 모두 N이다.

[첫 응답](batch-parse-first.jsonl), [재심 자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)은 모델 대리 시험이다. [별도 발췌](section-questions.tsv)의 [결과](batch-parse-reader.jsonl)는 6문항의 기호가 일치했다. 해시가 같은 문항은 재사용했다. 수집 02 영문에서 비율 옆에 한글과 동일하게 분자와 분모를 명시한 뒤 [d338bf4](https://github.com/Munsik/engineering-notes/commit/d338bf4fb7f09910507eff2360689010088aac01) 변경된 영어 세 문항만 다시 실행했다. 실제 초독자 시험은 미확인이다.

첫 빌드에서 수집 02 한국어 320px의 결과 링크 검사에 실패했다. 두 편 네 원고를 확인해 결과 링크를 추가했다. 이어서 한영 숫자 대조에서 영문의 270/300 표기가 빠진 것을 발견해 고쳤다. 재빌드 후 320px와 1280px에서 한영 진입, 표 마지막 열, 두 판단 링크와 언어 전환을 확인했다. 자체 대화형 실습은 없다. Console 예시와 외부 인용의 전수 확인, 공개 시점의 권리와 실사이트는 미확인이다. V02·03·06·10의 개정 근거만 확인하고 최종 승인은 보류한다.

## 2026-12-22 · 28c81f2 이후 개정

## 수집 02 개정 계획 · 28c81f2
당직 수집 엔지니어가 01의 전송 경로를 고른 뒤 실패한 문서를 다시 넣을지 정한다. 요청 실패와 개별 문서 실패는 같은가? 실패 저장소에 60건이 남았다면 다시 넣을까? 05의 ID별 건수 대조보다 앞서 문서별 응답과 필수 필드 복구를 기록한다. 같은 상태 코드라도 실패 단계가 다르면 조치가 달라진다. 보관 응답으로 과거 화면의 모든 수치와 실제 통지, 처리 성능을 예측하지 않는다.

## 2026-12-22 재심
- [화면](../../../src/assets/ingest/ingest-streams-data-quality.jpg)에서 최근 24시간 실패 120건과 labels.seq 제외 35건을 직접 대조했다. 이 화면의 요청별 원본을 찾지 못해 전송값과 상태를 단정하지 않는다. [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)의 bulk 예시에서 201은 두 경로 모두에 나오므로 used를 따로 확인한다. [Retry policy](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch)는 전송 실패와 개별 400·404·409를 구별한다. [필터 라이선스와 버전](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-elastic_integration)에서 Enterprise 활성 상태와 9.2 추가 필드를 확인했다.
- [재처리 지침](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store-recipes)은 색인 실패에서 이미 실행한 처리를 건너뛴다. [9.5.5](../../../labs/ingest/failure-remediation/results/remediation.json), [9.6.0 첫째](../../../labs/replay/results/failure1.json)와 [둘째](../../../labs/replay/results/failure2.json)의 모의 응답에 restore와 default가 차례로 나온다. 세 요약 모두 60/60 생성, 충돌 0, 실패 목록 비어 있음, 300건 중 사용자 필드 270건이다. 모든 값이 불변이었다는 주장을 거뒀다. 새 실행이 아니며 개별 값의 정확성과 재처리 비용은 보류한다.
- [기본 7일](https://www.elastic.co/docs/reference/fleet/roll-back-integration), [DLQ 1024mb](https://www.elastic.co/docs/reference/logstash/dead-letter-queues), [logsdb keyword 8191](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword), [9.5.0 폐기 예정](https://www.elastic.co/docs/reference/beats/filebeat/elasticsearch-output)을 대조했다. 9시간은 서울 시각의 예다. C45 최종 판단은 아래 조정자 재심에 남긴다.

### 조정자 재심

- V01 ingest/02-where-to-parse.md main 8261b4a와 PR 28c81f2의 출처·한영 문체·용어·보안 기준은 같고 PR은 49개에 독자 관련 다섯 항목을 더했다. #101·102와 대상 경로가 겹치지 않는다. 두 언어의 시리즈 색인과 해당 본문을 대조했다. 콘텐츠 CC BY 4.0과 코드 MIT, [제3자 권리](../../../LICENSE) 구분을 유지하고 공개 시점은 다시 본다.
- V02 ingest/02-where-to-parse.md 당직 수집 엔지니어가 01의 전송 경로를 고른 뒤 실패한 문서를 다시 넣을지 정한다. 요청 실패와 개별 문서 실패는 같은가? 실패 저장소에 60건이 남았다면 다시 넣을까? 05의 ID별 건수 대조보다 앞서 문서별 응답과 필수 필드 복구를 기록한다. 같은 상태 코드라도 실패 단계가 다르면 조치가 달라진다. 보관 응답으로 과거 화면의 모든 수치와 실제 통지, 처리 성능을 예측하지 않는다.
- V06 ingest/02-where-to-parse.md 실제 200 응답에서 실패한 ID 1을 정수로 수정하자 네 ID와 네 정수가 모두 일치했다. 두 회차 차이는 0건이다. 데이터 스트림으로의 복구는 별도다.
- V10 ingest/02-where-to-parse.md 책임자가 요청 성공으로 끝내면 400을 놓친다. 엔지니어가 201만 보더라도 실패 저장소로 들어간 항목을 구분할 수 없다. [Bulk 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk)의 items와 실패 저장소 사용 여부, 원문 필수 값 대조까지 요구했다. 과거 화면의 응답은 복원하지 않았다. 절별 기호 5/6 일치.
- C45 확인. 위 원본 외에 필터의 Java 21과 9.2 제약, Fleet @custom 8.4와 8.12, Streams 9.2, failure store 9.1과 logs 기본 9.2, Filebeat 9.0~9.4 및 9.5, 요청 413과 항목 400·404·409를 [출처표](batch-parse-sources.tsv) 각 문서로 대조했다. 롤백 가능 기간과 구독 등급을 구분한다.

[새 시험의 계획과 두 원본](../../../labs/editorial-103/partial-results/README.ko.md) · [한국어](https://github.com/Munsik/engineering-notes/commit/00349a25df7308186394bc3f0830aa053d78cc74) · [영어](https://github.com/Munsik/engineering-notes/commit/14eec05307505ffac8e0b2d2df930fe276b7a30b) · [모델 응답](coverage34-parse-reader.jsonl). 세 번째 질문은 알 수 있는지 물어 N과 U를 구별하기 어렵다. 처음 정한 U로 집계하고 오독 여부는 보류했다. 실제 독자와 운영 효과는 미확인이다.

2026-12-22 [릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)와 [자체 구축](https://www.elastic.co/subscriptions)·[Hosted](https://www.elastic.co/subscriptions/cloud)를 대조했다. 새 노드는 9.6.0 Trial이다. 기본 ES|QL과 Logstash 행은 양쪽 네 등급에 표시된다. 추론, 중앙 관리와 필터별 구독은 별도다. 전체 문장별 의미와 버전별 예외는 미결이다.

#### 수치 검사 후 재심

첫 검사에서 한국어 ID 뒤의 조사 ‘만’을 만 단위로 읽어 영어에 없는 10000이 생겼다. [한국어](https://github.com/Munsik/engineering-notes/commit/76268af97ac86147dd5d0c76a58b2b54641b2599)에서 ‘ID가 1인 항목만’으로 풀었다. [영어](https://github.com/Munsik/engineering-notes/commit/13a973d67b2bba7ea7321ac408559b96b3a99fa8)도 270/300이 과거 재처리 결과임을 바로 알 수 있게 두 문단을 붙였다. 검사식은 유지했고 한영 각 25편의 수치 검사를 통과했다. [첫 시험](coverage34-parse-initial-reader.jsonl)과 수정 후 대리 시험에서 각각 5/6 일치했다. 동일한 영문 질문이 쟁점이다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 언어 전환과 핵심 판단 직접 진입을 확인했다. 본문 이미지가 표시됐고 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 이 원고에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.

## 2026-12-24 · 한영 재심

- V08 ingest/02-where-to-parse.md 파싱 위치를 정하는 도입에서 선택 필드와 필수 필드, 분류에 필요한 전제를 따라 읽었다. 두 언어에서 처리기와 파이프라인을 구별하고 절 제목과 오류 처리 표를 실제 선택 순서로 맞췄다.
- V11 ingest/02-where-to-parse.md 정상·실패와 이름 유무, 처리 위치, 식별자, 60건 및 270/300의 의미, 재처리 후 보류 조건을 대조했다. 문단 대리 시험에서 처리 위치를 놓친 답은 별도 기록한다. 320·1280px 일반 진입과 판단 직행, 비교 절을 확인했다. V04·05·07은 변경 범위만 대조했다. 실제 독자는 미확인이고 최종 승인은 보류한다. [원문과 비교](batch83-review.md).

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 ingest/02-where-to-parse.md · 원고 해시가 matrix와 같아 batch109 문장·기본값·실측표를 재사용했다. 2026-12-26 Elastic 원문 21개와 Kibana license.ts(@7cd2c77, 해시 동일)를 다시 받아(모두 200) 정의·의무(필터 Enterprise·Java 21·권한·9.2 필드, read_failure_store·30일, 롤백 구독·7일)와 구현 동작(failure store GA 9.1·logs 기본 9.2, Streams GA 9.2·wired preview 9.2, Data Set Quality beta, @custom 8.4·8.12, dead_letter_index 9.0–9.4 beta·9.5 deprecated, Logstash 무한 재시도·413 DLQ, DLQ 1024mb)를 나눴다. 효과 주장(ingest 노드 CPU 사용, Logstash의 외부 변환, ignore_failure 누락, rollover 분리, 이중 집계, 첫 filter 위치, dissect 우선)은 공식 문구 귀속·조건부 귀결이고 실측은 replay failure1/2(9.6.0, 바이트 동일)와 failure-remediation remediation.json(9.5.5) 원값의 건수에 한정되며 처리량은 측정·순위화하지 않았다. 첫 filter 문장은 공식 문서의 '위험' 표현과 대조했다. 2023–2026 동료 심사 연구에서 처리 위치·grok/dissect 비용과 같은 조건의 연구는 찾지 못했고 반대 방향 자료는 동료 심사가 아닌 Sematext 블로그뿐이라 근거로 쓰지 않았다. 인용은 공식 문서·코드·labs로 직접 이어지고 구판 단계 이력과 본문 표기가 맞는다. 131회차에 첫 filter 효과 문장을 공식 문서의 'the higher the risk' 강도로 한영 모두 낮췄다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [131회차](batch131-review.md)

## 152회차 확인 범위

[실행 기록과 예외](batch152-review.md) · [근거와 판정](batch152-sources.tsv)

- V05 ingest/02-where-to-parse.md E. [사전 계획](../../../labs/ingest/failure-remediation/confirm152/PLAN.ko.md)과 [검산 안내](../../../labs/ingest/failure-remediation/confirm152/README.ko.md)를 대조했다. Python 3.14.2, requests 2.32.3, arm64, Docker 29.1.3, CPU 1개, 메모리 2,600 MiB, 힙 1 GiB로 고정했다. 보안·ML·GeoIP 다운로드를 끈 격리 노드에 9.5.5와 9.6.0을 번갈아 두 번씩 사용했다. 매번 새 노드의 버전·활성 Trial과 UUID를 처음과 끝에 확인했다. 요청과 응답은 준비 대기 및 헤더를 제외하고 회차당 45쌍이다. 최초 정상 240건, 실패 저장소 60건, 생성 60/60, 최종 300건, 사용자명 270건, 원래 응답 문자열 30건, 이전 실패 60건, 별도 재시도 충돌 60건이다. 버전별 두 회차의 건수 차이와 기대 ID 불일치는 모두 0건이다. 자동 ID 문자열은 회차별로 다를 수 있다. 부분 검색·대상 오인·기대값 한 건이라도 불일치 시 해당 판단을 거둔다. 이 기록으로 운영 처리량·경보 도착·과거 환경·기타 구독과 배포 형태까지 평가하지 않는다.
- V07 ingest/02-where-to-parse.md E. [원본 생성기](../../../labs/ingest/failure-remediation/run.py)와 [파이프라인](../../../labs/ingest/failure-remediation/remediate.console)의 합성 메시지와 시각, [새 실행기](../../../labs/ingest/failure-remediation/confirm152/record.py)의 복제·재생과 응답 저장을 대조했다. 이름 `u0` 등은 순번으로 생성한다. `user=kim`은 별도 모의 입력 한 건이다. 외부 데이터셋 또는 실제 사용자 활동의 표본이 아니다. 로컬 노드와 인덱스 식별자는 이 회차에서 생성됐다. 원응답에서 인증 헤더·일반적인 비밀값 접두사·사용자 홈 경로와 클라우드 주소 표식을 점검했으며 일치하지 않았다. 제3자 화면 `ingest-streams-data-quality.jpg`는 다른 `logs-lab.syslog-default`의 120·35건이다. 당시 요청과 응답이 없고 해당 실험의 입력으로 증명할 수 없어 두 원고에서 사진과 관련 숫자만 뺐다. [원파일과 출처 기록](../asset-sources.md)은 보존한다. 파일 자체의 공개 권한, 저장소 전체 권리, 최종 사이트 번들의 포함 여부는 별도 심사다. 기존 화면을 다시 쓴다면 이 범위의 V07은 보류한다.
- V11 ingest/02-where-to-parse.md 수집 글은 한영 모두 외부 링크 51종 62회다. 한국어와 영어 사전 계획, 재현 안내와 후속 실험을 두 언어에서 모두 열 수 있게 연결했다. 기존 절 제목·코드 블록과 핵심 판단은 그대로다. 실제 화면 검사 결과는 해당 커밋의 PR 본문에 남긴다.
