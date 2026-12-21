# 수집 03 · 다음 수집기를 언제 멈출 수 있나

2026-12-21 · [한국어](../../../src/content/docs/ingest/03-no-gap-ingest.md) · [영어](../../../src/content/docs/en/ingest/03-no-gap-ingest.md) · 0d6d025에서 개정

- V02 ingest/03-no-gap-ingest.md 다음 노드의 작업 승인자는 ACK를 받았으면 저장도 끝났는지, 출력 합계가 늘어난 만큼 중복됐는지, 큐가 비었는데도 언제 중지를 미룰지 묻는다. 02는 파싱, 05는 송수신 대사가 목적이다. 이 글은 전환 후 다음 작업을 시작할 조건에 집중한다. 재시작 후 복구 시간과 손실률 추정은 제외했다.
- V03 ingest/03-no-gap-ingest.md 수집을 재개한 뒤 점검을 끝낼 수 있는지 [한국어](../../../src/content/docs/ingest/index.md)와 [영어](../../../src/content/docs/en/ingest/index.md) 경로를 대조했다. 03에서 입력이 우회했는지, 대기열이 줄었는지, 송신과 저장 순번의 차이가 무엇인지 남기고 04에서 UDP 수신 경계를, 05에서 누락과 초과 사본을 대조한다. 06의 흐름 지표만으로 종결하지 않는다.
- V06 ingest/03-no-gap-ingest.md [첫 중지](../../../labs/replay/results/udp-1-stop-500.json)와 [두 번째 중지](../../../labs/replay/results/udp-2-stop-500.json)에서 송신 성공한 0~3,999번이 각 한 번씩 저장돼야 한다. 압축된 ids를 풀어 빈도를 두 번 계산했다. 첫 회차에 모두 한 번씩, 둘째 회차에 3,870개는 한 번, 1,950~2,079번은 두 번이다. 마지막 out의 total/failed는 4,130/130과 4,260/260이다. acked는 모두 4,000이다. 당시 경로별 응답 시각과 문서 ID가 빠져 있어 원인과 피해는 미확인이다.
- V10 ingest/03-no-gap-ingest.md 책임자가 failed 130건이면 전환을 중단하자고 할 때 후속 정상 종료 열 번은 모두 중복이 없었다. 반대로 실무자가 ACK 4,000건이면 진행하자고 할 때 과거 두 번째 회차가 반례다. [후속 시험](../../../labs/editorial-103/delivery)의 자동 ID와 고정 ID에서 응답을 늦추자 처리량 합계는 각각 4,130건으로 같아도 저장은 4,130건과 4,000건이었다. 일반 인덱스의 같은 키와 덮어쓰기 조건을 빼면 동일한 결과를 전제할 수 없다. 두 회차 간 중복 수 차이는 각 조건에서 0건이다. 송신 목록이 없으면 누락 판정을 보류한다. 재검토는 모델이 수행했다.

## 원본과 출처

[원장 검산기](../../../labs/editorial-103/delivery/check.py)에서 TSV 32개와 송신 64,000행, 저장 64,260행을 대조했다. 여러 조건을 합친 검산 건수다. 원본 재집계와 새 제품 실행을 구분했다. [Fleet의 출력 전환](../../../labs/ingest/no-gap/results/fleet-output-change.csv)은 한 차례에 누적 문서가 1천, 2천, 2천, 3천, 3천, 4천, 4천으로 바뀌었다. 매 단계 재전송이 발생했다는 표현을 삭제했다.

C05 · 기획 2-3의 [배포 권고](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)에서 가용성을 위한 최소 두 노드, [영속 큐의 한계와 checkpoint](https://www.elastic.co/docs/reference/logstash/persistent-queues)에서 TCP·UDP 확인 응답 부재와 비정상 종료의 한계를 확인했다. [Agent 출력](https://www.elastic.co/docs/reference/fleet/logstash-output)의 loadbalance와 [설정](https://www.elastic.co/docs/reference/fleet/ls-output-settings)의 대상 클러스터 자산 설치를 대조했다. [PQ](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/lspq)와 [Kafka](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/agent-kafka-es) 참조 구성은 실험 범위와 다르다. [업그레이드](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)의 10대 기준을 정책 자동 마이너·패치 업그레이드로 좁혔다. 부하 분산기에서 제외한 채 입력 증가를 요구하던 절차를 복귀 후 확인으로 고쳤다.

[Filebeat 출력 지표](https://www.elastic.co/docs/reference/beats/filebeat/understand-filebeat-logs), [중복](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication), [출력 UUID 변경](https://www.elastic.co/docs/reference/fleet/fleet-settings-changing-outputs), [내장 경보](https://www.elastic.co/docs/reference/fleet/alert-templates)의 설치 전 구독과 기본 비활성 조건을 확인했다. 실제 배포의 구독 등급, 과거 Kafka 409 응답, 강제 종료와 PQ 복구, 전체 인용·버전별 기본값, 독립적인 실제 독자 검토는 보류한다.

## 통합 재심 · 2026-12-21

[격리 시험과 원본](../../../labs/editorial-103/receipt-and-analysis/README.ko.md) · [출처 ID와 조회 당시 해시](batch-delivery-sources.tsv) · [검토표](matrix.tsv)

두 차례 모두 같은 순번으로 보낸 두 쓰기가 자동 ID에서는 문서 두 건, 고정 ID에서는 한 건으로 남았다. 후자는 두 번째 쓰기가 첫 문서를 갱신했다. 단일 일반 인덱스 안에서의 비교다. 과거 전송 과정에서 응답이 실제로 늦어졌는지는 복원할 수 없다. 이 실험은 지연이나 재시도를 유발하지 않았다.

C47 · 부하 분산기에 복귀한 다음 입력이 느는지 확인하도록 순서를 맞췄다. 송신 대사와 출력 지표를 구분하고 두 언어에서 누락, 초과 사본, 평시 비율의 한계를 다시 읽었다. 두 본문에 em dash가 없다.

C26 · 첫 영문 자유 응답은 송신 목록이 없다고 가정했다. 전환 보류 조건을 분리하고 평시 중복률을 추정할 수 없다는 문장을 추가했다. 재심에서도 한영 자유 응답 모두 평시 비율의 한계를 직접 답하지 않았다. 빠진 순번을 대조할지 묻는 단답은 전후 모두 한국어 Y, 영어 N이었다. 근거를 요청하면 두 언어 모두 Y였다. 첫 영문 발췌 시험은 시각이 미상이라고 설명하고도 N을 골랐다. 재전송의 원인과 시점이 각각 불명임을 명시했다. 독해 미결로 돌린다.

[첫 응답](batch-delivery-first.jsonl)은 한국어 [17205c4](https://github.com/Munsik/engineering-notes/commit/17205c4929b0d09fabde969fdbccf9bfc224d0d2), 영어 [9765056](https://github.com/Munsik/engineering-notes/commit/9765056c80e086b6269264da38776a5b5831620c) 기준이다. 재심은 한국어 [d6b4541](https://github.com/Munsik/engineering-notes/commit/d6b45417aa16473e80d58237b7b74af1ead38fab), 영어 [dbee304](https://github.com/Munsik/engineering-notes/commit/dbee3041df65ffc8371ace9cf3de0c7e5e0b1164)에서 [자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [이유](../../../labs/editorial-103/reader/transfer/explain.jsonl)를 대조했다. [발췌 질문](section-questions.tsv)과 [재시험 원본](batch-delivery-reader.jsonl)에서 판정 기호는 6/6 일치했다.

두 언어의 일반 진입과 언어 전환, 표와 링크를 로컬 빌드에서 320px와 1,280px로 확인했다. 원고 내부의 대화형 실습은 없다. 외부 실습 환경, 실제 독자의 이해도와 실사이트 동작은 미확인이다. 위의 독해 검사는 모델 대리 시험이다. 추가 지침은 V02·03·06·10의 기재 범위만 확인했다. 다른 항목과 최종 승인은 보류한다.
