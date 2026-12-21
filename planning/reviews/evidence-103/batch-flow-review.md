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
