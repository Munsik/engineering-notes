# 수집 06 · 빈 표를 보고 끊김 조사를 끝내도 될까

2026년 12월 21일, 7f1a678의 한국어와 영어 개정. 실험 재실행과 구분해 보관 원본을 재집계했다.

## 개정 전 질문

- V02 ingest/06-flow-dashboard.md 당직자가 처리량 하락을 보면 어디부터 조사할까? 무수신 표가 비면 점검을 닫을까? ACK가 모두 돌아오면 원래 송신량도 확인됐을까? 04의 수신 경로 확인과 05의 ID 대조를 이어받아 이번에는 조사 순서와 종료 보류를 정한다. 처리 용량 산정과 누락 지점 확정은 유보한다.
- V03 ingest/06-flow-dashboard.md [한국어](../../../src/content/docs/ingest/index.md)와 [영어](../../../src/content/docs/en/ingest/index.md) 색인은 재시작 뒤 완료 선언 여부를 묻고 05와 06을 연결했다. 06에 직접 온 당직자도 등록 소스별 마지막 수신, 미해결 건과 다음 확인 시각을 남기도록 양쪽 요점을 고쳤다. 다음 대조에서는 빈 행이 늦은 수신으로 채워졌는지 확인한다.

## 원본과 반론

- V06 ingest/06-flow-dashboard.md [기존 12개 기록](../../../labs/replay/results)에서 마지막 수신과 ACK는 모두 같았다. udp-1-stop-8000.json과 udp-2-stop-8000.json의 송신 성공 순번은 각각 0~63,999다. 압축된 저장 순번을 풀어 구한 고유 건수는 각각 38,520과 50,063이다. 실제 저장 40,120건과 51,663건에는 1,600건씩의 초과 복사본이 있다. 두 도착률 차이는 (50,063−38,520)×100/64,000 = 18.0359375%p다. 송신 ID를 빼면 이 차이가 ACK 비율에서 사라진다. 당시 화면과 일치하는 원본이 없어 04·05의 정정에 맞춰 과거 손실률과 UDP 귀속을 철회했다. 이후 시험으로 이전 구간의 원인을 판정하지 않는다.
- V10 ingest/06-flow-dashboard.md 책임자가 표에 없으면 정상이라고 주장할 때 [P7](../../../labs/ingest/flow-dashboard/panels.esql)과 [패널 정의](../../../labs/ingest/flow-dashboard/dashboard.json)의 첫 필터를 다시 확인했다. 다른 필터가 없을 때 하루와 15분 양끝을 포함하되 하루를 넘긴 행은 사라진다. 운영자가 기간을 늘리자고 해도 한 번도 전송하지 않은 대상의 행은 생기지 않는다. 등록 원장을 빼면 통째로 빠진 대상의 탐지가 불가능하다. 시각이 누락된 경우는 별도 미확인이다. 오경보 비용과 무수신을 놓칠 위험을 고려해 소스별 정상 주기와 재검 시각을 남긴다.

## 출처와 보류

2026년 12월 21일 [WHERE](https://www.elastic.co/docs/reference/query-languages/esql/commands/where)의 true 조건, [STATS](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by)의 BY 그룹, [UDP Metrics](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)의 수신 카운터, [Available alert rules](https://www.elastic.co/docs/reference/fleet/alert-templates)의 ACK 대비 폐기 5% 이상·큐 최대 사용률 90% 초과·분당 오류 6건 이상과 설치 전 라이선스 요건, [거절 응답](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)의 본문과 대기열 확인 절차를 대조했다. [Dashboards API Stability](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards)의 9.4 실험 단계와 9.5 정식 출시, [환경별 ID 참조](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)를 대조해 이동 성공 보장을 삭제했다.

C08·21·42·45는 위 범위의 부분 근거다. 전체 패키지 필드와 버전별 상태, Streams Map 가용성, 실제 설치의 구독 등급, 원래 화면의 전체 시계열과 Kibana 전역 필터, 개별 429 재시도는 미확인이다. C06·43·44 전수 확인과 편집 승인은 보류한다. 반론은 모델 검토이며 실제 독자 결과가 아니다.

## 기획 2-6 대조 · C05와 C47

[Agent 모니터링](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)의 개별 Agent 지표와 [Logstash 모니터링](https://www.elastic.co/docs/reference/logstash/monitoring-logstash)의 [노드 통계 flow](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats)를 구분했다. 큐 진입 대기 중인 이벤트도 입력 처리율에 포함될 수 있어 저장 완료를 뜻하지 않는다. [Streams](https://www.elastic.co/docs/solutions/observability/streams/streams)의 데이터 품질 탭과 [Streams Map](https://www.elastic.co/docs/manage-data/ingest/streams/streams-map)의 Serverless preview 적용 표시는 범위가 다르다. 후자를 자체 관리형 9.5.5의 전제로 쓰지 않았다. [대시보드](https://www.elastic.co/docs/explore-analyze/dashboards)의 패널과 [ES|QL 시각화](https://www.elastic.co/docs/explore-analyze/visualize/esorql)의 생성 절차를 확인했다. 이동 후에는 인덱스와 필드, 권한을 다시 대조한다.

그래프 선이 겹치면 손실을 특정할 수 있다는 해석을 삭제했다. 한영 모두 당직자가 송신량과 대기열 중 먼저 볼 기록을 명시하고, 중복 표현과 긴 대시를 점검했다. 첫 원본 검사에서 8,000의 중복 표기와 전체 12회 명시 차이를 발견해 한국어 표현을 맞추고 다시 검사했다.

## 별도 검증

시계와 인덱스를 고정한 P7은 하루 창에서 두 대상, 이틀 창에서 세 대상을 반환했다. 24시간과 24시간 1초는 정수 분이 같아도 하루 창의 결과는 갈린다. 무기록 대상은 두 창 모두 빠졌다. [실행 전 계획](../../../labs/editorial-103/visibility/plan.ko.md) · [두 회차](../../../labs/editorial-103/visibility/README.ko.md) · [출처 목록](batch-flow-sources.tsv)

[모델 응답](batch-flow-reader.jsonl)은 한국어와 영어 각 세 문항의 단답이 예상과 일치했다. 발췌문과 질문만 제공했다. 하루 경계, 무기록, 전원 상태를 물었다. 마지막 영어 답변은 정보 부족을 골랐지만 전원 원인을 알 수 없는 이유까지 설명하지 않았다. 실제 초독자와 외부 심사는 미확인이다. 실습 화면은 별도 판정한다.

공통 시험과 별개로 두 언어의 320px·1280px 화면에서 표 끝 열, 본문 이동, 요점 링크 두 곳과 언어 전환을 확인했다. 새로 연결한 실험은 코드와 응답 파일을 제공한다. 웹 실습의 예측과 초기화 확인으로 세지 않았다.

## 핵심 판단 재심 · C26

[첫 응답](batch-flow-first.jsonl)은 핵심 판단만 보고 증설 전에 송신량부터 확인할지 물었다. 영문 단답과 이유를 묻는 시험에서 둘 다 N이 나왔다. 이유를 쓴 모델은 이미 송신량이 일정하다고 확인된 경우를 인용했다. 그 판단은 질문의 전제에 없다. 송신량을 알아낸 뒤에만 구간을 고르도록 두 언어의 순서를 고쳤다.

[단답](../../../labs/editorial-103/reader/transfer/responses.jsonl)과 [설명형](../../../labs/editorial-103/reader/transfer/explain.jsonl) 63·64행을 같은 질문과 모델별 기존 설정으로 다시 실행했다. 설명형은 한국어 Y, 영어 Y로 첫 조치를 찾았다. 단답은 한국어 Y, 영어 N으로 불일치가 남았다. [자유 답변](../../../labs/editorial-103/reader/after.jsonl)에서 영문은 송신량 확인을 지목했으나 증설 금지로 강하게 해석했고 한국어는 증설 조건이 부족하다고 했다. 초독자 확인 시 증설을 결정할 근거가 충분한지도 묻는다. 처음 본 독자의 응답으로 집계하지 않는다.

요점 첫 문장의 확인 순서와 예외는 명시적이며 화면 양쪽에서 이동할 수 있다. 별도 12문항은 다른 절의 시험으로 이 불일치를 상쇄하지 않는다. 단독으로 읽었을 때 판단 강도까지 전달되는지는 보류한다.

## 2026-12-22 개정 · a68926e 이후

[출처와 해시](batch-flow-sources.tsv) · [독립 시험](../../../labs/editorial-103/window-and-forecast/) · [절별 응답](coverage33-flow-reader.jsonl) · [문항](section-questions.tsv)

- V01 ingest/06-flow-dashboard.md main 8261b4a와 개정 전 a68926e의 출처·문체·영어 용어·보안 기준은 같다. PR 추가 5개 기준과 저자·제3자 권리 고지 차이를 확인했다. 한영 색인과 인접 글을 확인하고 열린 PR 101·102 및 공유 트리 변경은 건드리지 않았다. 공개 때 권리를 다시 확인한다.
- V02 ingest/06-flow-dashboard.md 소스 담당자는 송신량이 줄었는지와 무수신이 끝났는지를 따로 확인한다. 05의 ID 대조를 사용하고 증설 규모는 07로 남긴다.
- V03 ingest/06-flow-dashboard.md 수집기 선택부터 배포 후 확인까지의 경로에서 06의 인계 기록에 소스와 미결 구간, 재점검 시각을 명시했다.

### 원고 담당 검산 기록

## C45 수치와 독자 판단

- [UDP 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/udp.py)와 [회차별 원본](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)의 UDP 12개에서 송신 오류는 모두 0, 마지막 수신과 ACK는 매번 일치했다. 압축된 ids를 base64와 zlib로 풀어 송신 순번 집합과 비교했다. stop 8,000 EPS에서 송신 64,000건 중 저장 문서 40,120건과 51,663건, 고유 38,520개와 50,063개, 누락 25,480개와 13,937개, 추가 복사본 각 1,600건이다. 도착률 60.1875%와 78.2234375% 차이는 18.0359375%p다. stop 500 EPS에서는 failed 130과 260에도 두 번 모두 4,000개를 찾았다. [Filebeat 출력](https://www.elastic.co/docs/reference/beats/filebeat/understand-filebeat-logs)은 failed 재시도, ACK의 출력 대상 범위를 설명한다. 전량 수신과 증설 여부는 ACK만으로 결정할 수 없다.
- [패널 파일](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/flow-dashboard)의 JSON과 예시를 구분했다. P1은 2분, 예시는 5분, P4는 worker_util만 표시하며 P5는 1분이다. 출력 이상 표는 추가 예시다. [Logstash 입력](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats)은 큐 대기를 포함한다. [UDP 입력](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)의 Linux gauge와 [INCREASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase)의 counter 전제가 다르므로 P5 대상 매핑 확인이 필요하다.
- [내장 규칙](https://www.elastic.co/docs/reference/fleet/alert-templates)에서 최대 큐 사용률 90% 초과, ACK 대비 폐기 5% 이상, 분당 오류 6건 이상을 확인했다. [합성 카운터](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks/results)의 counter1·2 원문과 CASE는 모두 mixed 3%, retry null이며 took은 715/96과 48/49 ms다. 속도 우열은 판정하지 않았다.
- [P7 합성 입력](https://github.com/Munsik/engineering-notes/tree/4082cfa8d1cd5db7f245c0f2c23eb53931a65f6e/labs/editorial-103/visibility)의 하루 경계와 15분 경계는 포함된다. 기간을 늘리면 하루보다 1초 오래된 대상이 살아나지만 무기록은 여전히 빠진다. 방금 수신한 대상도 알림 표에 없으므로 등록 목록을 최종 필터 전에 대조한다. [Kibana 시간 범위](https://www.elastic.co/docs/explore-analyze/dashboards/using)와 JSON 기본 6시간을 확인하고 소스와 미확인 구간, 담당자, 다음 확인 시각을 인계한다. 10시와 10시 15분은 설명용 예시다.

## 보류

04의 과거 화면 원인과 유실률 철회는 유지했다. 05에서 대조한 송신 구간을 고정해 늦은 도착을 재검한다. 소스 식별 키의 유일성, 운영 설치 매핑과 필터, 원화면 피크와 시각, 구독별 가용성, 실제 독자 반응과 증설 규모는 미확인이다. C45 전수 승인으로 해석하지 않는다. 한영의 제목, 기존 링크, 코드 블록, 핵심 판단을 보존했다.

### 조정자 재심

2026-12-22 [자체 관리형](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud), [Elasticsearch](https://www.elastic.co/docs/release-notes/elasticsearch)와 [Kibana](https://www.elastic.co/docs/release-notes/kibana) 9.6.0 릴리스 항목을 대조했다. 설치별 권한과 기능 상태 전수 확인은 보류한다. 글의 핵심 판단과 전이 시험 입력 해시는 두 언어 모두 같았다. 실제 독자와 편집 승인, 발행은 미확인이다.

- V06 ingest/06-flow-dashboard.md 9.6.0 Trial에서 P7을 단순화해 시계를 고정했다. 두 번 모두 h 한 행으로 요약하면 경보 대상 0개, 데이터셋으로 나누면 a만 1개였다. a의 새 수신 후 두 결과 모두 0개다. 수신 재개로 누락 복구나 통지를 입증하지 않는다.
- V10 ingest/06-flow-dashboard.md 당직 책임자가 호스트 상태만 보려는 경우 전체 중지 감시에는 충분하다. 엔지니어가 조회 기간을 늘려도 그룹 키에서 데이터셋을 지우면 최근 b가 a를 가린다. 에이전트 내장 규칙의 설치 조건과 일반 알림 기능의 구독 행을 구분한다. 현장 설정과 이전 버전의 전체 카운터 수치를 확인하지 못해 C45를 유지한다. 절별 대리 시험은 6/6 일치했다. 전이 시험은 단답 1/2, 설명형 2/2였다. 영문 단답의 보류 해석이 달라 C26을 유지한다.

Chrome에서 한영 각각 320px·1280px의 일반 진입, 표 마지막 열, 언어 전환과 핵심 판단 직접 진입을 확인했다. 이미지 세 장이 표시됐고 문서 가로 넘침이 없었다. 390px에서도 요점을 읽었다. 이 원고에는 예측·초기화 버튼을 누르는 실습이 없다. 별도 실습 및 실제 초독자 확인으로 확대하지 않는다.

## 2026-12-22 · 같은 하락에서 송신량을 먼저 확인하는 이유

[한국어와 번역 기준](https://github.com/Munsik/engineering-notes/commit/0a45057f33556af1f1152f4cc6c9141194e8f1a6) · [영어](https://github.com/Munsik/engineering-notes/commit/6973b47ed8ef9858d9cfabf9d907c0c193a6541b). 착수본 e45fc9e의 한영 해시와 색인, main 8261b4a의 49개 및 PR의 추가 5개 항목, 문체·용어·출처와 권리 기준을 대조했다. #101·102와 공유 트리의 다른 원고는 건드리지 않았다. 본문 CC BY 4.0, 별도 코드 MIT, 제3자 자료와 상표 예외는 발행 시 다시 확인한다. [새 비교와 원본](../../../labs/editorial-103/keys-and-senders/README.ko.md)은 출처 1624의 합성 입력으로 별도 노드에서 두 번 실행했다. 기존 결과의 재집계와 구분한다.

- V08 ingest/06-flow-dashboard.md [기획 2-6](../../collections/02-ingest.md)의 당직자가 입력과 처리량 하락만 보고 수집기를 더할지 묻는 상황에서 출발했다. 한영 도입과 단계별 지표, 예제, 정정과 요점을 재독했다. 05에서 배운 송신 ID 대조를 언제 적용할지, 누가 재점검 시각을 남기는지 밝혔다. 영어에서는 두 지표만으로 증설을 정하지 못하는 이유와 송신·수신·큐별 분기를 분리했다. 송신량을 먼저 확인하는 운영 권고와 제품의 지표 정의를 구분했다.

책임자가 ACK 100%를 완료로 보고한다면 [12개 원본](../../../labs/replay/results)의 udp 파일에서 마지막 samples의 수신과 acked를 비교한다. 모두 같았다. ids를 Base64와 zlib로 풀고 송신 오류가 없는지 확인했다. 8,000 EPS 중지 두 회차는 64,000개 중 고유 38,520개와 50,063개로 60.1875%와 78.2234375%다. 차이는 18.0359375%p다. 초과 사본은 각 1,600개, failed는 각 3,200이다. 500 EPS 중지에서는 failed 130과 260에도 4,000개가 모두 저장됐다. 이전 화면의 철회한 손실률과 원인은 복원하지 않는다.

실무자가 두 지표의 하락을 병목으로 해석할 때 송신량만 바꿨다. ES|QL로 두 시점의 기록을 조회하고 Python에서 송신 분별 ID를 대조했다. 수신과 저장이 4개에서 2개로 줄어도 송신 2개면 미확인 0개, 송신 4개면 3·4번이 남는다. 다음 시점에 두 ID가 있으면 미확인은 0개다. 두 실행의 차이는 0건이다. 생성한 단계별 기록이므로 실제 전달과 증설 효과는 미확인이다.

12월 22일 [UDP 입력 Metrics](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)와 [Filebeat output.events.acked](https://www.elastic.co/docs/reference/beats/filebeat/understand-filebeat-logs), [Agent 내장 규칙의 구독 선행 조건](https://www.elastic.co/docs/reference/fleet/alert-templates)을 확인했다. 설치·업그레이드 시 적합한 구독이나 Trial이 필요하다는 조건을 개별 계약의 보장으로 확대하지 않는다. [출처 대조](batch-flow-sources.tsv)

자유 응답은 한영 모두 송신량 확인을 제안했다. 증설 전 송신량 확인 여부에 대한 단답은 한국어 Y와 영어 N, 설명형은 둘 다 Y다. [추가 문항](coverage39-flow-reader.jsonl)은 전송 경로 점검, 전체 저장 여부, 수집기 수에 양쪽 모두 Y/N/U로 답했다. C26과 화면 수치의 과거 원본, 배포별 기능과 설정, 인용 전수 대조 C06·08·21·42·43·44·45는 미결이다.

[직전 단답](https://github.com/Munsik/engineering-notes/blob/e45fc9eceb65e28d8b672633ba0ce1be66a8adf6/labs/editorial-103/reader/transfer/responses.jsonl)과 수정 후 결과를 분리했다. [출력 형식 대조](../../../labs/editorial-103/reader/transfer/format39.md) 두 회차 모두 같은 모델·질문의 영어 답은 열거형 지정 시 N, 생략 시 Y였다. 한국어는 모두 Y다. 실제 독자의 답은 없다.

로컬 빌드에서 한영 320·1280px 일반 진입, 언어 전환과 #key-takeaway 직접 진입을 확인했다. 페이지 가로 넘침은 없었다. 390px에서도 요점 영역을 확인했다. 이 글에는 예측·초기화를 조작하는 실습이 없다. 표 7개와 그림 3개를 확인했다.

## 2026-12-23 · 관측 시각 이후의 수신값

[한국어·번역 기준](https://github.com/Munsik/engineering-notes/commit/ad293cb5814910c46694d56388f2b6a8cd858478) · [영어](https://github.com/Munsik/engineering-notes/commit/a8087cdd4700739830bdc86908165544cef201bf) · [실행 전 계획](../../../labs/editorial-103/clock-and-arrays/plan.ko.md) · [원본 1633](../../../labs/editorial-103/clock-and-arrays/README.ko.md)

- C08 · [2-6](../../collections/02-ingest.md)의 목록을 [출처표](batch-flow-sources.tsv)와 대조했다. 510 Streams는 Stack 9.2부터 GA, 506 Data Set Quality는 Stack과 Serverless 베타, 344 Map은 Serverless preview이고 수집 전 처리는 private preview다. 270 Dashboards API의 9.5 GA를 차트·control이나 Terraform에 확대하지 않는다. 423 Agent 알림은 설치·업그레이드 전에 해당 등급이나 평가판이 필요하다. [Logstash integration](https://www.elastic.co/docs/reference/integrations/logstash)의 Metrics (Elastic Agent)와 Stack Monitoring UI는 호환되지 않는다. 171의 노드 통계와 설치된 패키지의 필드 목록은 별개다. 초기 출시 이력·Map 세부 제공 범위·Lens·viewer·패키지와 패널 시간 필터 중 남은 것은 기획 문서에 확인 필요로 명시했다.
- 1611의 P7과 [패널 원문](../../../labs/ingest/flow-dashboard/panels.esql), 1368 WHERE와 475 STATS를 다시 열었다. 당직자는 미래 수신이 있으면 정상으로 볼 수 있는가? 하한만 둔 두 실행에서 15분 행이 사라졌다. 데이터셋과 호스트를 고정하고 종료 시각을 포함하자 두 번 모두 15분 행이 돌아왔다. 시계가 실제로 틀렸는지는 이 입력으로 모른다. 시니어 운영자가 지적할 수 있는 상위 시간 필터가 이미 미래 값을 제외하면 차이가 없을 수 있다. 기존 배포 파일은 당시 비교 기준으로 유지하고 한영 본문에서만 상한을 추가했다. 원본 1366과 1624는 저장 응답을 재검산했다. 860·861의 mixed는 3%, retry는 null이며 원래 식과 분모 보호식의 took은 715/96, 48/49 ms다. 순서 효과가 남는다.
- [모델 응답](section46-flow-reader.jsonl)은 상한 전 표시 N, 적용 뒤 복귀 Y, 실제 운영 시계가 5초 빠른지 U로 한영 모두 근거가 맞았다. 실제 수집기·Kibana 화면이나 과거 UDP 손실의 새 실측은 없다. C06·21·26·42·43·44·45와 V04·05·07·09·11은 보류한다.

06:36:59~06:40:21 합본 빌드, 링크 251쪽, SEO 250쪽, 번역과 저장 응답을 확인했다. 로컬 320·1280px에서 한영 일반 진입과 언어 전환, 표 마지막 셀, 판단 링크와 직접 진입을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 읽었다. 두 글 모두 별도 조작형 웹 실습은 없다. 모델 발췌문 시험으로 기존 요점 독해 미결을 닫지 않았다. 표 7개와 이미지 3개를 확인했다. 송신 64,000건씩에서 고유 저장 38,520건과 50,063건을 확인했다. 실제 화면의 필터와 송신 원본이 없으면 정상 여부를 보류한다.

## 2026-12-24 · 한영 재심

증설 직전 송신 성공량과 수신량, ACK 대상을 대조한다. 64,000건 중 고유 저장 38,520·50,063건으로 18.0359375%p 차이다. 수신 대비 ACK가 같아도 경로 앞단은 미확인이다. 같은 호스트명으로 지점을 합치면 한쪽의 무수신을 가릴 수 있다. 등록 목록을 복구 판단에 포함한다. [검산·독해·화면](batch64-review.md)에서 V02·03·06·08·10의 개정 범위와 V04·05·07·09·11의 확인 한계를 구분한다. C26을 보류한다.

## 2026-12-24 · 저장 방식과 무수신 경계 재심

- V11 ingest/06-flow-dashboard.md 한영 쿼리, 15분과 14분 59초, A·B·C, 1,000행 경고, P6 제외 사유, 구독 선행 조건과 PUT 교체 범위를 확인했다. 320·1280px에서 일반 진입과 언어 전환, 두 요점 링크와 직접 진입, 표와 그림을 확인했다. 조작형 실습은 없다. 실제 독자와 최종 승인은 미확인이다. [범위와 반론](batch88-review.md).

## 2026-12-25 · 원문 복원과 수신 기록 재심

- V11 ingest/06-flow-dashboard.md · 수신 시각 2·1·0·2건, 16분, 중복 ID 1,600개와 증설 보류·재검토 조건을 대조했다. 영어 제한 단답과 설명형 응답이 달라 C26·V09를 유지한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch101-review.md).

## 2026-12-26 · 확인 필요 표시와 요점 판정 재심

- V09 ingest/06-flow-dashboard.md · 한영 요점의 결정·첫 기록·사례·전환 조건이 같다. 기대 Y인 전이 질문에 31b 진단·설명형과 gemma4:latest 자유 단답이 한영 Y로 두 회차 같다. gemma4:latest 제한 응답의 영어 N은 불일치로 기록한다. 320·1280px 일반 진입과 직행을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [113회차](batch113-review.md)

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 ingest/06-flow-dashboard.md · 2026-12-26 Elastic 원문 24개를 다시 받아(모두 200) 정의·의무(input_throughput의 큐 대기 포함, failure store 9.1 GA와 backpressure·버전 충돌 제외, Agent 내장 알림 9.2 GA·구독 선행·90%/5%/6건 기본 꺼짐, Dashboards API 9.4 실험→9.5 GA, TS/INCREASE 9.3 Preview→9.4 GA, Streams 9.2 GA, Data Set Quality 베타, Streams Map Serverless 미리보기, elastic_agent 2.9.8·logstash 2.11.3 Basic)와 lab·합성 관측을 나눴다. 효과 주장 E1–E10 가운데 측정 결과(ACK 100%와 도착률 60.19·78.22%)는 Logstash 한 대 중지 2회로 범위를 밝혔고 backpressure 권고는 Logstash Tuning 문서와 일치한다. 2023–2026 동료 심사 문헌으로 ContTune(PVLDB 2023)과 SOC 경보 우선순위 서베이(ACM CSUR 2024)를 확인했고 DS2(OSDI 2018)까지 계보를 따라갔다. hop ACK와 종단 도착률을 직접 다룬 동료 심사 연구와 반대 결과는 찾지 못했다(일반 웹 검색 한계). 129회차에 설명문의 단정("구분합니다")을 본문의 조건에 맞춰 소스 송신 기록과 대조하는 문장으로 한영 모두 고쳤다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [129회차](batch129-review.md)

## 159회차 송신 원장과 재조회 결과

[재검산](batch159-review.md) · [출처](batch159-sources.tsv)

- V05 ingest/06-flow-dashboard.md [39회차 계획](../../../labs/editorial-103/keys-and-senders/plan.ko.md)과 [비교 코드](../../../labs/editorial-103/keys-and-senders/check.py)는 두 원장의 미확인 ID와 실패 조건을 미리 지정했다. [첫 기록](../../../labs/editorial-103/keys-and-senders/run1.json)과 [둘째 기록](../../../labs/editorial-103/keys-and-senders/run2.json) 모두 입력과 저장이 4건에서 2건으로 줄었다. 둘째 분에 송신 성공이 2건이면 전부 확인됐고, 4건이면 ID 3과 4가 보이지 않았다. 같은 구간을 나중에 다시 확인하자 두 ID 모두 있었다. 이 합성 지연 예시는 송신량을 먼저 확인할 이유를 보여 준다. 증설 효과와 실제 전송 지연 분포는 측정하지 않았다.
- V07 ingest/06-flow-dashboard.md 제품 화면 세 장을 배포 정의와 점검 절차로 바꿨다. 배포 파일과 별도 쿼리의 기간과 필터가 달라 화면의 원래 값을 추정하지 않았다. 화면 원본의 이력은 [자산 기록](../asset-sources.md)에 유지했다.
