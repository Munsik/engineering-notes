# 수집 05 · 수집률을 확정해도 되는가

검토 원고는 `src/content/docs/ingest/05-count-reconciliation.md`와 `src/content/docs/en/ingest/05-count-reconciliation.md`다. 2026-12-21 09:59:18 KST에 Mac에서 시작했다. 기준은 PR #100의 `7e5f1635499ebe14d3c241d40497e5e8c2a252d2`이다. 줄 번호는 수정 후 파일의 KO / EN 순이다. 기존 실행 원본을 다시 읽는 사후 검토다. 아래 판정 근거는 독립 검토를 위한 제안이다. 사전등록과 외부 전문가 승인, 신규 제품 실행을 주장하지 않는다.

## 독자와 결정

수집 담당자가 하루 마감 때 소스 측에 보고할 수집률을 결정한다. “송신과 저장이 10건씩이면 다 받았나?”, “송신 중 오류가 있었으면 분모를 어떻게 잡나?”, “하루가 지나 도착한 로그와 중복은 어떻게 구분하나?”, “DLQ가 비었으면 모든 필드를 검색할 수 있나?”를 함께 풀었다.

- 입구는 수집 03의 재전송·버퍼와 04의 UDP 장애 시험이다. 가장 가까운 04에서 수신기 손실을 좁히는 실험의 같은 두 원본을 읽었다. 05는 두 회차의 송신 ID와 검색된 고유 ID를 다시 세어 보고서의 분모와 누락을 결정한다. 수집 02는 실패 라우팅을, 데이터 설계 07은 TSDS의 시각·dimension 충돌을 맡는다. 같은 판단을 담은 기존 글을 고쳤고 별도 원고를 만들지 않았다.
- 산출물은 실행과 소스를 구분한 송신 성공 ID, 구간·시간대·재집계 시각, 고유 수신 ID, 누락 목록과 초과 복사본, 미복구 이유를 담은 대조 기록이다. 정상 문서와 실패 기록은 단순 합산하지 않는다. 송신과 수신 집합이 일치하고 마감 조회가 완전할 때 해당 구간의 도착률을 확정한다. 필드 검색 가능 여부는 별도다.
- 원본 ID가 없으면 허용 오차에 따른 이상 구간만 찾는다. 송신 오류 때문에 성공 목록을 복원할 수 없거나 query가 부분 결과라면 확정을 미룬다. 무수신·적체는 수집 06, 대조 작업과 알림 누락은 탐지 01로 넘어간다. 새 목적이 없으면 대조 기록 보관으로 종료한다.

## 한영 독해와 반론

- KO 13–27 / EN 10–24를 각각 읽었다. 기존 첫 문장은 10 대 10으로 예측을 묻고 곧바로 고유 순번 해법을 주었다. 양쪽 모두 마감 보고를 결정하게 한 뒤 확인 기록을 고르도록 수정했다. 정정 이력과 단일 aside(330–337 / 327–334)는 그대로 뒀고 118 / 115에서 연결했다.
- 업무 책임자의 반론으로 “보고가 급한데 10건이 조회되고 실패 큐도 비었으면 정상으로 처리하면 안 되는가”를 검토했다. 95–118 / 92–115에서 누락 1·10과 초과 4 두 건이 상쇄된다. 309–324 / 306–321에서 문서 8개를 모두 저장하고도 정수 필드가 빠진 문서가 6개다. 비용은 누락을 숨긴 채 마감하거나 반대로 이미 도착한 자료를 다시 보내 중복시키는 것이다. 8/10의 확인과 4/6 복구를 분리했고, 재처리 전후의 ID로 종결 여부를 판단한다.
- 시니어 운영자 반론으로 “발신기의 양끝만 알면 분모가 확정되고 인접 구간 차이가 원인 아닌가”를 검토했다. 29–83 / 26–80과 `labs/ingest/_sender/send.py`를 읽었다. 송신 호출이 실패해도 순번이 증가한다. 성공 ID가 불연속이면 범위식은 실패 전송까지 누락으로 잡는다. 큐 적체·분할·재시작·ack·failure store 리디렉션이 카운터의 의미를 바꾼다. 불일치는 조사 순서로 한정했다. 이벤트 기준일과 마감 시각을 분리했다. p99는 첫 조회 시각을 정하는 제안이며 모든 도착을 보장하지 않는다.
- EN의 ‘always comes up short’, ‘the cause lies between them’, ‘only one document remains’를 다시 읽었다. 지연이 없는 경우, 다른 출력이 ack한 경우, rollover 직후 재전송이 각각 반례다. KO·EN 155–213 / 152–210을 재대조해 시간대, 순번 미보유, 소스와 실행, 정상 이벤트끼리 fingerprint가 겹치는 비용, TSDS 예외가 같은 결정을 주는지 확인했다. 반환값에 이름을 주지 않고 `WHERE count`를 쓰던 예시는 `copies`로 통일했다. 재처리 예시에서 다른 오류를 drop해도 읽기 위치가 전진함을 명시했다.
- 215–307 / 212–304를 대조했다. 실패 시각을 이벤트 발생일에 단순 합산하지 않는다. DLQ 읽기 위치와 색인 성공은 별도다. 400·404는 개별 항목, HTTP 요청 전체의 기본 재시도 및 409는 다른 분기다. “실패가 한 번도 없으면 항상 Unknown column”과 “Fleet이 항상 특정 final pipeline을 실행하며 초 미만을 버린다”는 단정을 삭제하고 실제 필드와 조회 상태를 점검하게 했다. Kafka 경로의 ID 재생성 설명은 수집 03에 연결된 예시로만 읽을 수 있다. 다른 경로에서도 일괄 보장되는지는 미확인이다. 자동 대조는 외부 스케줄러를 쓰는 구성 제안으로 좁혔다.
- 두 언어별로 정수 필드 복구를 가정해 재독했다. ‘기본 6건 검색 불가’는 해당 정수 필드에 한정하고 문서 자체는 저장됐다고 읽힌다. ‘모든 실패를 복구’는 거짓이고 ‘실제 409가 네 건’은 알 수 없다. 이는 편집자 대조이며 독립 독자 시험은 별도다.

## 원본과 재검산

`python3 -B labs/editorial-103/recheck_ingest.py`로 저장된 두 회차를 독립적으로 다시 계산했다. 두 원본의 결과는 [재검산 출력](batch-ingest-recheck.txt)과 아래 표에 있다. 제품과 네트워크는 실행하지 않았다. 아래 기대값은 지금 확인한 입력과 코드에서 얻었다. 과거 실험 전에 이 판정식을 확정했는지는 확인하지 않았다.

| KO / EN | 입력과 기대 | 기록된 출력 | 판정과 미해결 |
|---|---|---|---|
| 79–93, 135–151 / 76–90, 132–148 | `labs/editorial-103/reconciliation/cases.py`의 1–20,000에서 300개 제외, 50개 중복. 별도로 1–7,000에서 1,300개 제외, 5,301 재등장 | `verify.py`가 9.6.0 단일 노드 trial의 run1/2.ndjson 각 55개 요청·응답과 bulk 해시 확인. 각각 19,700 고유·19,750행, 5,701행·단순 차 1,299. 둘 다 5번 묶음 700개, 5,301–6,000 | 두 회차 같은 값. 두 번째 입력은 2번 묶음 전체가 빠져 불완전 묶음 조회만으로 검출 불가 |
| 151–153 / 148–150 | `labs/editorial-103/counting/cases.py`의 1–12에서 7–9 제거, 2 추가 | 별도 verify.py가 run1/2 각 32개 요청 검증. 0, 1, 3번이 각 3개 | 없는 묶음은 송신 목록과 대조. `present < 3`은 결과에서 유도한 판단 |
| 95–118, 326–337 / 92–115, 323–334 | `labs/repeat-96/ech-sequence.json`의 ECH 9.6.0, 회차별 새 index에 정상·양끝·중간·범위 밖 11 추가의 네 조건 | 두 회차 각각 4쌍 모두 부분 결과가 아님. 관측 범위 누락 0/0/2/1, 송신 범위 누락과 초과 각각 0/2/2/2. 별도 로컬 `labs/editorial-103/run{1,2}.ndjson` 50–62에서 FROM sent 두 응답 모두 고유 8개, 4번 3개, 10행 | 80%는 합성 입력의 수집률. 네트워크 손실량은 모름. ECH 보관 응답에 모든 요청 본문이 없어 원본 ID 대조는 로컬 기록과 분리 |
| 120–122 / 117–119 | `labs/controlled/results/path-{1,2}-stop-256.json`, 0–63,999, 전송 오류 없음 | Base64·zlib 해제한 전체 ID의 범위와 개수·집합을 검산. 63,706/63,706 및 53,306/51,706(전체/고유) | 누락 294→12,294, 초과 0→1,600. 2차 단순 차 10,694. 차이를 중단의 순수 인과효과로 해석할 수 없음 |
| 309–324 / 306–321 | `labs/ops-checks/dlq.py`와 `strict.py`의 합성 입력 2+4+2. Elasticsearch 9.6.0과 Logstash 9.5.5, 별도 template. 정수 필드 오류 중 단위가 붙은 qty만 복구 | `results/dlq-{1,2}` 각각 7개 JSON. 기본 8→8→8, strict 2→6→6. 기본 ignored.json에 qty 4, code 2. 두 번의 strict 읽기 모두 400 TRACE 6개, 기존 조건 0, 복구 ID 4개 유지 | 기본 6/8, strict 대상 4/4와 전체 실패 4/6. code 2건 미해결. strict.py의 ignored.json 조회는 기본 분기에만 있어 strict의 0은 ‘별도 조회 안 함’으로 수정. stdout_409_matches로 실제 409 건수를 알 수 없음 |

## 공식 근거와 적용 범위

2026-12-21 KST에 Elastic 공식 문서를 직접 열거나 항목을 찾아 대조했다. planning/collections/02-ingest.md 개정 전 305–370, ARTICLE-CHECKLIST, 54개 기준표와 해당 행, 한영 문체와 출처 지침을 기준으로 삼았다. 아래는 KO / EN 줄, 확인한 절·주장과 URL이다. URL 수집과 출판 판정은 구분한다.

- 20,306 / 17,303 · Self-managed 구독표의 Logstash, ES|QL, Kibana alerting and actions. trial에서 성공했다는 사실로 다른 등급을 보장하지 않음 · https://www.elastic.co/subscriptions
- 21 / 18 · 9.1.0, Add ability to redirect ingestion failures on data streams to a failure store. 기능 도입과 기본 활성화 시점 구분 · https://www.elastic.co/docs/release-notes/elasticsearch
- 21,222 / 18,219 · Data set quality와 Investigate issues. Stack·Serverless Beta, _ignored 존재 시 degraded · https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring
- 56 / 53 · Monitor Elastic Agents, 정책별 Agent monitoring 설정 확인 · https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent
- 56,177,224–225 / 53,174,221–222 · Beat stats의 pipeline.events, output.events 필드명. 개별 Agent 설치·버전별 수집은 별도 확인 · https://www.elastic.co/docs/reference/beats/metricbeat/exported-fields-beat
- 57 / 54 · GET /_node/stats/pipelines의 pipeline별 입출력과 필터 처리량 · https://www.elastic.co/docs/api/logstash/operation/operation-nodestatspipelines
- 63–66 / 60–63 · event.ingested와 이벤트 발생 시각의 차이 · https://www.elastic.co/docs/reference/ecs/ecs-event
- 66–75 / 63–72 · Access ingest metadata, _ingest.timestamp를 set으로 색인 · https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines
- 85–107 / 82–104 · STATS의 그룹과 집계식 반환 열 이름 · https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by
- 153 / 150 · COUNT_DISTINCT, 근사 계산과 정밀도 · https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct
- 153 / 150 · ES|QL REST 응답의 is_partial · https://www.elastic.co/docs/reference/query-languages/esql/esql-rest
- 153 / 150 · Result size limit. 최종 반환 행과 집계 입력을 구분 · https://www.elastic.co/docs/reference/query-languages/esql/limitations
- 172–176 / 169–173 · Filebeat 재시도와 @metadata._id · https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication
- 176–185 / 173–182 · fingerprint fields, target_field, sha256 · https://www.elastic.co/docs/reference/fleet/fingerprint-processor
- 176 / 173 · Agent processor가 ingest pipeline과 Logstash 이전 실행 · https://www.elastic.co/docs/reference/fleet/agent-processors
- 178 / 175 · Logstash output 예제에서 metadata ID 조건부 전달 · https://www.elastic.co/docs/reference/fleet/logstash-output
- 179–203 / 176–200 · fingerprint concatenate_sources와 SHA256 · https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-fingerprint
- 179 / 176 · data stream은 create 요청 사용 · https://www.elastic.co/docs/api/elasticsearch/operation/operation-index
- 179,240 / 176,237 · Elasticsearch output Retry policy의 400·404와 409, DLQ policy · https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch
- 208 / 205 · Use auto-generated ids. 명시적 ID 조회 비용은 정성적 근거 · https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed
- 210,296 / 207,293 · TSDS의 dimensions, timestamp, 사용자 지정 ID 제한 · https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds
- 211 / 208 · Write index와 rollover, TSDS 예외 · https://www.elastic.co/docs/manage-data/data-store/data-streams
- 222 / 219 · Streams Data quality의 degraded documents 확인 · https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality
- 224,268–270 / 221,265–267 · drop filter 적용 · https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-drop
- 227–236 / 224–233 · Set up a data stream failure store와 failure document 구조. 기본 logs template, 예외, document.index와 @timestamp · https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store
- 240–250,293 / 237–247,290 · 처리 가능 오류, HTTP 요청 실패와 개별 오류, 보관과 재등록 제한 · https://www.elastic.co/docs/reference/logstash/dead-letter-queues
- 242–249 / 239–246 · dead_letter_queue.enable, max_bytes 1024mb, storage_policy drop_newer · https://www.elastic.co/docs/reference/logstash/logstash-settings-file
- 250–264 / 247–261 · clean_consumed 기본 false, commit_offsets 필요, sincedb_path · https://www.elastic.co/docs/reference/logstash/plugins/plugins-inputs-dead_letter_queue
- 254–272 / 251–269 · mutate gsub와 convert · https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-mutate
- 306 / 303 · ES|QL 기반 Elasticsearch query rule의 조건과 일치 행 · https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query
- 306 / 303 · 일부 connector는 유료 구독 필요. 특정 채널의 배포별 등급은 단정하지 않음 · https://www.elastic.co/docs/reference/kibana/connectors-kibana
- 311–320 / 308–317 · ignore_malformed 지원 타입과 index 수준 설정 · https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-malformed
- 320 / 317 · _ignored 필드와 검색 가능성 · https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field
- 353 / 350 · Logstash node stats의 events 필드 · https://www.elastic.co/docs/api/logstash/operation/operation-nodestats

## 재검토 결과와 보류

- 편집 전후 두 파일의 모든 절 제목, 단일 aside 원문, translatedFrom을 유지했다. 언어별 도입과 실습 결과에서 두 번 링크한다. 두 언어 모두 외부 URL 50개가 서로 일치하고 11개 코드 블록에서 그림·주석 번역을 제외한 설정과 식이 일치한다. GitHub 16개 경로는 명시한 커밋 또는 main 기준 8261b4abce6278db30227b168e53723195e7247f에서 객체 유형을 확인했다. git diff --check가 깨끗하다.
- 기존 번호 54개는 유지한다. C06·08은 배포별 전체 GA·preview 및 Agent integration별 지표 제공과 Fleet 자동 삽입 조건까지 완결한 근거가 없다. C07은 구독표와 connector별 유료 가능성을 확인했다. 특정 고객의 계약 등급과 채널은 미확인이다. C12·13은 기존 두 회차를 재검산했지만 계획상 동일 장애에 fingerprint 유무만 바꾼 처리량·비용 비교, 잘못된 날짜를 포함한 모든 라우팅 분기, 전체 ECH 요청 원본은 아직 남는다. 원본이 없는 과거 결과를 새 실행으로 인정하지 않는다.
- C21·42–44는 모든 개별 경로, 특히 Kafka 이후 ID 재생성 예시의 근거와 최종 리비전에서 문장별·렌더링된 링크의 확인이 남는다. C26은 기존 aside에 성공 목록이 불명일 때의 보류 조건이 단독으로 충분한지 별도 검토가 필요하다. 본문과 표에는 그 조건을 적었다. C28·50·53과 빌드·모델 검증은 통합 검토 대상이다. C52는 ingest/index.md 양쪽 FAQ에서 총건수 대조와 개별 도착 증빙, failure store 활성화 조건을 구분하도록 담당자에게 전달했다. 보안 전용 C30–41은 수집 글에 적용되지 않는다.
- 이 기록의 검토 의견은 해당 원고에 한정한 제안이다. 누락된 기준을 통과로 처리하지 않는다. PR Draft 유지가 필요하다.


편집과 사후 재대조 종료 시각은 2026-12-21 10:10:08 KST이다.

## 통합 재심

[한국어 기준](https://github.com/Munsik/engineering-notes/commit/182a1bac141011f3a3412ff0cd2eaecf8bf5bada) · [영어 번역](https://github.com/Munsik/engineering-notes/commit/a37310f95d95c1e41547875acf5f415ed18a706f) · [대조 자료](batch-ingest-sources.tsv) · [판정과 보류 사유](decisions.tsv) · [질문](section-questions.tsv) · [원시 응답](batch-ingest-reader.jsonl)

- V03 ingest/05-count-reconciliation.md [수집 기획](../../collections/02-ingest.md), [한국어](../../../src/content/docs/ingest/index.md)와 [영어](../../../src/content/docs/en/ingest/index.md)에서 장애 뒤 마감할 수 있는지로 시작한다. 04의 경로 기록에서 05의 송신 ID와 저장 ID 대조로 옮기고, 06으로 지연과 재집계 시각을 정한다. 직접 들어온 독자에게도 실행·시간대·송신 성공이라는 전제를 제시한다. 인계 기록이 종료 과제다. FAQ와 표에서 언어별 같은 대표 글로 연결한다.
- V06 ingest/05-count-reconciliation.md 두 기록의 송신 64,000건에서 직접 센 누락 수는 294와 12,294다. 두 번째 회차에 저장 건수만 빼면 10,694라서 초과 복사본 1,600건만큼 부족하다. 저장과 검색을 나누고 엄격한 파싱 뒤 복구 4/6, 미복구 2/6, 실제 충돌 횟수 미확인을 구분했다. 송신 성공 목록을 빼면 수집률을 확정할 수 없다.

C05·07·45·47은 위 기록을 채택했다. C12는 비용과 재시도 조건이 남아 있고 C26은 핵심 판단 단독으로 송신 기록이 없을 때의 보류 조건이 약해 다시 열었다. 내용만으로 이미 결론을 낸 도입은 수정했다. 수집 색인의 두 답변에서 합계와 도착 증빙을 구별하고 실패 저장소에 들어가지 않는 실패를 밝혔다. 마감 책임자가 저장만 확인한다면 정수 필드 누락을 놓친다. 이 반례는 재처리 절의 두 이전 실행에서 다시 확인했다.

모델에 DLQ 절만 제공했다. 기본값에서 누락된 정수 필드, 모든 실패 복구 여부, 재시도 중 실제 409 개수에 한영 모두 Y·N·U로 답했다. 실제 독자는 참여하지 않았다. 320px와 1280px에서 한영 표의 끝열, 도입·결과의 두 링크와 언어 전환을 로컬 Chrome으로 검사했다. 초기 모바일 자동화는 메뉴 선택자를 찾지 못해 렌더링한 사이드바 버튼으로 고쳐 재검사했다. 이 글은 콘솔 예제와 저장소 실험을 제공한다. 대화형 실습 전체의 직접 진입·초기화 검증을 대신하지 않는다.

보완표의 나머지 P는 미확인 상태다. 위의 질문과 반론은 기존 원고에 대한 사후 편집 기록이다. 기획 선행성, 효과를 뒷받침하는 문헌과 반대 근거, 자료별 권리와 메타데이터, 별도 반론 검토와 최종 독해 기록까지 일괄 승인하지 않는다.
