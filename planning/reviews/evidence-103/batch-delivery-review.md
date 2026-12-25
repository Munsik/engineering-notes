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

## 2026-12-22 · ACK와 첫 조회 사이

- V01 ingest/03-no-gap-ingest.md main 8261b4a와 PR 3050eb7의 출처·문체·용어·보안 기준을 대조했다. PR의 추가 다섯 기준까지 적용했다. 열린 #101·102에 대상 파일 변경은 없었다. 한영 수집 색인의 03과 출력 교체·파일 재수집 질문의 도착점을 확인했다. 02에서 파싱을 확인한 뒤 이 글에서 중지 조건을 정하고 05에서 송신 대사를 이어 간다. 본문 CC BY 4.0, 코드 MIT와 제3자 예외를 구분했다. 기존 Fleet 그림의 권리와 실제 공개본 고지는 공개 시 다시 확인한다.

[한국어](https://github.com/Munsik/engineering-notes/commit/c57e616e19cb4e9f8629efc9a29a21fe3fcf3c37) · [영어](https://github.com/Munsik/engineering-notes/commit/86ade02a37a1544aa8d2dec8767c9913c8612d4e) · [출처 46개](batch-delivery-sources.tsv) · [측정 순서](../../../labs/editorial-103/delivery/capture.py) · [검산 코드](../../../labs/editorial-103/retries-and-revisions/recount.py)

Filebeat 출력의 acked 4000과 active 0이 처음 겹친 행 및 바로 다음 행을 읽었다. 측정 시작 후 초와 조회 건수를 표시했다. 아래는 과거 표본 재집계다.

| 원본 | 경과 초 | 조회 건수 | 다음 표본 초 | 조회 건수 |
| --- | ---: | ---: | ---: | ---: |
| [pair-1](../../../labs/editorial-103/delivery/pair-1.json) | 8.179 | 3510 | 9.185 | 4000 |
| [pair-2](../../../labs/editorial-103/delivery/pair-2.json) | 8.061 | 3900 | 9.074 | 4000 |
| [stop-1](../../../labs/editorial-103/delivery/stop-1.json) | 9.069 | 3900 | 10.086 | 4000 |
| [stop-2](../../../labs/editorial-103/delivery/stop-2.json) | 8.080 | 3900 | 9.091 | 4000 |

Filebeat와 Elasticsearch는 순차로 읽었다. 수치가 안정된 뒤 별도로 refresh를 요청하기 전부터 차이가 사라졌다. 대조군에서도 일어났으므로 중지가 원인이었다거나 1초면 충분하다고 말할 수 없다. [기존 원장 검산](../../../labs/editorial-103/delivery/check.py)은 별도 16회 송신 64000건, 저장 64260건이다. 예비 표본 네 개를 더하지 않았다.

책임자가 즉시 100건을 재전송하자고 해도 첫 차이만으로는 누락 대상을 고를 수 없다. [Refresh API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-refresh)의 검색 반영 시점과 비용을 확인해 송신 범위를 고정하고 재조회하도록 고쳤다. [Bulk 응답과 DLQ](https://www.elastic.co/docs/reference/logstash/dead-letter-queues), [출력 재시도 정책](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch)에 따라 그림과 절차에서 HTTP 200과 개별 400·404, 큐 비활성 때의 폐기를 구분했다. 이 오류를 실험에서 관측한 것은 아니다. [Fleet 설정](https://www.elastic.co/docs/reference/fleet/fleet-settings)의 통합별 출력은 구독 조건부이며 [내장 알림](https://www.elastic.co/docs/reference/fleet/alert-templates)은 설치 또는 업그레이드 전에 지원 구독이나 평가판이 필요하다. 새 단일 노드 Trial에서 Fleet 권한을 추정하지 않는다.

실무자가 순번 하나로 충분하다고 해도 [새 비교](../../../labs/editorial-103/retries-and-revisions/README.ko.md)에서 두 실행의 순번 42를 같은 ID로 쓰면 a가 빠졌다. 실행 구분값을 포함하면 b를 재시도해도 a와 b가 각 한 건이다. 독립 노드 2회 사이 편차는 0건이다. 재시도 때 실행 구분값이 바뀌면 이 판단을 적용하지 않는다. 원래 장애의 ACK 시각과 재전송 원인, PQ 복구, 배포별 조건과 수치·인용 전수 검토는 남았다.

[모델 응답](coverage36-delivery-reader.jsonl)의 선택과 근거는 [coverage36-delivery](section-questions.tsv) 한영 각 3개와 맞았다. 두 사건 보존 Y, 순번 단독으로 a 보존 N, 실제 복구 시간 U다. 새 소절만 물었으므로 기존 요점의 단답·설명 불일치 C26은 유지한다. 실제 독자와 최종 승인은 미확인이다.

### 로컬 화면 재심

한영 각 320px와 1280px에서 일반 진입, 표 9개의 마지막 셀, 언어 전환, 도입과 실험 결과의 요점 링크, 요점 직접 진입을 확인했다. 페이지 가로 넘침 0px, 도식 2개 렌더링, 본문 이미지 1개다. 390px 한영 요점 화면에서 문장과 수치가 잘리지 않았다. 이 글에는 예측과 초기화를 조작하는 별도 웹 실습이 없다. 링크한 실험 원본과 발행 사이트는 별도다. 빌드·링크·SEO·번역 검사를 통과했다. 최종 승인은 보류한다.

### 2026-12-23 · e48bfd7 기준 개정

[한국어·번역 기준](https://github.com/Munsik/engineering-notes/commit/1a30992a62a497fe62eb248480bd37bd0860000e) · [영어](https://github.com/Munsik/engineering-notes/commit/de4e3cbee62265720a8efb9be59c056cddc88587) · [실행 전 계획](../../../labs/editorial-103/visibility-and-rollover/plan.ko.md) · [원본 1632](../../../labs/editorial-103/visibility-and-rollover/README.ko.md)

- C08 · [2-3](../../collections/02-ingest.md)과 [출처표](batch-delivery-sources.tsv) 461 Persistent queues에서 queue.checkpoint.writes 기본 1024, 1일 때 디스크 비용, queue.drain과 비복제 한계를 확인했다. 458의 Beats 구간 ACK와 TCP·UDP 자체의 애플리케이션 확인 부재를 분리한다. PQ에 쓴 입력이 주는 ACK는 출력 완료가 아니다. 440의 loadbalance를 끄면 호스트를 무작위로 골라 응답이 없을 때 바꾼다. 가득 찬 메모리 큐는 새 입력을 받지 못한다. Fleet 자동 업그레이드의 10분과 대수×0.03초 중 큰 값은 배포 기간이며 개별 재시작 시간은 확인 필요다. 입력별 유실, PQ 페이지 손상 후 복구 범위와 플러그인별 ACK 시점도 확인 필요다. Fleet의 기본 제공 범위와 구독 또는 평가판이 필요한 내장 알림의 구분을 유지했다.
- 325 Write index와 121 create, 1632 first·same·next의 Bulk 항목을 대조했다. 수집 책임자가 ID를 고정해도 롤오버 전후 두 번 모두 상태 201·409·201, 검색 사본 수 1·1·2였다. 시니어 운영자가 409를 정상 재시도라고 봐도 원본과의 동일성은 상태만으로 입증하지 못한다. 1332 v12.1.6 Retry policy에서 항목 409는 경고 후 폐기한다. 이번 직접 API 시험에서는 Logstash를 거치지 않아 당시 플러그인 동작으로 소급하지 않았다. 송신 원본과 인덱스별 사본의 차이를 해소해야 다음 중지를 검토한다.
- delivery/check.py로 저장된 16개 시험의 송신 64,000건과 저장 64,260건을 다시 셌다. retries-and-revisions의 일반 인덱스는 실행별 키로 a와 b가 각각 남았다. 이번 시험은 사건 하나와 쓰기 인덱스 두 개다. 과거 UDP 중복 원인은 미확인이다.
- V08 ingest/03-no-gap-ingest.md · 한영 도입의 멈춘 수집기에 남은 로그부터 PQ, 순차 업그레이드, 순번 재시작 절까지 읽었다. 일반 인덱스와 데이터 스트림에서 같은 ID를 재사용할 때 쓰기 대상이 바뀌는 조건을 이어 설명했다. [절별 모델 응답](section45-delivery-reader.jsonl)은 첫 재시도 201 여부 N, 최종 두 사본 Y, 30초 경과 U로 한영 6개 모두 근거와 일치했다.

수집 03의 첫 합본은 한국어 수치 추출기가 ‘409만으로’를 4,090,000으로 읽어 영어와 불일치했다. 두 언어 모두 Bulk 항목의 상태 코드임을 명시했다. [수집 03 한국어·최종 번역 기준](https://github.com/Munsik/engineering-notes/commit/6bfdccff6db29286f7a042000c52803c4e3a2a60) · [수집 03 영어](https://github.com/Munsik/engineering-notes/commit/4ac9b8e9cbdd6aeceded7327cb21ca2936c319fb). 검사 코드는 그대로 두고 05:42:35~05:43:20 한영 발췌문 모델 시험을 다시 수행했다. 05:43:21~05:43:29 최종 원고의 원본·참조·독해 회귀 검사를 재확인했다.

05:43:20~05:46:41 두 글의 최종 원고를 합쳐 빌드하고 링크 251쪽, SEO 250쪽, 번역과 저장 응답 검사를 마쳤다. 로컬에서 한영 각 320·1280px 일반 진입과 언어 전환, 요점 링크와 직접 진입, 도식 2개, 이미지 1개, 표 9개의 마지막 셀을 확인했다. 페이지 가로 넘침은 0px였다. 390px 요점 화면도 직접 읽었다. 별도 조작형 웹 실습은 없으며 실제 독자와 실사이트는 미확인이다.

새 발췌문 시험으로 기존 요점의 독해 불일치를 해소하지 않았다. 과거 원본, 배포 형태별 기능 상태와 문장·수치·인용 전수 확인이 남아 C06·12·13·21·26·42·43·44·45 및 V04·05·07·09·11은 보류한다.

## 2026-12-24 · 한영 재심

다음 수집기 중단 전 재전송할 순번을 먼저 고른다. 500건/초에서 4,000개가 4,130건이 된 회차에 1950~2079만 두 번 저장됐다. 누락 0과 초과 130은 별개다. 10회 정상 종료의 중복 0을 장애 종료나 다음 실행에 보장하지 않는다. 재시도 내역이 없으면 중복 원인은 보류한다. [검산·독해·화면](batch64-review.md)에서 V02·03·06·08·10의 개정 범위와 V04·05·07·09·11의 확인 한계를 구분한다. C26을 보류한다.

## 2026-12-25 · 누락과 수신 경로 재심

- V11 ingest/03-no-gap-ingest.md 한영에서 4,000건과 초과 130건, 실행별 42번 누락, 출력 등급과 복귀 조건, take_over 베타 표기와 다음 중단 보류를 확인했다. 한국어 선택 제한에서 판단이 바뀌어 V09는 미결이다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch90-review.md).

## 2026-12-26 · 출력 보장의 문서 범위와 요점 재심

- V04 ingest/03-no-gap-ingest.md · 정의(출력·입력 문서), 구현(시험 관측), 효과 주장(없음)을 나누고 기능 단계·버전 조건·문서 간 단계 차이를 출처와 함께 남겼다. [121회차](batch121-review.md)
- V09 ingest/03-no-gap-ingest.md · 한영 요점의 결정·사례·첫 기록·전환 조건이 같다. 기대 Y인 전이 질문에 31b 단답·설명형이 한영 Y로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다.
