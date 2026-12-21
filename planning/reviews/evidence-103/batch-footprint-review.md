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
