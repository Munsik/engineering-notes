# 수집 05 · 마감 전에 송신 성공 ID를 확인하는 이유

2026-12-21 KST. 872c6d014c6a0d01fc6d95920f3ee5216548f26a에서 [한국어](../../../src/content/docs/ingest/05-count-reconciliation.md)와 [영어](../../../src/content/docs/en/ingest/05-count-reconciliation.md)의 기준 해시가 이전 [편별 근거](batch-ingest-review.md)와 맞았다. 기존 실험과 이번 검산을 구분했다.

## 개정 범위

- V02 ingest/05-count-reconciliation.md 일일 마감 담당자가 재처리할 ID를 정한다. 편집 전에 양끝 순번으로 성공 목록을 복원할 수 있는지, 같은 오류 건수에서 누락 ID가 달라지는지, 재처리 후 무엇을 확인해야 하는지를 물었다. 04의 수신 경로 기록만으로는 복구 대상을 고를 수 없다. 기존 05에 성공 목록이 빠진 반례를 넣고 처리량 비교와 알림 설정은 분리했다. 과거 실험의 사전 계획은 확인하지 못했다.
- V03 ingest/05-count-reconciliation.md [수집 기획](../../collections/02-ingest.md) 2-5와 [한국어](../../../src/content/docs/ingest/index.md)·[영어](../../../src/content/docs/en/ingest/index.md) 첫 질문, 표, FAQ를 대조했다. 장애 뒤 마감 가능 여부에서 출발해 04 경로 기록과 05 누락·중복·복구 목록을 남기고 06에서 지연 관측과 재조회 시각을 정한다. 한영 모두 같은 주제의 기존 대표 글을 유지했다.
- V06 ingest/05-count-reconciliation.md 마감 시점에 송신 성공 ID와 저장 ID의 교집합 크기를 성공 ID 수로 나눈다. 성공 0건이나 식별 불가 상태에서 비율을 확정하지 않는다. 두 오류 사례가 모두 3/4여도 누락 ID는 다르다. 실제 재처리 성공 여부와 5번 중복 원인은 미확인이다. 저장 뒤 검색 가능성도 별도다. 기존 엄격한 파싱 사례에서는 6건 중 4건만 복구했고 2건은 미복구다. 문서 수가 그대로여도 409 발생 횟수는 알 수 없다.
- V10 ingest/05-count-reconciliation.md 편집 뒤 마감 책임자의 “4건씩 맞으니 종료하자”는 주장을 5번의 초과 사본으로 반박했다. 시니어 운영자가 양끝과 오류 수만으로 복구하자고 제안해 성공 ID를 가렸다. 두 경우가 같은 요약이라 실패와 누락을 바꿔 처리할 위험이 있다. 중복을 제거해도 어느 ID가 송신에 실패했는지는 남지 않는다. 성공 기록을 복원해도 마감 시각이나 저장 조회가 불완전하면 다시 보류한다. 늦게 들어온 ID는 재조회 뒤 복구 후보에서 뺀다. 두 반론은 편집상 검토다. 실제 독자 반응으로 세지 않는다.

## 수치와 근거

- [송신기](../../../labs/ingest/_sender/send.py)의 순번 증가와 요약 경로를 확인했다. Python 3.15.0에서 시계와 소켓을 대체한 두 독립 프로세스에 순번 1–5와 고정 목록 1, 3, 5, 5를 적용했다. 오류 없음은 3/5, 2번 오류는 3/4에 4번 누락, 4번 오류는 3/4에 2번 누락이다. 초과 1건은 모두 같았고 출력 편차는 0이었다. 송신 성공은 호출이 정상 반환했다는 뜻이다. 저장 목록은 합성이며 실제 수신·색인 기록으로 간주하지 않았다.
- [재검산 코드](../../../labs/editorial-103/recheck_ingest.py)를 두 번 실행해 [기존 출력](batch-ingest-recheck.txt)을 대조했다. 이전 로컬 9.6.0 단일 노드의 각 회차 55개 및 32개 요청과 [ECH 9.6.0 원본](../../../labs/repeat-96/ech-sequence.json)의 두 회차를 재검산했다. 양끝 누락 사례는 저장 10건, 고유 8개, 4번 초과 2건, 송신 범위 누락 1·10번, 관측 범위 누락 0건이다. 기존 UDP 중지 시험은 각 64,000건에 [1회](../../../labs/controlled/results/path-1-stop-256.json) 294건, [2회](../../../labs/controlled/results/path-2-stop-256.json) 12,294건 누락이었다. 2회 저장 건수만 빼면 10,694건으로 초과 1,600건만큼 과소계상한다. 재검산 출력은 동일했고 원시험의 편차는 남는다.
- 2026-12-21에 [ES|QL STATS](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by)의 BY 그룹 기준, [Filebeat](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)의 How can I avoid duplicates?와 Logstash pipeline example에서 확인 응답 누락에 따른 재전송 가능성 및 ID 전달을 대조했다. 이 설명으로 합성 5번의 원인을 특정할 수 없다. [Logstash 출력](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch) Retry policy에서 문서별 400·404의 DLQ 조건과 409 경고 후 폐기를 구별했다.
- 같은 날 [릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)의 9.1 실패 문서 전환과 [Failure redirection](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)의 활성화 조건, [ignore_malformed](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-malformed)의 정수 필드 예와 객체 제한을 재확인했다. [구독표](https://www.elastic.co/subscriptions)의 Kibana alerting and actions 항목과 기존 C07 근거를 대조했다. 실습의 trial 사용으로 계약별 알림 채널 권한을 판단하지 않는다.

## 편집 검토

C26은 기존 순번 대조에 송신 성공 목록이 없을 때의 보류 조건을 추가했다. 핵심 판단 단독으로도 두 언어 모두 4번 중복이 가린 양끝 누락, 수집 담당자의 마감 시각 대조, 재처리 뒤 1–10 전수 확인과 초과분 기록을 알 수 있다. 도입과 두 사례에서 같은 글의 단일 핵심 판단으로 연결한다. 아래 재심에서 독해 결과를 별도로 다뤘다.

C06·08은 배포별 상태와 Agent 통합별 제공 조건, C12·13은 동일 장애에서 fingerprint 비용·재시도 비교와 잘못된 날짜 경로 및 과거 ECH 요청 원본, C21·42–44는 Kafka 뒤 ID 재생성과 전체 문장·렌더링 링크 확인을 남긴다. 새 반례는 이 공백을 채우지 않는다. 최종 승인 보류.

## 통합 재심 · 2026-12-21

[추가 시험](../../../labs/editorial-103/ids-and-source/README.ko.md) [3b2e86b](https://github.com/Munsik/engineering-notes/commit/3b2e86b36a6b2c281aa28abbcb77e6cdf39aa63b) · [출처별 버전과 해시](batch-ledger-sources.tsv) · 초안 [6472571](https://github.com/Munsik/engineering-notes/commit/647257142bb85c2705815601156afab034383b53) / [92a761c](https://github.com/Munsik/engineering-notes/commit/92a761c5d009381bead29c6b0faf1b40e09d2f33) · 재심 [172e6e0](https://github.com/Munsik/engineering-notes/commit/172e6e08ef64e2a2688d7366a346318adce64c4a) / [4029f3b](https://github.com/Munsik/engineering-notes/commit/4029f3bd65c98fc92103973f7b4128663fbe73a1)

실제 UDP 루프백의 정상 대조에서는 5건을 모두 보냈고 받았다. 과대 메시지를 2번과 4번에 각각 적용하면 매번 4건을 받고 나머지 한 건은 송신 단계에서 실패했다. 두 회차 모두 오류 번호는 90이었다. 이 조건에서는 정상 대조에 누락·중복을 넣지 않았으므로 위의 고정 목록 모의 대조와 다르다. 오류 사례에서만 저장을 모의로 바꿨다. 3/4에서 빠진 성공 ID를 추가하면 5건 중 고유 4건으로 돌아오지만 초과 1건은 남는다. 송신 실패 한 건은 별도로 추적해야 한다.

첫 발췌 문항 6개는 기호가 일치했으나 한국어 두 번째 설명은 저장 비율만 언급했다. 첫 단답은 총건수가 같을 때 순번을 대조할지에 대해 한국어 N, 영어 Y였고 근거를 요청하면 모두 Y였다. 총계가 같아도 순번으로 확인할 이유를 앞에 두고 실패 시점에 따라 재조회할 순번이 달라진다고 밝혔다. 재심에서도 근거 포함 응답은 양쪽 모두 Y였으나 단답은 두 언어가 모두 N이었다. 영문 자유 응답은 사례의 1·10번을 그대로 복구 대상으로 읽을 여지도 남겼다. C26을 계속 보류한다.

[첫 응답](batch-ledger-first.jsonl)과 [재심 발췌 응답](batch-ledger-reader.jsonl)을 구분한다. [질문과 판단 근거](section-questions.tsv)의 재심 답 기호는 6/6건이 일치했다. [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [이유 포함](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 별도로 대조했다. 같은 모델로 같은 질문을 검토한 결과다. 실제 초독자 시험과 새로운 독립 표본은 미확인이다.

2024~2026년 관련 연구를 검색했으나 이 예제와 설정·분모가 맞는 독립 연구로 효과를 확인하지 못했다. 공급사 자료와 실험의 한계를 유지한다. 로컬 빌드에서 양 언어의 320px와 1,280px 본문, 표, 핵심 판단 이동과 언어 전환을 확인했다. 해당 본문에 예측·초기화 위젯은 없다. 외부 실습과 실사이트는 미확인이다. V02·03·06·10만 위 근거 범위에서 대조했다. 최종 승인은 보류한다.

## 2026-12-22 요점 재심

- V01 ingest/05-count-reconciliation.md main 8261b4a와 PR 7dcc2f1의 출처·문체·용어·보안 지침은 같았다. PR은 공통 49개에 독자 관련 5개를 더했다. 두 언어의 색인, 본문, 컬렉션과 열린 #101·102의 변경 경로를 대조했다. 본문 CC BY 4.0과 코드 MIT 및 제3자 예외를 유지하며 공개 시점에 다시 본다.
- 기존 V02·03·06·10은 위 질문과 경로, 아래 반례 범위에서 유지한다. V04·05·07·08·09·11 전체와 C26은 미결이다. [출처 대조](batch-ledger-sources.tsv)는 문서 해시와 저장소 객체를 기록한다. [릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch) 대조와 링크 확인만으로 모든 인용이나 배포별 기본값을 확정하지 않았다.

예제의 1번과 10번을 곧바로 재처리할 위험이 있어 먼저 같은 소스와 실행의 송신 성공 목록을 확인하도록 고쳤다. [STATS의 Group by column](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by), [Beats 중복 방지와 문서 ID](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication), [색인 API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-index)를 대조했다. [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud)의 기본 ES|QL과 중앙 관리 조건을 구분한다. 새 시험은 Filebeat나 Logstash를 거치지 않았다.

책임자가 총 10건을 근거로 마감하면 성공 목록의 양끝 누락을 놓친다. 고유 10개로 복구됐다는 실무자의 반론도 4번 사본 수를 설명하지 못한다. 같은 인덱스와 문서 ID로 보충분을 다시 쓴 뒤에도 초과분 두 개가 그대로였다. 원본과 재처리 이력이 없으면 사본을 임의로 지우지 않는다. 기존 UDP 시험을 다시 검산하면 송신 오류가 2번일 때 저장 쪽 누락은 4번이고 반대는 2번이다. 네트워크 손실 원인과 fingerprint 비용은 계속 미확인이다.

자유 응답은 한영 모두 순번별 누락과 중복을 확인했고 한국어는 성공 목록 부재 시 보류까지 답했다. 영어는 같은 답을 반복했다. 총계가 같을 때도 대조할지 묻는 단답은 양쪽 N, 근거 포함은 양쪽 Y다.

[이번 계획과 원본](../../../labs/editorial-103/first-value-and-counts/README.ko.md)에서 격리한 9.6.0 노드 두 개의 판정값 차이는 없었다. [한글](https://github.com/Munsik/engineering-notes/commit/9df8499399691e77e3a020be207bf622ab16084f) · [영어](https://github.com/Munsik/engineering-notes/commit/edcf395c0dfcebd7aec23c86b1c803ead04aa2f8) · [최종 요점 질문](section-questions.tsv) coverage35-ledger · [응답](coverage35-ledger-reader.jsonl). 핵심 판단에서 굵게 표시한 기호를 빼고 지시문, 본문, 질문을 빈 줄로 이어 [발췌 시험](../../../labs/access/review/read.py)의 capture로 실행했다. 추가 질문의 선택과 근거 6/6이 맞아도 기존 단답 불일치를 상쇄하지 않는다. 모델과 응답 형식이 함께 달라 원인을 특정할 수 없다. 실제 초독자는 미확인이다.

Chrome 한영 320px·1280px에서 각각 표 8개의 마지막 열과 도식 한 개, 언어 전환, 도입과 결과의 이동, 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침은 없었고 390px에서도 요점을 읽었다. 본문에 예측·초기화 위젯은 없다. 외부 실습과 실사이트의 확인은 별도다.

## 2026-12-23 · 순번이 비어 있는 문서

- V08 ingest/05-count-reconciliation.md 같은 열 건을 근거로 마감해도 되느냐는 도입과 시간 범위, 송신·수신·저장 단계를 두 언어에서 다시 읽었다. 한영 모두 송신 성공을 저장 성공과 구별한다. ‘순번으로 유실 구간 찾기’에서 누락 수와 확인하지 못한 ID의 차이를 먼저 묻고, 같은 실행에서 원문과 추출 필드를 대조할 위치를 덧붙였다. 재전송 여부는 원문 확인 뒤 정한다. 04의 전송 경로나 06의 지연 보고를 반복하지 않는다.
- C08. [2-5](../../collections/02-ingest.md)의 여섯 항목을 [원문 목록](batch-ledger-sources.tsv)에 대조했다. 506의 Data Set Quality는 Stack·Serverless beta이며 degraded는 _ignored가 있는 문서다. 1326의 event.ingested는 중앙 저장소 도착 시각이다. 345의 _ingest.timestamp를 복사하는 예를 확인했다. 개별 통합이 실제 실행한 pipeline은 확인 필요다. 442·1324의 libbeat.output.events에서 acked·failed·dropped와 duplicates·failure_store를 분리한다. 필드 부재를 0으로 해석하지 않는다.
- 457·1332에서 DLQ가 켜진 경우의 문서별 400·404와 조건식 오류, 재시도하지 않는 409를 확인했다. 327의 failure store는 Stack 9.1 GA이고 9.2의 기본 logs 템플릿 조건은 별도다. 처리되지 않은 파이프라인·매핑 오류와 권한·과부하·충돌을 구분한다. 128·325·1329의 일반 data stream create와 같은 대상 ID 충돌을 대조했다. rollover 뒤 write index가 달라지며 334의 TSDS는 사용자 ID를 적용할 수 없다. 251·1336의 규칙과 커넥터별 구독 조건을 분리했다. 새 시험은 단일 노드 Trial이며 커넥터는 시험하지 않았다.
- 475와 COUNT의 행 수 예시, WHERE의 NULL Predicates가 근거다. 마감 담당자는 세 문서와 송신 세 건이 일치한다고 반론할 수 있다. 순번 그룹 수에 null이 포함되면 두 순번만 확인해도 차이가 0이다. [합성 비교](../../../labs/editorial-103/missing-keys-and-ratings/README.ko.md)에서 첫 집계 앞에 필터만 넣으면 두 번 모두 차이가 1이었다. 실무자가 2번을 곧바로 다시 보내면 추출 실패일 때 사본이 생긴다. 원문이 2번이면 추출을 수정하고 재대조한다. 전체 성공 목록과 대조하지 않으면 양끝 누락이나 범위 밖 값은 여전히 놓칠 수 있다.
- [기존 중단 시험](../../../labs/controlled/results/path-2-stop-256.json)의 송신 64,000건에서 1·2회 고유 63,706·51,706건을 빼면 누락은 각각 294·12,294건이다. 둘째 저장 53,306건에 초과분 1,600건이 있다. 이전 순번 보충 시험과 DLQ 원본도 재검산했다. 새 네트워크 시험, 과거의 손실 위치, 중복 방지 비용은 미확인이다. [발췌 응답](section41-ledger-reader.jsonl) 여섯 답이 기대 기호와 일치했다. 기존 요점 시험의 불일치는 해소되지 않아 C26은 남긴다.
- 01:41:17~01:44:30 최종 합본에서 한영 320·1280px 일반 진입, 요점 직행, 언어 전환과 표 8개·도식 한 개, 390px 요점 화면을 확인했다. 별도 조작형 실습은 없다. 한영 원고는 e54b326과 5713b61에 기록했다.

## 2026-12-24 · 한영 재심

첫 STATS의 순번별 결과와 성공 원장을 대조한다. 합성 누락 집합 {1,10}과 {5,9}가 모두 범위 내 10건, 고유 8개, 초과 2건으로 보인다. 성공 목록 밖의 ID는 누락과 상계하지 않는다. 부분 응답이나 반환 상한에 닿은 목록으로 재전송을 결정하지 않는다. [검산·독해·화면](batch64-review.md)에서 V02·03·06·08·10의 개정 범위와 V04·05·07·09·11의 확인 한계를 구분한다. C26을 보류한다.

## 2026-12-24 · 개별 항목 확인과 독해 재시험

- V11 ingest/05-count-reconciliation.md 한영의 10건 중 4번 세 건, 송신 성공 목록과 마감 전후의 조치를 대조했다. 의도한 일괄 저장과 값 추출 오류를 구분했다.

[한영 화면, 변경 이유와 미결](batch71-review.md). 조작형 웹 실습은 없다. 실제 독자는 미확인이다.

## 2026-12-24 · 원문과 검색 결과 대조

- V11 ingest/05-count-reconciliation.md 한 이벤트당 한 문서 조건, 두 배열과 null, 마감과 늦은 도착, 413과 개별 400·404, DLQ 오프셋과 실제 복구를 한영 대조했다. 표 8개와 도식 1개를 확인했다. 320·1280px에서 일반 진입과 요점 직행, 언어 전환, 두 요점 링크를 확인했다. 조작형 실습은 없다. 실제 독자는 미확인이다. [재시험과 남은 범위](batch87-review.md).

## 104회차 후속

[104회차 검토](batch104-review.md)에서 fingerprint 출처 표현과 failure store 링크, logsdb 설정 표현, DLQ 링크를 고치고 세 필드 해시의 충돌·rollover 시험 두 회차를 더했다. 요점과 질문은 바꾸지 않았다. 위 V01·02·03·06·08·10·11의 범위는 이 수정과 겹치지 않으며 V11은 최종본 화면으로 다시 확인했다. V04·05·07·09와 C13·26·42는 미결이다.

## 106회차 후속

- V07 ingest/05-count-reconciliation.md 입력은 합성 순번과 저자 실험이고 코드는 labs(MIT), 그림은 본문 Mermaid 하나다. 외부 화면·데이터를 쓰지 않았다. ECH 기록은 응답만 보관한다고 본문에 밝혔다. [106회차 검토](batch106-review.md)
- V09 ingest/05-count-reconciliation.md 한영 추가 응답이 성공 순번별 저장 건수 확인을 첫 확인으로 꼽았고 31b 단답·설명이 한영 Y다. 320·1280px 일반 진입과 직접 진입을 확인했다. gemma4:latest 한국어 제한 단답만 N이다. 모델 대리 독해이며 실제 독자는 미확인이다. [106회차 검토](batch106-review.md)

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 ingest/05-count-reconciliation.md · 2026-12-26 Elastic 원문을 다시 받아 정의·의무(failure store 9.1 GA·9.2 logs-*-* 기본 활성, Data Set Quality beta, COUNT_DISTINCT 근삿값, Logstash output v12.1.6의 409 경고·미재시도, DLQ flush_interval 5000ms, 구독표 두 개)를 구현 관측(9.6.0 Trial·ECH 9.6.0·Logstash 9.5.5 회차별 고정 커밋)과 나눴다. 효과 주장은 사용자 지정 _id의 색인 비용 하나로 Tune for indexing speed에 귀속되고 자체 미측정이 명시됐다(5.4판부터 같은 취지). 2023–2026 동료 심사 연구와 반대 결과는 찾지 못했고 arXiv 2608.01564 등 preprint는 근거로 쓰지 않았다. 손실률 일반화를 본문이 부정한다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [127회차](batch127-review.md)

## 158회차 기존 관찰과 적용 범위

[재검산](batch158-review.md) · [출처](batch158-sources.tsv)

- V05 ingest/05-count-reconciliation.md [35회차 계획](../../../labs/editorial-103/first-value-and-counts/plan.ko.md), 실행기의 고정 입력과 철회 조건, [첫째](../../../labs/editorial-103/first-value-and-counts/run1.json)와 [둘째](../../../labs/editorial-103/first-value-and-counts/run2.json) 응답을 확인했다. 기존 별도 작업본에서 계획과 실행기가 저장된 뒤 실행기가 캡처 파일을 먼저 만들고 요청을 기록한다. 두 응답과 단계별 판정이 같았다. 성공 원장 1~10에서 1·10을 빼고 4를 세 번 넣었다. 전체와 고유 수는 각각 10/10 → 10/8 → 12/10 → 12/10 → 10/10이다. 보충한 두 건과 같은 ID의 재기록은 차이가 없다. 초과 사본 두 개를 확인하고 제거해야 원장과 맞는다. 송신 성공 원장이 없거나 부분 응답이면 보충을 중지한다.
- V09 ingest/05-count-reconciliation.md 전체 건수가 맞아도 일치해야 하는 순번과 횟수를 확인한다. 누락 후보와 원본 자체가 불명확한 경우를 구분한다.
- V11 ingest/05-count-reconciliation.md 각 언어에서 60종 75회 인용과 세 개의 요점 진입 경로를 확인했다. 이벤트 ID와 순번을 함께 대조했다.
