# 수집기 선택에서 원본을 지울 시점까지

> 아래는 한영 초안 검토다. 마지막 절에 통합 후 변경과 재심을 기록했다.

## 편집 전 계획

2026년 12월 22일 09시 34분 48초(KST)에 시작했습니다. 기준은 4659628b437c7160bd1f86bae8cfdc77a166b488입니다. 독자는 서버 로그와 장비 로그의 수집 경로를 정하고 원본 삭제를 승인할 당직 엔지니어입니다.

- 파일을 다 읽었다면 회전한 파일을 지워도 될까요?
- 수신기가 바뀌면 어느 팀이 어떤 사본을 다시 보낼 수 있을까요?
- 두 문서가 검색되는데 왜 재전송을 보류할 때가 있을까요?
- 짧은 출력 중단을 견딘 경로를 장시간 장애에도 채택해도 될까요?

선행 판단은 수집 개요의 송신 범위와 확인할 기록입니다. 기존 01에서 최초로 재전송할 수 있는 위치와 남아 있는 실패 구간을 표시하고 직접 전송, 수신 큐, 독립 소비 경로를 선택합니다. 파일을 읽은 직후 메모리에만 남은 이벤트를 잃는 경우와 먼저 삭제된 파일의 내용이 이미 저장된 경우를 반례로 검토합니다. 자체 운영 및 Elastic Cloud Hosted에서 수집기를 직접 관리하는 9.x 구성을 대상으로 합니다. 02의 파싱, 03의 복구 설정, 04의 UDP 계측, 05의 대조 절차, 07의 자원 산정은 별도 글에 둡니다. 기존 원본 재집계로 새 장애 내성이나 성능 우위를 주장하지 않습니다.

## 공개 문서와 적용 조건

2026년 12월 22일 09시 35분부터 09시 36분까지(KST) 다음 공개 문서를 대조했습니다.

- [Ingest architecture 표](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)와 [Logstash output의 문서 구조 주의 사항](https://www.elastic.co/docs/reference/fleet/logstash-output)에 따라 프록시만 필요한 경우를 남기고 integration의 문서 구조와 값 보존을 명시했습니다. [Agent 비교표의 Internal queues, 업그레이드 및 출력 예외](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)는 사용자가 설정할 수 있는 큐의 범위입니다. [Filebeat의 Configure the disk queue](https://www.elastic.co/docs/reference/beats/filebeat/configuring-internal-queue)와 [로그 교체와 삭제 제약](https://www.elastic.co/docs/reference/beats/filebeat/how-filebeat-works)에서 출력 확인과 재시작 시 중복 가능성을 구분했습니다. Filebeat 보장을 다른 입력에 확대하지 않았습니다.
- [PQ의 Limitations, Configuring persistent queues, Controlling durability](https://www.elastic.co/docs/reference/logstash/persistent-queues)에서 기본 메모리 큐, persisted, 체크포인트 쓰기 한도 기본값 1024와 1의 비용, 체크포인트 전 종료와 로컬 디스크 유실을 확인했습니다. [Scalability](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)의 최소 2대는 고가용성 권고입니다. 기존 노드의 큐를 복제한다는 의미가 아닙니다.
- [Agent 9.2와 Collector type comparison](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector), [OpenTelemetry input packages의 Important](https://www.elastic.co/docs/reference/fleet/otel-integrations), [Collector 배포 방식](https://www.elastic.co/docs/reference/edot-collector)에서 Elasticsearch 출력으로 자체 모니터링하는 경우와 Collector 전용 설정의 Fleet 등록 제한을 대조했습니다. 전체 입력의 일괄 전환이나 정식 출시를 단정하지 않았습니다.
- [Order of precedence](https://www.elastic.co/docs/reference/fleet/integration-level-outputs)는 integration 정책, Agent 정책, 기본 출력 순입니다. 대상 클러스터 구독 등급은 같아야 합니다. [Centralized Pipeline Management](https://www.elastic.co/docs/reference/logstash/logstash-centralized-pipeline-management)와 [구독표](https://www.elastic.co/subscriptions)에서 두 기능의 항목을 확인했습니다. 등급별 표시는 아래 통합 검토에서 대조했습니다.
- 패키지 표에서 [Filestream 2.5.1](https://www.elastic.co/docs/reference/integrations/filestream), [CEL 1.21.1](https://www.elastic.co/docs/reference/integrations/cel), [HTTP Endpoint 2.5.1](https://www.elastic.co/docs/reference/integrations/http_endpoint), [Kafka Log Consumer 2.1.3](https://www.elastic.co/docs/reference/integrations/kafka_log)의 Basic 표기와 최소 Kibana 버전 행을 읽었습니다. 릴리스마다 조건이 달라 9.x 전체의 지원을 단정하지 않았습니다. Kafka Log Consumer의 중복 소비자 및 offset 설명과 [Kafka timestamps and Elastic Agent](https://www.elastic.co/docs/reference/fleet/kafka-output)에 따라 그룹을 나눠야 할 때와 오래된 이벤트의 보존 예외를 추가했습니다.

## C45 원본 재계산

12월 18일 [환경](https://github.com/Munsik/engineering-notes/blob/4659628b437c7160bd1f86bae8cfdc77a166b488/labs/field-validation/environment.json)과 [실험 설명](https://github.com/Munsik/engineering-notes/blob/4659628b437c7160bd1f86bae8cfdc77a166b488/labs/field-validation/README.md)의 Collector 절을 [collect.py](https://github.com/Munsik/engineering-notes/blob/4659628b437c7160bd1f86bae8cfdc77a166b488/labs/field-validation/collect.py)의 test, launch, route, ls와 대조했습니다. 6,212,427,776바이트를 2의 30제곱으로 나누면 5.785774 GiB입니다. 공유 VM 2 vCPU, arm64, Elasticsearch 9.6.0 trial 단일 노드, Agent와 Logstash 9.5.5, Kafka 3.9.1 브로커 1대, 파티션과 복제 계수 각 1입니다. 실행명 24자, 구분자 2개, 순번 6자리, x 479자, 줄바꿈 1자로 줄당 512바이트입니다. 16,000줄은 8,192,000바이트입니다.

[원본 JSON](https://github.com/Munsik/engineering-notes/tree/4659628b437c7160bd1f86bae8cfdc77a166b488/labs/field-validation/samples)의 파일명은 경로명-회차-중단초입니다. 아래 네 경로의 회차 1과 2, 중단 0과 10의 조합 16개를 각각 읽었습니다. 나머지 직접 전송 프리셋은 제외했습니다. 단위는 초입니다. 중단 시 마지막 관측 시각에서 재개 명령 반환 시각을 뺐습니다.

| 경로명 | 정상 1회 / 2회 | 절대 차이 | 중단 1회 | 중단 2회 |
| --- | --- | --- | --- | --- |
| balanced | 3.7471 / 2.3001 | 1.4470 | 11.8485 − 10.4143 = 1.4342 | 11.8744 − 10.4845 = 1.3899 |
| memory | 6.5926 / 3.7025 | 2.8901 | 13.8589 − 10.4633 = 3.3956 | 12.6161 − 10.2536 = 2.3625 |
| persisted | 4.7758 / 3.7918 | 0.9840 | 12.7911 − 10.4882 = 2.3029 | 12.8867 − 10.5167 = 2.3700 |
| kafka | 5.3446 / 3.3520 | 1.9926 | 13.8058 − 10.4450 = 3.3608 | 12.9223 − 10.4815 = 2.4408 |

재개 시각 범위는 10.2536초부터 10.5167초입니다. 정상 2회차에서 Kafka 2.8861~3.3520초와 메모리 3.2600~3.7025초가 겹칩니다. 먼저 전량을 관측한 순서와 검색 가능해진 실제 순서를 구분했습니다. 각 파일의 n, total, unique는 16,000으로 같고 missing과 extra가 비었습니다. 순번 0부터 15,999까지를 대상으로 완료 후 3초를 더 기다려 refresh 후 조회한 집계입니다. 원문 전체나 그 뒤의 재시도는 원본 JSON에 없습니다. 60분과 20분의 합에서 70분을 뺀 10분은 설계 예시입니다.

[검증 코드](https://github.com/Munsik/engineering-notes/blob/4659628b437c7160bd1f86bae8cfdc77a166b488/labs/editorial-103/record-sets/check.py)와 [첫 실행](https://github.com/Munsik/engineering-notes/blob/4659628b437c7160bd1f86bae8cfdc77a166b488/labs/editorial-103/record-sets/run1.json), [둘째 실행](https://github.com/Munsik/engineering-notes/blob/4659628b437c7160bd1f86bae8cfdc77a166b488/labs/editorial-103/record-sets/run2.json)에서 서로 다른 클러스터 ID, 9.6.0 Basic, 문서 1과 2의 생성 및 문서 2의 두 차례 교체와 검색 결과를 대조했습니다. [Index API의 기존 문서와 data stream 제약](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)에 따라 일반 index에서 실행한 범위를 밝혔습니다. 두 실험 모두 기존 기록을 재검산했으며 새 실행은 없습니다.

## 한영 재독과 반론

- V01 ingest/01-choose-collector.md 4659628의 한영 색인·원고와 수집 계획 2-1, ARTICLE-CHECKLIST, project-v1, batch-collect-review, 출처·한영 문체·용어 기준을 대조했습니다. 기존 리뷰의 권리 및 브랜치 기록은 당시 판정입니다. 현재 main과 열린 PR, 최종 리비전 권리 표시는 통합 시 별도 확인 대상입니다.
- V02 ingest/01-choose-collector.md 기존 글에서 수집기가 끝까지 읽은 파일을 지울지 묻도록 도입을 바꿨습니다. 읽은 위치가 같아도 목적지에 저장된 경우와 교체할 수집기 메모리에만 남은 경우의 조치가 달라집니다. 경로를 선택한 뒤의 세부 복구 설정은 03에 둡니다.
- V03 ingest/01-choose-collector.md 한영 색인의 수집기 선택부터 인계까지 따라갔습니다. 직행 독자도 출력 장애와 두 소스를 먼저 확인합니다. 만료 시각·재전송 담당자·대조 ID를 기록하고 평시에는 02 파싱, 복구 중에는 05 ID 대조와 06 재확인 시각으로 이어집니다. 양쪽 02~07 원고와 03 Kafka 절 제목을 확인했습니다.
- V06 ingest/01-choose-collector.md 송신 기대값은 a와 b 각 한 건입니다. 두 번의 실험 모두 검색 건수가 두 건이어도 문서 2를 a로 바꾸면 누락 한 건과 중복 한 건이 생겼습니다. b로 복원한 뒤 두 편차가 사라졌습니다. 실제 전송 장애는 관찰하지 않았습니다. 운영에서 b가 대기 중이면 재전송으로 중복을 만들 수 있어 다시 대조하고, 비교 기준이 없으면 완료 판정을 보류합니다.
- V10 ingest/01-choose-collector.md 운영 책임자는 직접 전송이 가장 빨랐으므로 중간 저장을 생략해도 된다고 반론할 수 있습니다. 읽을 수 있는 원본과 짧은 중단이 전제입니다. 수집 담당자가 로컬 PQ와 이중화로 충분하다고 보더라도 도착 전 누락과 디스크 유실은 남습니다. 두 언어에서 큐를 키워도 도착하지 않은 이벤트를 복구할 수 없다는 조건과 송신 측 조치를 함께 명시했습니다.

한영 본문의 기존 절 제목, 핵심 판단 단락 각 한 곳과 진입 링크 두 곳, 링크 대상 및 시간 표의 반올림 값 20개씩을 대조했습니다. 강제 종료, 장기 부하, 실제 운영 계정의 구독, 최종 통합 후 브라우저·빌드 검사와 독자 검증은 이 검토에서 확인하지 않았습니다.

2026년 12월 22일 09시 39분 41초(KST)에 한영 원고와 기존 결과 검토를 마쳤습니다.

## 통합 후 재심 · 2026-12-22

[이전 근거](batch-collect-review.md)와 4659628의 원고 해시를 대조했다. main 8261b4a의 49개와 PR의 54개, 출처·문체·용어·권리 고지, 열린 PR과 양 언어 색인을 확인했다. 새 이미지와 외부 데이터는 없다. 공개 시점 고지는 다시 확인한다. [출처별 대조](batch-retryitem-sources.tsv)와 [편집 결정](decisions.tsv)을 함께 본다. 기존 수치 재검산과 아래 [새 비교](../../../labs/editorial-103/source-and-retry/)는 별개다. 후자는 Elasticsearch 9.6.0 Trial에서 같은 합성 입력으로 두 노드를 한 번에 하나씩 실행했다.

시리즈의 시작 질문은 수집 재개 후 어제 로그를 다 받았다고 보고할 수 있느냐다. 기존 한영 01 한 곳에서 경로·사본·담당자를 고른 뒤 05와 06에서 미도착과 미확인, 재집계 시점을 인계한다. [자체 관리형 구독표](https://www.elastic.co/subscriptions)의 Per Integration output assignment는 Enterprise, Centralized Logstash pipeline management는 Platinum·Enterprise와 판매 종료 Gold에 표시됐다. 실제 계약은 확인하지 않았다.

[Bulk API 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk)의 errors와 items 순서를 확인했다. 이전 집계로는 HTTP 성공 뒤 일부 실패할 때의 선택을 검증할 수 없다. 두 회차 모두 최초 HTTP 200, errors=true, a 201과 b 400이었다. b의 정수 오류를 고치고 자동 ID로 둘 다 재전송하면 (a,1) 두 건과 (b,2) 한 건, b만 보내면 각각 한 건이었다. 경로별 중복 차이는 1건, 회차 간 차이는 0건이다. 응답이 유실되면 어느 항목이 실패했는지 알 수 없어 업무 키와 값부터 대조한다. 수집기의 자동 재시도나 장기 장애를 시험하지 않았다.

절 문항 6/6. 전이 설명 2/2, 단답은 한국어에서 앞 구간 유실의 복구 가능 여부를 반대로 골랐다. 양 언어 자유 답변은 송신 측 보관과 수신 확인을 짚었지만 이미 사라진 이벤트를 후단 버퍼가 복원할 수 없다는 결론을 생략했다. C45만 확인한다. 패키지별 조건과 EDOT의 모든 배포 형태별 기능 단계는 미결로 둔다.

[절별 모델 응답](batch-retryitem-reader.jsonl)과 [전이 시험](../../../labs/editorial-103/reader/transfer/)은 실제 초독자 시험을 대신하지 않는다. C26은 보류한다. C06·08·21·42~44는 전체 주장과 인용 위치, 버전별 예외를 끝까지 확인해야 한다. V01·02·06·10을 개정본에서 재검토하고 V03을 추가 확인했다. V04·05·07·08·09·11은 연구와 반대 근거, 과거 실험 한계, 공개 범위, 양 언어 교정과 독자 동선을 더 확인해야 한다. 최종 승인은 보류한다.

최종 한영 원고를 Chrome에서 320px·1280px로 열어 표와 이동 경로를 확인했다. 핵심 판단으로 직접 들어간 두 화면 폭 모두 문서 가로 넘침은 0px였다. 390px에서 해당 단락의 문장과 코드가 잘리지 않는지 별도로 읽었다. 독립형 실습 대신 본문에 입력과 질문 및 관측 결과를 실었다.

## 2026-12-23 · 같은 ID가 같은 값을 보장하는가

- V08 ingest/01-choose-collector.md · 한국어 0e32e4a, 영어 7b2b670. 한 시간 중단 후 파일을 지워도 되는지 묻는 도입과 UDP 송신자의 한계를 각각 읽었다. 경로 선택을 먼저 두고 항목 실패 절의 끝에서만 고정 ID 예외를 다룬다. 두 언어의 충돌은 항목 응답이고 GET은 저장값이다. 재전송 전에 사본을 보관하라는 권고와 수집기 자동 재시도 미검증 조건이 같다.

C08 · [2-1](../../collections/02-ingest.md)과 [출처 목록](batch-retryitem-sources.tsv)을 재대조했다. 424 Internal queues의 제한은 사용자 설정에 해당한다. 361의 Stack GA와 443의 9.2+ 미리 보기를 구별한다. 430에서 9.2 Elasticsearch 출력의 자체 모니터링과 Collector 전용 구성의 Fleet 등록 불가를 확인했다. 450 Filestream 2.5.1, 1482 HTTP Endpoint 2.5.1, 1481 CEL 1.21.1은 Basic 표기이며 9.x 최소 Kibana는 각각 9.4.0, 9.0.0, 9.4.2다. 566의 자체 관리형에서 integration별 출력은 Enterprise, Kibana의 Logstash 중앙 관리는 Platinum·Enterprise와 기존 Gold다. Hosted 표의 해당 두 행은 각각 Enterprise와 전 등급이다. 계약 적용 여부는 확인 필요.

원래 자동 ID 사례로는 충돌 후 삭제 여부를 정할 수 없다. 121의 items와 [Create API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-create)의 기존 ID 조건을 읽고 [사전 예상](../../../labs/editorial-103/conflicts-and-exclusions/plan.ko.md)과 1634의 두 원본을 대조했다. 운영 책임자의 반론은 409라면 원본을 지워도 된다는 것이다. 두 회차 모두 충돌 2건 중 1건에서 수량이 달랐다. 시니어 검토에서는 나중 값이 정정본인지 지연된 옛 값인지 알 수 없다는 반론을 채택했다. 송신 이력 없이 덮어쓰지 않는다. 대상이 달라지면 충돌조차 전제하지 않는다. 이전 source-and-retry도 재검산했다. field-validation의 네 경로 × 중단 두 조건 × 두 회차에서 마지막 조회와 재개 시각 차이, 각 16,000건의 total·unique, missing·extra를 다시 읽었다. PQ 정상 차이는 0.9840초다. 과거의 개별 송신 기록을 새로 얻은 것은 아니다.

[모델 응답](section47-retryitem-reader.jsonl)은 선택 5/6 일치. 실제 출고량 질문에 영어는 GET 수량으로 아니라고 답했다. 한국어는 정보 부족을 골랐지만 이유가 구체적이지 않았다. 실제 독자와 전체 판단 이해는 확인하지 못했다. C06·21·26·42~44와 최종 승인을 보류한다.

한영 합본에서 Chrome 320·1280px 일반 진입과 언어 전환, 표, 핵심 판단 직접 진입을 확인했다. 문서 가로 넘침은 없었다. 390px에서도 판단 문단을 읽었다. 본문에 예측과 결과를 싣는 예제라 별도 조작형 실습의 초기화 시험은 수행하지 않았다.

## 2026-12-25 · 수집과 검색의 누락 재심

- V11 ingest/01-choose-collector.md · 16회 수집 관측, 두 충돌의 값과 200 noop에 대한 원본 보존 및 승인된 폐기 예외를 한영에서 확인했다. 송신 단계 유실의 대리 독해가 갈려 V09를 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch95-review.md).

## 2026-12-25 · 조건과 관측 시점 재심

- V11 ingest/01-choose-collector.md · 512바이트 단위로 본 출력 편차와 사본 없는 UDP, 승인된 폐기와 재전송의 차이를 대조했다. 모델의 한국어 단답과 설명이 달라 C26·V09 보류. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch103-review.md).

## 107회차 후속

- V07 ingest/01-choose-collector.md 입력은 합성 로그와 저자 실험(labs, MIT)이고 그림은 본문 Mermaid 하나다. 이미지와 외부 데이터가 없다. [107회차 검토](batch107-review.md)
- V09 ingest/01-choose-collector.md 한국어 단답 불일치를 31b 진단으로 소형 모델 문제로 판단했다. 추가 응답은 한영 모두 송신 쪽 보관·재전송 가능 여부를 첫 확인으로 꼽았다. 320·1280px 일반 진입과 직접 진입을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [107회차 검토](batch107-review.md)

## 2026-12-26 · 효과 주장과 출처 계보 재심

- V04 ingest/01-choose-collector.md · 2026-12-26에 Elastic 원문 17개를 다시 받아(16개 해시 동일, 구독표 행 동일) 정의·의무(Agent 메모리 큐만 설정 가능, PQ 기본 memory·GA·비복제·checkpoint 1024, Collector 9.2 GA·input package 9.2 Preview·Fleet 등록 불가·syslog receiver 9.6.0, integration-level outputs GA·구독 Enterprise, 패키지 4종 Basic·최소 Kibana)와 구현 관측(Filebeat·Agent·Logstash 9.5.5, ES 9.6.0 Basic·Trial, Kafka 3.9.1, 고정 SHA)을 나눴다. 효과 주장(디스크 큐 성능 비용, checkpoint.writes 1의 처리량 저하, 최소 2대, 조건부 직접 전송 우선)은 Elastic 문서에 귀속되고, 경로별 전량 확인 시간·누락 0건·재전송 중복은 회차와 설정에 한정해 순서를 일반화하지 않는다. 2023–2026 동료 심사 비교 연구와 반대 결과는 찾지 못했다(MIOT'22는 범위 밖, arXiv 2512.16146은 프리프린트). 7.17 PQ·배포 문서와 Fleet 8.17에서 지침이 같음을 확인했고, Filebeat 9.0.0에서 기본 식별이 fingerprint로 바뀐 것(1024바이트 기준의 시작)을 확인했다. 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. 구판 수집 아키텍처 문서는 대조하지 못했다. [128회차](batch128-review.md). 문헌 탐색은 일반 웹 검색 기준이며 학술 데이터베이스를 직접 조회하지 않았다. [128회차](batch128-review.md)

## 158회차 기존 관찰과 적용 범위

[재검산](batch158-review.md) · [출처](batch158-sources.tsv)

- V05 ingest/01-choose-collector.md [원본 목록](../../../labs/editorial-103/record-sets)과 [부분 성공](../../../labs/editorial-103/source-and-retry) 및 [충돌](../../../labs/editorial-103/conflicts-and-exclusions)에서 입력과 기대 응답을 명시한 계획·실행기를 비교했다. 저장 시각과 캡처 시각이 구분되는 47회차는 명시한 ID와 값 1·1·2에서 생성 요청 201·409·409와 읽은 값 1·1·1이었다. 같은 409라도 다른 값을 재전송한 경우가 있다. 15·25회차는 첫 요청 시작 시각을 따로 보존하지 않았다. 두 기록 모두 자동 ID를 쓴 일괄 요청의 201·400 뒤 전체를 재전송하면 a 두 건, b 한 건이다. 실패한 항목만 고르면 하나씩이다. 원본과 실패 항목을 구분하지 못하면 선별 재전송을 보류한다.
- V09 ingest/01-choose-collector.md 원본 재전송이 불가능하면 손실 지점 뒤의 버퍼로 복구할 수 없다. 확인할 복사본과 대조 시점을 구별했다.
- V11 ingest/01-choose-collector.md 각 언어의 32종 41회 인용과 두 개의 요점 진입 경로를 대조했다. 재전송할 대상이 중복되거나 이미 원본을 지운 경우를 구분했다.
