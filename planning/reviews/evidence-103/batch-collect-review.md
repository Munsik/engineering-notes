# 수집기 선택 가이드 검토

## 편집 전 계획

- 시작 시각은 2026년 12월 21일 23시 34분 25초(KST)입니다.
- 서버 파일과 네트워크 장비 로그를 함께 운영하고 수집 경로를 승인하는 엔지니어가 독자입니다.
- 출력이 한 시간 멈추면 어느 사본을 다시 읽을 수 있을까요?
- 수신기를 교체할 때 이전 노드가 받은 데이터는 누가 복구할까요?
- 같은 데이터를 두 소비자가 읽거나 과거 시점부터 다시 처리해야 할까요?
- 판단할 사항은 직접 전송으로 충분한지, 어느 구간에 relay, Logstash PQ, Kafka가 필요한지입니다.
- 가까운 글은 02 파싱 위치, 03 수집 중단 대응, 04 UDP, 07 용량 산정입니다. 이 글은 경로 선택에 집중합니다.
- 검증 범위는 9.x 공식 문서와 기존 16,000건 실험입니다. 짧은 출력 중단 결과를 장기 장애, 노드 유실, 운영 처리량으로 일반화하지 않습니다.

## 2026년 12월 21일 근거 대조

검토한 원문은 3784253afe759872f5662df5c55c507de0a6a796의 수집 01 한영판입니다. 자체 운영과 Elastic Cloud Hosted에서 수집기를 직접 운영하는 경우에 한정했습니다. Serverless, ECE, ECK별 배포 방법과 보안 탐지 실습은 범위 밖입니다. 신규 글이나 외부 데이터셋을 추가하지 않았습니다.

- [수집 구성 표](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)와 [Logstash 출력 설명](https://www.elastic.co/docs/reference/fleet/logstash-output)을 대조했습니다. 변환이 없어도 프록시가 필요할 수 있습니다. Agent integration의 입력 필드를 바꾸면 Elasticsearch의 후속 처리가 실패할 수 있습니다.
- [Agent 비교의 Supported configurations와 Capabilities comparison](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison), [Filebeat의 Configure the disk queue](https://www.elastic.co/docs/reference/beats/filebeat/configuring-internal-queue)를 확인했습니다. Agent의 내부 큐 설정 제한을 모든 수집 방식에 확대하지 않았습니다.
- [PQ의 Limitations와 Configuring persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues), [Scalability와 Resiliency](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)를 확인했습니다. 기본 메모리 큐, 쓰기 체크포인트 기본값 1024, 로컬 디스크 유실, 고가용성 권장 2대와 설치 요건을 구분했습니다. HTTP는 응답 후 재시도할 수 있어 프로토콜만으로 재전송 불가라고 한 분기를 고쳤습니다.
- [출력 우선순위](https://www.elastic.co/docs/reference/fleet/integration-level-outputs)와 [중앙 관리의 Note](https://www.elastic.co/docs/reference/logstash/logstash-centralized-pipeline-management)를 확인했습니다. 구독이 지원한다면 정책별 분리가 가능해 다중 목적지라는 이유만으로 Logstash를 권하지 않습니다. 대상 클러스터의 등급 조건도 남겼습니다. Kibana의 Logstash 중앙 관리와 Fleet의 Agent 정책 관리는 별개입니다.
- [Collector 비교](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector), [패키지의 Important](https://www.elastic.co/docs/reference/fleet/otel-integrations), [배포 방식](https://www.elastic.co/docs/reference/edot-collector)을 대조했습니다. 9.2 자체 모니터링의 기본 동작과 Collector 전용 구성의 등록 제한만 명시했습니다. 모든 패키지에 같은 GA 또는 preview 시점을 적용하지 않았습니다.
- 공식 패키지 표에서 [Filestream 2.5.1](https://www.elastic.co/docs/reference/integrations/filestream), [CEL 1.21.1](https://www.elastic.co/docs/reference/integrations/cel), [HTTP Endpoint 2.5.1](https://www.elastic.co/docs/reference/integrations/http_endpoint), [Kafka Log Consumer 2.1.3](https://www.elastic.co/docs/reference/integrations/kafka_log)의 Basic 표기와 최소 Kibana 버전을 확인했습니다. 설치한 버전에 맞는 패키지 선택은 배포팀이 확인해야 합니다.

## 기존 실측과 반례

[실험 조건](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation), [수집 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/collect.py)의 test, route, ls와 [원본 JSON](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation/samples)을 대조했습니다. 12월 18일 결과를 다시 계산했으며 새 실행으로 세지 않습니다. 4개 경로마다 정상과 일시 중단을 두 번씩 측정한 16회입니다. 파일마다 기대 순번 0부터 15,999까지, 512바이트씩입니다. 전체와 고유 건수가 각 16,000이고 누락과 범위 밖 순번이 없었습니다. 완료를 관측하고 3초 뒤에 조회했으므로 이후 재시도는 알 수 없습니다.

PQ 정상 완료 두 값은 4.7758초와 3.7918초입니다. 표시 전에 뺀 0.9840초가 표의 0.98초인 이유를 양쪽에 넣었습니다. 중단 조건은 재개 명령 반환까지 10.2536초에서 10.5167초이며 마지막 관측 시각에서 이 값을 각각 뺐습니다. 메모리 큐와 Kafka의 두 번째 마지막 조회 구간이 겹치고 실행 순서도 고정이라 일반적인 속도 우열은 보류했습니다.

직접 전송은 두 번 모두 전량을 가장 빨리 확인했고 중단 후 누락도 없었습니다. 그러나 파일을 보관한 조건입니다. 파일을 지우기 전에 읽었다면 전체 복구 시간이 보관 시간보다 길어도 해당 파일을 잃지 않을 수 있습니다. 양쪽 도입과 흐름도에서 삭제 시각과 실제 읽은 위치를 비교하도록 고쳤습니다. 수신기 이중화 후 새 입력이 정상이어도 기존 PQ는 남습니다. 따라서 교체 전에 잔량과 기존 ID를 확인합니다.

남은 질문은 각 현장의 재시도 기간, 원본 삭제 시각, 큐 소진 시간과 장애 시 누락 허용 범위입니다. 한 시간 중단과 20분 복구는 계산 예시입니다. 실험으로 강제 종료, 브로커 장애, 실제 장기 부하의 결과를 확인하지 않았습니다. 최종 통합본의 실습 연결, 출처·권리 표시 및 빌드 검사는 별도 대조 대상입니다.
2026년 12월 21일 23시 38분 31초(KST)에 기존 자료 검토를 마쳤습니다.

## 통합 후 재심 · 2026-12-21

- V01 ingest/01-choose-collector.md main 8261b4a와 열린 Draft #100 3784253, 열린 #101·102와 작업 트리의 변경 경로를 확인했다. 한영 색인과 본문, [체크리스트 차이와 권리 범위](project-v1.md), 출처·문체·용어 기준을 대조했다. main의 49개에 PR에서 추가한 다섯 항목을 유지했다. 저자 표기 확인은 [기록](../asset-sources.md)을 따랐다. 공개 시점의 권리 재확인은 남아 있다.
- [본문 출처와 지문](batch-collect-sources.tsv)은 양쪽에서 같은 집합이다. 모든 문장과 출처의 의미 대조를 완료한 것은 아니다.
- [사전 계획, 원본과 검산](../../../labs/editorial-103/record-sets/) 08533d5. 새로 구성한 자체 관리형 Elasticsearch 9.6.0 Basic 노드 두 대에서 같은 요청을 순차 실행했다. 합성 입력의 상태 코드와 결과 내역은 두 회차 사이에 차이가 없었다. historical.py는 과거 결과만 재계산했다.
- [첫 모델 응답](batch-collect-first.jsonl)은 한국어 106d340과 영어 78e23a5의 결과다. 한국어 ba71757과 영어 c49b5b6에서 핵심 판단을 다시 쓰고 [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [전이 단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [전이 설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 재실행했다. [실험 절 문답](batch-collect-reader.jsonl)은 발췌문과 질문의 지문이 일치해 재사용했다. 실제 독자는 참여하지 않았다.
- V02 ingest/01-choose-collector.md 02의 변환 위치를 정하기 전에 재전송할 사본과 수신 장애 책임부터 결정한다. 앞의 세 질문을 기준으로 기존 경로 선택 글과 색인을 개정했다. 04의 UDP 손실, 05의 순번 대조와 07의 용량 산정을 별도 주제로 유지한다.
- V06 ingest/01-choose-collector.md 송신 기준은 a와 b 각 한 번이다. 저장 슬롯 수만 맞춘 상태에서는 a,a도 2건이므로 누락 1과 중복 1이 상쇄된다. 두 번째 슬롯에 보존한 b를 쓰면 두 편차가 0이 된다. 수신 상태를 의도적으로 변경했다. 실제 송신 손실, 재전송 성공률과 업무 처리는 관측하지 않았다.
- V10 ingest/01-choose-collector.md 운영 책임자는 직접 전송이 빠르고 전량이 도착했으니 충분하다고 볼 수 있다. 보관한 파일을 제거하거나 처리 전에 수신 노드를 잃으면 이 실험의 복구 전제가 사라진다. 운영자는 영속 큐가 있으면 안심할 수 있다고 본다. 큐에 들어오기 전 손실과 체크포인트 전 종료는 각각 다른 구간이다. 파일을 다시 읽을 수 없으면 복구 완료로 판정하지 않는다.
- 자체 관리형 구독표의 Per Integration output assignment는 Enterprise, Centralized Logstash pipeline management는 Platinum과 Enterprise 및 판매 종료 Gold 열에서 확인했다. 새 계약에 과거 등급을 권하지 않는다. 같은 조건에서 장시간 부하와 장애 복구를 보장할 독립 연구를 확보하지 못했다. 원본의 경로별 시간은 재개 시점부터 따로 계산했다. 중단 조건에서 두 값의 절대 차이는 직접 0.0443초, 메모리 1.0331초, 영속 0.0671초, Kafka 0.9200초다.
- 절 시험 5/6. 영어는 합성 중복을 운영 큐의 탓으로 단정했다. 두 번의 전이 단답과 설명은 양쪽 모두 복구 불가로 답했으나 한국어 자유 응답은 재전송 사본이 필요하다는 문장만으로 버퍼 한계를 읽지 못했다. C26을 다시 열었다. C05·07·47을 확인하고 단계별 기능 상태, 주장·수치와 개별 링크의 전수 재심은 남겼다. 추가 기준 V01·02·06·10만 확인했다.
