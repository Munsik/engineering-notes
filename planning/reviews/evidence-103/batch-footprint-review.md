# 데이터 설계 03 · 로그 저장 방식을 바꿀 조건

2026-12-21 · 872c6d0 · [한국어](../../../src/content/docs/data/03-storage-footprint.md) · [영어](../../../src/content/docs/en/data/03-storage-footprint.md)

- V02 data/03-storage-footprint.md 보관 기간을 늘리려는 로그 운영자가 이미 압축을 쓰면 얼마나 더 줄일 수 있을까? 원문을 읽는 프로그램도 그대로 쓸 수 있을까? CPU 여유도 생길까? 01의 저장 구조와 02의 병합 전후 차이에 현재 codec이라는 조건을 더해 기존 글을 개정한다. 새 글이나 비용 예측은 필요하지 않다. 이전 측정의 사후 검토다.
- V03 data/03-storage-footprint.md [한글](../../../src/content/docs/data/index.md)과 [영문](../../../src/content/docs/en/data/index.md)의 03 목록, 용량·Basic 질문의 도착점을 대조했다. 저장 구조에서 출발해 설정별 손실을 판단하고, 실제 codec과 source 모드, 문서당 바이트와 소비자 출력 차이를 한 장에 기록한다. 샤드 부하와 보관 계층 선택은 04·05에서 다룬다.
- V06 data/03-storage-footprint.md 프로그램이 원래의 키로 값을 찾고 객체 쌍을 유지할 수 있어야 한다. 두 버전의 fidelity.json에서 logsdb의 links는 입력과 동일해도 service.name 키는 service 객체 아래로 이동했다. 배열 보존만으로 통과시키면 이 차이를 놓친다. 소비자 출력과 운영비는 모두 미확인이다.
- V10 data/03-storage-footprint.md 책임자가 디스크 예산에서 65%를 빼자고 해도 기존 압축을 기준으로 바꾸면 44.8%다. 실무자가 vCPU 수로 집계 차이를 설명해도 같은 장비의 다른 회차에서 순서가 뒤집힌다. 특정 원인과 일률적 절감률을 빼고 표본·회차를 밝혔다. 두 관점은 편집 검토이며 외부 승인에 해당하지 않는다.

## 재집계와 반례

[실험 코드](../../../labs/data/storage-footprint/run.py)와 [저장된 원본](../../../labs/data/storage-footprint/results)의 9.5.5와 9.6.0 raw_run1.jsonl, raw_run2.jsonl을 다시 열었다. 각 파일 4개 입력 × 5개 설정이 중복 없이 있고 80행 모두 docs는 30만 또는 10만, store_after_fm은 disk_usage.store_size_in_bytes와 일치한다. 병합 뒤 바이트를 병합 전 docs로 나눈 값의 회차 간 상대 편차 절댓값은 1회차 기준 최대 0.860%와 0.206%였다. 제품을 새로 실행한 횟수에 넣지 않는다.

9.6.0 2회차 base의 std, std-bc, logsdb는 각각 100437396, 64029970, 35369642바이트다. 1에서 후보와 기준의 비를 빼면 64.8%와 44.8%다. 같은 버전 hicard의 std와 logsdb CPU 시간은 천 건당 38.7/33.9에서 29.3/32.0 ms로 뒤집혔다. 9.5.5 hicard의 range_terms_agg도 13.1/11.1에서 5.5/10.5 ms로 바뀌었다. Hosted 9.5.5의 세 필드 입력 range40 서버 took 중앙값 6/6 ms를 로컬 클라이언트 경과 시간과 합치지 않았다. [기본값 재검산](../../../labs/editorial-103/defaults/verify.py)은 각 17개 요청을 두 회차 모두 확인했다.

## 기획과 출처

C05 · [기획 1-3](../../collections/01-data-design.md)의 Logs data streams는 새 스트림의 기본값과 최대 60%, Configure는 정렬 예외와 구독별 원문 저장, Enable은 기존 @custom 덮어쓰기 경고를 뒷받침한다. _source의 arrays와 all 적용 단위, Columnar의 객체 배열과 검색 제약, _disk_usage의 구조별 추정 범위를 구분했다. [Search Labs의 9.5 도입 설명](https://www.elastic.co/search-labs/blog/elasticsearch-columnar-storage)과 LogsDB GA의 65%는 같은 공급사 자료다. 실제 입력 규모와 메시지 길이는 초기 기획과 다르고 객체 배열 비율별 비용은 재지 않았다.

[자체 관리형 구독표](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf) 39쪽 각주 15의 8.17 이후 Enterprise 조건과 9.5.5 LogsdbLicenseService 44~54·85~109행, LogsdbIndexModeSettingsProvider 182~196·438행 이하의 용도 및 시작일 예외를 대조했다. ProjectMetadata의 retrieveIndexModeFromTemplate은 data stream template이 없으면 null이다. Hosted나 기존 계약에 대한 개별 판정은 하지 않는다.

[릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch) #161944와 본문에서 연결한 9.6.0 StringColumnOptions의 512 KiB, DictionaryPolicy의 90%·20%, ColumnarDocValuesFormatSelector의 생성 버전 조건을 확인했다. 특정 필드의 인코딩은 미관측이다.

C47 · 한영 모두 현재 압축 방식이 다른 상황에서 출발해 원문 소비 결과가 다르면 전환을 멈추도록 고쳤다. 도입과 실험 뒤에 각각 판단 링크가 있고 두 언어에 em dash가 없다.

C13 등 최종 재심에는 Basic과 일반 index 생성 응답, Hosted 9.6.0 주석의 원본 응답, 개별 지연 표본이 없는 한계를 반영한다. 모든 기능·출처·권리·성능·독해·화면 검토 완료로 처리하지 않는다.

## 통합 재심 · 2026-12-21

[추가 시험](../../../labs/editorial-103/ids-and-source/README.ko.md) [3b2e86b](https://github.com/Munsik/engineering-notes/commit/3b2e86b36a6b2c281aa28abbcb77e6cdf39aa63b) · [출처별 버전과 해시](batch-footprint-sources.tsv) · 초안 [6472571](https://github.com/Munsik/engineering-notes/commit/647257142bb85c2705815601156afab034383b53) / [92a761c](https://github.com/Munsik/engineering-notes/commit/92a761c5d009381bead29c6b0faf1b40e09d2f33) · 재심 [172e6e0](https://github.com/Munsik/engineering-notes/commit/172e6e08ef64e2a2688d7366a346318adce64c4a) / [4029f3b](https://github.com/Munsik/engineering-notes/commit/4029f3bd65c98fc92103973f7b4128663fbe73a1)

기존 80행의 재계산과 분리해 standard 인덱스에서 실제 GET 응답을 대조했다. keyword 두 필드 모두 b,a,b를 입력했다. 두 회차 모두 stored는 원래 값, synthetic은 둘 다 a,b였다. route 필드만 all로 보존하면 tags는 a,b여서 두 필드가 모두 같아야 하는 프로그램의 전환을 보류한다. logsdb의 기본값 arrays나 columnar에 대한 결과로 확대하지 않는다. 과거 Basic 관측과 기본 정렬의 제목을 해당 시험으로 한정하고 기존 진입 주소를 유지했다. Java 세 곳의 줄 번호는 태그가 고정된 원본의 행을 직접 확인했다.

첫 발췌 문항 6개는 기호가 일치했다. 배열 순서가 바뀌어 프로그램이 잘못 동작할 때 전환을 보류할지 묻는 첫 단답은 양쪽 모두 N이고 근거를 요청하면 Y였다. 첫 문장에 잘못된 프로그램 출력과 보류 조건을 함께 적었다. 재심 단답은 한국어 Y, 영어 N이었다. 설명을 요청하면 모두 Y였다. 자유 응답은 양쪽 모두 앱 출력 비교를 제안했지만 이미 압축을 쓰는 예산의 분모를 구체적으로 설명하지 못했다. C26을 다시 열었다.

[첫 응답](batch-footprint-first.jsonl)과 [재심 발췌 응답](batch-footprint-reader.jsonl)을 구분한다. [질문과 판단 근거](section-questions.tsv)의 재심 답 기호는 6/6건이 일치했다. [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [이유 포함](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 별도로 대조했다. 같은 모델로 같은 질문을 검토한 결과다. 실제 초독자 시험과 새로운 독립 표본은 미확인이다.

2024~2026년 관련 연구를 검색했으나 이 예제와 설정·분모가 맞는 독립 연구로 효과를 확인하지 못했다. 공급사 자료와 실험의 한계를 유지한다. 로컬 빌드에서 양 언어의 320px와 1,280px 본문, 표, 핵심 판단 이동과 언어 전환을 확인했다. 해당 본문에 예측·초기화 위젯은 없다. 외부 실습과 실사이트는 미확인이다. V02·03·06·10만 위 근거 범위에서 대조했다. 최종 승인은 보류한다.

## 2026-12-22 요점 재심

- V01 data/03-storage-footprint.md main 8261b4a와 PR 7dcc2f1의 출처·문체·용어·보안 지침은 같았다. PR은 공통 49개에 독자 관련 5개를 더했다. 두 언어의 색인, 본문, 컬렉션과 열린 #101·102의 변경 경로를 대조했다. 본문 CC BY 4.0과 코드 MIT 및 제3자 예외를 유지하며 공개 시점에 다시 본다.
- 기존 V02·03·06·10은 위 질문과 경로, 아래 반례 범위에서 유지한다. V04·05·07·08·09·11 전체와 C26은 미결이다. [출처 대조](batch-footprint-sources.tsv)는 문서 해시와 저장소 객체를 기록한다. [릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch) 대조와 링크 확인만으로 모든 인용이나 배포별 기본값을 확정하지 않았다.

기본 압축과 이미 best_compression인 경우의 분모를 풀었다. [원본 1](../../../labs/data/storage-footprint/results/9.6.0/raw_run1.jsonl)과 [원본 2](../../../labs/data/storage-footprint/results/9.6.0/raw_run2.jsonl)에서 base 설정당 30만 건의 병합 후 저장량을 읽고 100 × (1 − logsdb / 기준)을 재계산했다. std 대비 64.7753·64.7844%, std-bc 대비 44.7818·44.7608%다. 절대 편차는 각각 0.0091·0.0210%p다. 정렬과 원문 방식도 달라 압축 하나의 효과나 청구액에 적용하지 않는다.

[압축 방식의 index.codec](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)과 [합성 원문 변경과 보존](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field), [keyword의 Synthetic source](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)를 대조했다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)에서 logsdb와 해당 합성 원문은 별도 행이다. Trial 결과를 Basic으로 확대하지 않는다. 과거 logsdb에서 DNS 순서가 보존됐다는 반론은 타당하다. 새 standard 시험의 keyword 두 필드에 한정하면 두 필드의 집합은 같았지만 첫 값은 bb → aa → ba → bb였다. 두 번째 필드의 첫 값을 사용하지 않는 앱은 첫 필드만 보존해도 이 기준을 만족한다. 실사용 앱 오류는 관측하지 않았다.

첫 자유 응답은 현재 설정에 적용할 수 있는 절감률을 제시하지 못했다. [한국어](https://github.com/Munsik/engineering-notes/commit/44c7f5227a3edb6eceb7111955ee11050b29dc9b)와 [영어](https://github.com/Munsik/engineering-notes/commit/c1aadd372244970b24b90c395fb15300a75992a4)에 64.8%를 그대로 예산에 쓰지 말라는 조건을 추가했다. 재시험에서 한국어는 같은 입력의 재측정, 영어는 codec 확인을 제안했으나 영어가 예산 적용 여부를 명확히 답하지 않았다. 배열 순서로 앱이 깨질 때 보류할지 묻는 단답은 두 차례 모두 한국어 Y와 영어 N, 근거 포함은 모두 Y다.

[이번 계획과 원본](../../../labs/editorial-103/first-value-and-counts/README.ko.md)에서 격리한 9.6.0 노드 두 개의 판정값 차이는 없었다. [한글](https://github.com/Munsik/engineering-notes/commit/9df8499399691e77e3a020be207bf622ab16084f) · [영어](https://github.com/Munsik/engineering-notes/commit/edcf395c0dfcebd7aec23c86b1c803ead04aa2f8) · [최종 요점 질문](section-questions.tsv) coverage35-footprint · [응답](coverage35-footprint-reader.jsonl). 핵심 판단에서 굵게 표시한 기호를 빼고 지시문, 본문, 질문을 빈 줄로 이어 [발췌 시험](../../../labs/access/review/read.py)의 capture로 실행했다. 추가 질문의 선택과 근거 6/6이 맞아도 기존 단답 불일치를 상쇄하지 않는다. 모델과 응답 형식이 함께 달라 원인을 특정할 수 없다. 실제 초독자는 미확인이다.

[예산 문구 수정 전 응답](coverage35-footprint-initial.jsonl)은 자유 응답, 단답, 근거 포함 순서로 각각 한영 두 건이다.

Chrome 한영 320px·1280px에서 각각 표 11개의 마지막 열과 도식 한 개, 언어 전환, 도입과 결과의 이동, 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침은 없었고 390px에서도 요점을 읽었다. 본문에 예측·초기화 위젯은 없다. 외부 실습과 실사이트의 확인은 별도다.

## 2026-12-22 · 배열이 같아도 키를 찾지 못할 때

[한국어와 번역 기준](https://github.com/Munsik/engineering-notes/commit/0a45057f33556af1f1152f4cc6c9141194e8f1a6) · [영어](https://github.com/Munsik/engineering-notes/commit/6973b47ed8ef9858d9cfabf9d907c0c193a6541b). 착수본 e45fc9e의 한영 해시와 색인, main 8261b4a의 49개 및 PR의 추가 5개 항목, 문체·용어·출처와 권리 기준을 대조했다. #101·102와 공유 트리의 다른 원고는 건드리지 않았다. 본문 CC BY 4.0, 별도 코드 MIT, 제3자 자료와 상표 예외는 발행 시 다시 확인한다. [새 비교와 원본](../../../labs/editorial-103/keys-and-senders/README.ko.md)은 출처 1624의 합성 입력으로 별도 노드에서 두 번 실행했다. 기존 결과의 재집계와 구분한다.

- V08 data/03-storage-footprint.md [기획 1-3](../../collections/01-data-design.md)과 두 언어의 도입, 표, 판단 기준을 각각 다시 읽었다. 02에서 병합 조건을 맞춘 로그 운영자가 보관 기간을 늘리기 전에 현재 압축 대비 절감률과 앱 호환성을 함께 따지도록 고쳤다. 첫 원소로 경로를 고르는 앱은 가정이다. 제품에서 확인한 것은 GET 문서와 그 값을 읽는 코드의 결과다. 영어는 압축 기준과 전환 보류를 별도 문단으로 나눠 한국어와 같은 조건을 유지했다. 기존 05·47 근거는 유지한다.

운영 책임자가 64.8%를 예산에 넣으려 한다면 [9.6.0 원본](../../../labs/data/storage-footprint/results/9.6.0)의 raw_run1·2에서 base의 store_after_fm을 docs로 나눈다. std, std-bc, logsdb 순으로 334.897·213.637·117.966과 334.791·213.433·117.899바이트다. 반올림 전 기준으로 기본 압축 대비 64.7753%와 64.7844%, 기존 압축 대비 44.7818%와 44.7608%다. 각각 회차 차이는 약 0.0091%p와 0.0210%p다. 다른 입력으로 절감액을 약속하지 않는다.

실무자가 배열만 맞으면 된다고 가정해 [합성 원문 변경과 보존 옵션](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field), [keyword 중복과 정렬](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword), [LogsDB 설정](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)을 12월 22일 다시 확인했다. 자체 관리형 구독표 각주 15와 Trial 시험을 구분한다. standard의 원문 저장, 합성, 합성에 arrays 추가 순으로 첫 값과 최상위 키를 읽으면 (b, shop), (a, 없음), (b, 없음)이 두 번 같았다. 마지막 설정도 shop이 객체 안에 있어 기존 코드의 조회는 실패한다. 앱이 중첩 구조를 처리한다면 실제 출력을 대조해 재심한다. 모든 매핑이나 운영 앱에 일반화하지 않는다. [출처 대조](batch-footprint-sources.tsv)

[기존 질문](../../../labs/editorial-103/reader/transfer/scenarios.tsv)에서 앱 동작이 깨진 경우의 보류 여부는 한국어 단답 Y, 영어 N이었다. 설명형은 둘 다 Y였다. 예산 자유 응답에서 영어는 64.8%를 거부했고 한국어는 재측정 절차만 답했다. [추가 문항](coverage39-footprint-reader.jsonl)은 전환 보류, 예산에 그대로 적용, 운영 앱 처리 시간에 관해 두 언어 모두 Y/N/U였다. C26은 유지한다. Basic과 Hosted의 과거 개별 원본, 배포별 기능 상태, 전체 인용과 반복 범위 C06·08·13·21·42·43·44도 미결이다.

[직전 단답](https://github.com/Munsik/engineering-notes/blob/e45fc9eceb65e28d8b672633ba0ce1be66a8adf6/labs/editorial-103/reader/transfer/responses.jsonl)과 수정 후 결과를 분리했다. [출력 형식 대조](../../../labs/editorial-103/reader/transfer/format39.md) 두 회차 모두 같은 모델·질문의 영어 답은 열거형 지정 시 N, 생략 시 Y였다. 한국어는 모두 Y다. 실제 독자의 답은 없다.

로컬 빌드에서 한영 320·1280px 일반 진입, 언어 전환과 #key-takeaway 직접 진입을 확인했다. 페이지 가로 넘침은 없었다. 390px에서도 요점 영역을 확인했다. 이 글에는 예측·초기화를 조작하는 실습이 없다. 표 11개와 Mermaid 도식 1개를 확인했다.

### 2026-12-23 · 비어 있는 첫 자리

[한국어와 번역 기준](https://github.com/Munsik/engineering-notes/commit/54b988ee81d68c9cc8fd12aea228c0331af9a709) · [영어](https://github.com/Munsik/engineering-notes/commit/87e0387ba7b929e5b748546ac3db80f48b539186) · [실행 전 계획](../../../labs/editorial-103/recovery-and-arrays/plan.ko.md) · [원본 1630](../../../labs/editorial-103/recovery-and-arrays/README.ko.md)

- C08 · [1-3](../../collections/01-data-design.md)의 확인 목록을 [출처표](batch-footprint-sources.tsv)와 대조했다. 329의 Availability에서 새 logs-*-* 기본 적용과 8.x 업그레이드 당시 기존 스트림 유무를 구분한다. 330은 logsdb의 arrays 기본값과 host.name·@timestamp 정렬을 설명한다. 정렬 목록을 직접 쓰면 시각 매핑이 있어도 정렬에 자동 추가되지 않는다. 1631의 필드별 방향에 맞춰 그룹 안의 최신순이 필요할 때 마지막에 @timestamp desc를 두도록 보완했다. 검색 결과의 순서를 보장하지 않는다. 362의 columnar와 logsdb_columnar는 preview다. 1380 각주 15의 8.17 이후 Enterprise 조건과 Basic의 원문 저장 사례를 구분한다. 이전 Basic·Hosted 요청 원본과 codec의 내부 알고리즘 적용 버전은 확인 필요다.
- 999의 9.6.0 raw_run2에서 base 300,000건의 병합 후 바이트는 std 100,437,396, std-bc 64,029,970, logsdb 35,369,642다. 1에서 후보/기준을 빼면 각각 64.8%와 44.8%다. 공식 글의 최대치나 다른 기준의 절감률을 예산에 대입하지 않는다. hicard 1,000건당 CPU 시간은 std/logsdb 순으로 1회차 38.7/33.9 ms, 2회차 29.3/32.0 ms로 순위가 바뀌었다. 기존 측정 재검산이며 1624의 키 구조 비교도 저장 응답으로 확인했다.
- 392의 null_value, 395의 synthetic_source_keep와 1630의 stored·synthetic·kept를 비교했다. 새 자체 관리형 9.6.0 Trial 노드마다 standard 인덱스 세 개에 같은 합성 문서 한 건씩을 썼다. 입력의 첫 자리와 길이는 (null, 3), GET 결과는 각각 (null, 3), (b, 2), (null, 3)으로 두 회차 편차가 0이다. 기본 합성에 null_value를 지정하지 않았다. logsdb 기본값으로 일반화하지 않는다.
- 책임자가 중복도 없고 정렬도 같다고 해도 빈자리를 빼면 미지정이 b 배정으로 바뀐다. 실무자가 모든 필드를 보존하자고 해도 위치를 무시하는 앱이라면 이 반례의 영향부터 확인한다. all의 저장 비용과 실제 배정 처리는 미측정이다. 앱 출력과 현재 설정 대비 비용이 확인돼야 재심한다.
- V08 data/03-storage-footprint.md · 기존 근거를 재검토했다. 한영 도입의 보관 기간과 현재 압축 기준을 유지했다. 정렬 설정과 원문 보존 조건, GET 관측과 가상 앱의 예상 결과를 각 언어에서 나눠 읽었다. [모델 응답](section44-footprint-reader.jsonl)과 [문항](section-questions.tsv) section44-footprint의 빈자리 유지 N, all에서 복원 Y, 저장량 두 배 U는 한영 6/6 근거까지 일치했다. 기존 영문 요점 단답의 오답과 새 본문 시험은 별개다. 실제 독자, C06·13·21·26·42·43·44 및 V04·05·07·09·11은 미확인으로 남긴다.

04:33:43~04:37:02 두 글의 최종 원고를 합쳐 빌드하고 링크 251쪽, SEO 250쪽, 번역과 저장 응답 검사를 마쳤다. 로컬에서 한영 각 320·1280px 일반 진입과 언어 전환, 요점 링크와 직접 진입, 도식 1개와 표 11개의 마지막 셀을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 직접 읽었다. 별도 조작형 웹 실습은 없으며 실제 독자와 실사이트는 미확인이다.

## 2026-12-24 · 한영 재심

압축 전제와 앱 호환성을 따로 심사한다. 30만 건의 base에서 보관 기간 두 배의 primary 필요량은 std 대비 70.4494·70.4312%, std-bc 대비 110.4363·110.4784%다. 첫 IP가 보존돼도 점을 포함한 최상위 키 조회가 달라진다. 중첩 키를 읽는 앱의 실제 출력이 같으면 이 이유만으로 보류하지 않는다. [검산·독해·화면](batch64-review.md)에서 V02·03·06·08·10의 개정 범위와 V04·05·07·09·11의 확인 한계를 구분한다. C26을 보류한다.

## 2026-12-24 · 저장 방식과 무수신 경계 재심

- V11 data/03-storage-footprint.md 두 언어에서 8.x 업그레이드 예외, GET의 mode·codec·source·sort, Basic과 Trial, 32,766바이트 초과 시 판단 보류, 서비스 키 변경과 저장 비용 분모를 확인했다. 320·1280px에서 일반 진입과 언어 전환, 두 요점 링크와 직접 진입, 표와 그림을 확인했다. 조작형 실습은 없다. 실제 독자와 최종 승인은 미확인이다. [범위와 반론](batch88-review.md).

## 2026-12-25 · 원문 복원과 수신 기록 재심

- V11 data/03-storage-footprint.md · std-bc 대비 44.8%·52.4%, z 10ms와 a 90ms의 짝, 앱 오동작 시 보류와 반대 조건을 대조했다. 영어 단답 형식과 자유 응답에 따라 판단이 달라 C26·V09를 유지한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch101-review.md).

## 2026-12-25 · 원본 범위와 요점 판정 재심

- V07 data/03-storage-footprint.md · 입력은 `loggen.py`의 합성 데이터(seed 42, 고객 데이터 미사용)이고 파생값(`raw_run*.jsonl`, summary.csv)과 생성 코드(summarize.py, run.py, fidelity.py)가 저장소에 있다. 그림은 Mermaid뿐이고 PNG·스크린샷·제3자 화면이 없다. [111회차](batch111-review.md)
- V09 data/03-storage-footprint.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 31b 진단이 한영 Y로 두 회차 같고 31b 설명형과 gemma4:latest 자유 단답도 한영 Y다. gemma4:latest 제한 응답의 영어 N은 불일치로 기록한다. 320·1280px 일반 진입과 직행을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 data/03-storage-footprint.md · 2026-12-26 Elastic 원문 15개와 v9.6.0 소스 3개를 다시 받아(모두 200, 111회차 해시 기록이 있는 13개 동일, raw 소스 L85–86·L112·L58–60 확인) 정의·의무(logsdb 8.17 GA·9.0 새 스트림 기본, columnar 9.5·9.6 preview, 구독표 각주 15·Hosted 각주 13의 synthetic Enterprise, codec LZ4·ZSTD 병합 후 적용, _disk_usage 7.15 experimental)와 구현 동작(사전 512 KiB·0.9·0.2, 생성 버전 조건, 라이선스·템플릿 정렬 소스, 9.6.0 Trial·Basic 시험)을 효과 주장과 나눴다. 공급사 절감률 60%·65%·77%(75%)·28%는 각 출처와 비교 기준에 귀속되고, 8.17·8.15 문서에는 수치가 없으며 65%(2024-12)→8.19/9.1 블로그 약 16% 추가→77%(2026-04)가 모두 Elastic 자체 벤치마크임을 확인했다. 자체 절감률·지연·CPU는 9.6.0 2회차 합성 데이터 4종에 한정되고, trace.id 문장은 base·hicard 네 설정 17.4MB 측정 범위로 맞췄다. 2023–2026 동료 심사 연구 중 LogGrep(EuroSys'23, ES 7.8.0 기본 설정)과 μSlope(OSDI'24, ES 8.6.2)는 기본 설정 기준 비교라 분모 의존과 같은 방향이고, LogShrink(ICSE'24)·LogCloud(PVLDB'25)는 범위 밖이며, logsdb·synthetic·정렬을 독립 평가한 연구와 반대 결과는 찾지 못했다. 프리프린트는 근거로 쓰지 않았다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [130회차](batch130-review.md)

## 146회차 독립 반복

- V05 data/03-storage-footprint.md [입력](../../../labs/data/storage-footprint/confirm146/inputs.py)과 [철회 조건](../../../labs/data/storage-footprint/confirm146/PLAN.md)을 먼저 확정했다. 시드 42로 Bulk 본문과 기대 건수, 집계 상위 값, 오류 문서의 trace.id 집합을 재생성했다. 두 버전에서 각각 20개 조합을 정순과 역순으로 한 번씩 실행했다. 5,000개씩 보낸 생성 1,600만 건의 모든 201과 실패 샤드 0, 병합 전후 문서 수와 병합 후 세그먼트 1개, 저장 바이트와 디스크 분석의 일치를 확인했다. [회차별 저장량](../../../labs/data/storage-footprint/confirm146/storage.tsv)과 [보관 기간 계산](../../../labs/data/storage-footprint/confirm146/retention.tsv)을 다시 계산했다. [실행별 차이와 철회 조건](batch146-review.md)을 함께 확인했다.
- V11 data/03-storage-footprint.md 한영 표의 모수와 시간 범위, 버전과 구독 조건을 대조했다. 핵심 판단과 기존 독해 기록을 유지했다.
