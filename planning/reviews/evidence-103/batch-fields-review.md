# 데이터 설계 06 한영 검토

검토 시작 2026-12-21 20:30:56 KST

## 수정 전 계획

기준 44d8138d08a7d4893e116b886c0691d8957504a0의 한영 원문을 실험 코드와 결과, Elastic 공식 문서에 대조한다. 한도에 포함되는 매퍼와 실험이 센 필드를 구분하고, 쓰기 응답에서 실제 검색과 재처리까지 이어지는 판단을 두 언어에 맞춘다. 배포와 구독 조건 및 자료로 확정하기 어려운 동작을 구별한다.

## 독자 질문과 인접 판단

- V02 data/06-mappings-and-fields.md 운영자는 201을 받은 로그를 재처리할지, 필드 한도를 올릴지 결정한다. 첫 질문은 실패 저장소로 갔는가, 두 번째는 일반 저장소에 들어간 문서의 필수 키가 검색되는가, 세 번째는 새 키가 계속 생기는 입력인가다. [컬렉션 계획](../../collections/01-data-design.md)은 05까지 구체화돼 있어 [개요](../../../src/content/docs/data/index.md)의 06 범위와 FAQ 두 항목을 기준으로 삼았다. 03의 원문 재구성, 04의 namespace 분리 비용은 별도 판단이다. 05의 보존 기한 안에 원문을 복구할 수 있는지 확인하고, 07의 시계열 dimension 선택과 쓰기 가능 시간은 여기서 결정하지 않는다. 수집 02·06의 재처리와 모니터링, 변경 04의 적용 시점으로 이어진다. 병합과 메모리 장애가 겹쳤다는 사실만으로 운영 07의 노드 이탈 원인을 정하지 않는다.
- V06 data/06-mappings-and-fields.md [코드](../../../labs/data/mappings-and-fields/run.py)와 [A부터 D까지의 결과](../../../labs/data/mappings-and-fields/results/)를 대조했다. A는 n + 100 한도에 숫자 n개와 시각을 쓴다. 51,217,408바이트는 50,017 KiB다. 같은 추정치 300개의 합은 약 14.31 GiB다. 17개 구성과 실제 점유량은 미확인이다. B의 498개와 702개는 1,200개와 맞는다. 실험에 없는 내장 logs template의 수용량 비교를 삭제했다. C의 997·999·4는 multi-field를 제외한 수다. 첫 오류 하나와 표본별 일치 건수만 남아 개별 거부나 누락 원인을 단정하지 않았다. D는 하위 필드 포함 30개에 객체만 7개에서 0개로 줄었다. [9.6.0 두 회차](../../../labs/replay/results/mapping.json)의 생성과 첫 요청 합은 동적 1,131.46·1,037.86 ms, 사전 정의 1,088.54·893.66 ms다. 다중 노드 지연과 운영 한도는 추정하지 않았다.
- V10 data/06-mappings-and-fields.md 201을 전부 성공으로 집계하면 실패 저장소에 있는 문서를 놓친다. 반대로 201을 전부 재전송하면 이미 수집된 문서가 중복될 수 있다. 항목별 응답과 필수 키 조회를 분리했다. 한영 원고 검토이며 외부 심사와 실제 독자 평가는 미확인이다.

## 공식 근거와 한계

[한도](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit), [실패 저장소](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store), [logsdb 구독 조건](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure), [dynamic](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dynamic)을 확인했다. Basic 실측과 synthetic 원문 재구성을 구별했다. 9.7 이전에 생성한 columnar의 필드 유실 예외는 문서 근거다. 모든 구독 등급과 Serverless를 실측하지 않았다.

[flattened](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)의 타입별 색인, [객체 배열](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/array)의 교차 일치, [subobjects](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/subobjects)의 자동 평탄화와 nested 제한을 반영했다. [Fleet](https://www.elastic.co/docs/reference/fleet/data-streams)의 선택적 namespace 범위, [template 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template), [필드 타입](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps)을 대조했다. 도입 버전 또는 GA 시점이 해당 문서에서 확인되지 않은 표기는 삭제했다. 설치 버전별 Fleet 구성을 재현하지 않았으며 예시 API와 기존 대량 실험은 다시 실행하지 않았다.

검토 종료 2026-12-21 20:34:08 KST

## 편집 후 독립 대조 · 2026-12-21

한국어 49fae06과 영어 99bb685를 대조한 뒤 38e5d6a와 f60ca71에서 다시 심사했다. [첫 실험](../../../labs/editorial-103/keep-matches/)은 새 노드 두 개에서 순차로 같은 51개 요청을 실행했다. 매핑과 세트, 검색별 ID가 두 회차 모두 같았다. 과거 실험 재현이나 성능 시험으로 세지 않았다. [기록](records.tsv)에서 회차별 Git 객체를 확인할 수 있다.

- V01 data/06-mappings-and-fields.md main 8261b4a와 Draft 44d8138에서 [기준 대조](project-v1.md)의 49개와 54개 차이, 출처·용어·양쪽 문체 기준, 본문과 코드의 권리 구분을 재확인했다. 열린 #101·#102와 편집 파일이 겹치지 않았다. [한국어 목차](../../../src/content/docs/data/index.md)와 [영어 목차](../../../src/content/docs/en/data/index.md), 해당 원고와 실행 기록을 열었다. 공개 시점의 권리 표시는 다시 확인한다.

- V06 data/06-mappings-and-fields.md 과거·신규 두 ID 모두 필수 키로 일치해야 복구 완료다. 원문에 7이 남아도 한도 변경만으로 0건, 다음 쓰기에서 new만, 재처리 뒤 두 ID였다. 일반 색인 한 건의 실패 저장소 전송 여부를 이 실험으로 판정하지 않는다.
- V10 data/06-mappings-and-fields.md 책임자는 한도 상향만으로 복구 시간을 줄일 수 있다고 볼 수 있다. 새 문서 한 건만 검사하면 기존 누락을 놓친다. 운영 담당자는 전체 재처리로 중복이나 최신 값 덮어쓰기가 생길 수 있다고 반론할 수 있다. 보존 원문이나 버전 비교가 불가능하면 재전송을 보류한다. 모든 과거 ID가 필수 키로 이미 일치하면 재처리 권고를 철회한다.

[이번 출처와 해시](batch-fields-sources.tsv). C05는 1-6의 매퍼 산정, 실패 저장소의 응답과 원문 조건까지 대조했다. C07은 [자체 관리형 구독표](https://www.elastic.co/subscriptions)의 Logsdb indices for logs와 Synthetic _source for logsdb indices에서 각각 Basic 포함과 Enterprise 표시를 확인했다. columnar 모드의 한도 초과 시 값 유실과 dynamic false의 생성 버전 예외는 서로 다른 조항이다. C27은 본문의 키 표본과 복구 결과를 구분하고 표 앞에 입력 확인과 원복 기준을 남겼다.

[첫 독해](batch-fields-first.jsonl)와 두 번째 모두 영어 단답은 입력 점검 질문에 N, 설명형은 Y였다. 최종 한국어 자유 응답은 입력 점검을 찾았지만 해결책이 빠졌다고 답했다. 원고에는 키를 값으로 옮기는 조치가 있다. C26은 재개한다. 한도 변경 절의 [별도 응답](batch-fields-reader.jsonl)은 한영 6개 모두 기대와 일치했다. 실제 독자 검증은 남았다.

기능 단계와 버전별 예외(C06·08·43), 과거 대량 입력의 항목별 원본과 지표 분모(C13·15), 문장별 근거와 모든 링크·수치(C21·42·44·45), 문체(C47)를 보류한다.
두 모델의 형식도 달라 오답 원인은 단정하지 않았다. [질문과 근거 문장](section-questions.tsv) 및 [핵심 판단 시험](../../../labs/editorial-103/reader/transfer/)은 별개다. V03의 전 경로와 종료 과제, V04~05의 과거 실험과 원전, V07~09의 공개 범위·문체·독해, V11의 전체 교차 검증은 추가 확인이 필요하다. 두 언어의 콘솔 명령과 본문 외부 주소 집합은 일치했다. 최종 승인 보류.
