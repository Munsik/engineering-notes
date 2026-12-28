# 수집 04 · UDP 수신 버퍼를 늘릴 근거

2026-12-21 · [한국어](../../../src/content/docs/ingest/04-syslog-udp.md) · [영어](../../../src/content/docs/en/ingest/04-syslog-udp.md) · cfb9d62에서 개정

- V02 ingest/04-syslog-udp.md UDP 장비의 수집 담당자가 피크 뒤 버퍼를 바꿀지 판단한다. 송신 목록이 없어도 누락률을 계산할 수 있을까? 입력 지표가 0이면 소켓을 점검하지 않아도 될까? 두 번 비교해 결과가 뒤집히면 무엇을 다시 측정할까? 수집 03은 다음 노드를 중지할 조건을 정한다. 04에서는 첫 수신기에서 누락을 확인하는 조건이 달라진다. 장비별 설정과 적정 버퍼 권고는 제외했다.
- V03 ingest/04-syslog-udp.md [한국어](../../../src/content/docs/ingest/index.md)와 [영어](../../../src/content/docs/en/ingest/index.md)에서 재시작 뒤 수집 점검을 끝내는 경로를 확인했다. 직접 진입해도 첫 UDP 구간의 한계를 밝히고 같은 시간의 송신 순번, 소켓 드롭 증가, 입력 수신과 출력 ACK, 저장한 고유 순번을 기록한다. 05에서 누락과 추가 사본을 분리하고 06에서 다시 셀 시점과 담당자를 정한다. 08이 참조하는 두 언어의 절 주소는 유지했다.
- V06 ingest/04-syslog-udp.md 송신 성공한 순번마다 한 문서가 남아야 한다. [소켓까지 계측한 두 번째 중지](../../../labs/controlled/results/path-2-stop-256.json)에서 분모 64,000개, 수신과 ACK 각 51,706개, 저장 53,306건이다. 누락 12,294개와 추가 사본 1,600건을 상계하지 않는다. 포트 5514 소켓 드롭과 네트워크 네임스페이스 수신 버퍼 오류가 각각 12,294건 늘었다. 입력 지표 표본은 모두 0이었다. 업무 로그에 실제로 끼친 영향은 이 합성 입력으로 알 수 없다.
- V10 ingest/04-syslog-udp.md 책임자가 모든 수신기의 버퍼를 키우자고 하면 메모리 비용과 두 회차의 반대 결과를 함께 본다. Logstash 두 대에서 요청 버퍼를 64 KiB에서 256 KiB로 바꿨을 때 누락은 1회차 30,483→1,144개, 2회차 3,355→8,734개였다. 실무자가 커널 전체 수치로 특정 장비에 책임을 돌리면 같은 네임스페이스의 다른 트래픽도 집계되는지 묻는다. 소켓 기록을 빼면 귀속을, 송신 목록을 빼면 전체 비율을 보류한다. 출력 지연과 공유 VM 부하를 구분할 수 없어서 두 회차를 근거로 적정 크기를 정하지 않았다. 모델 반론 검토이며 실제 책임자나 초독자가 참여하지 않았다.

## 원본 대조

[재생 자료](../../../labs/replay/udp.py)의 [중지 1회](../../../labs/replay/results/udp-1-stop-8000.json)와 [중지 2회](../../../labs/replay/results/udp-2-stop-8000.json)는 각각 누락 25,480개와 13,937개였다. 표의 반올림값을 뺀 18.03%p 대신 원본 차이 11,543 ÷ 64,000 × 100 = 18.0359375%p를 18.04%p로 표기했다. 두 번 모두 추가 사본은 1,600건이다. 소켓을 계측한 별도 비교의 누락 수로 이 시험의 유실 위치를 추정하지 않는다.

기존 UDP 12개와 [통제 비교](../../../labs/controlled/kernel.py) 8개의 압축 순번 목록을 분리된 두 프로세스에서 다시 풀었다. 송신 오류와 범위 밖 ID가 없음을 확인했다. 송신 성공 수에서 고유 순번 수를 빼고, 저장 수에서도 고유 순번 수를 뺐다. 두 계산 결과가 20개 모두 같았다. [루프백 기록](../../../labs/editorial-103/udp/counts.json)도 검산했다. 버퍼 요청 4 KiB에서는 누락 55개, 128 KiB에서는 0개로 두 번 모두 같았다. 재계산은 새 송신 시험에 포함하지 않았다.

## 기획과 원전

C05 · [기획 2-4](../../collections/02-ingest.md)의 공식 출처를 다음 범위에서 확인했다.

- [Filebeat UDP](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)의 9.2.0 읽기 분리와 Metrics에서 Linux의 두 지표를 확인했다. [기존 입력](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-syslog)은 8.14.0부터 사용 중단 예정이며 [프로세서](https://www.elastic.co/docs/reference/beats/filebeat/syslog)는 메시지를 파싱한다. [Logstash 배포](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)의 TCP와 UDP 구간에는 애플리케이션 확인 응답이 없다.
- [Linux 네트워크 설정](https://docs.kernel.org/admin-guide/sysctl/net.html)의 rmem_max와 netdev_max_backlog, [socket(7)](https://man7.org/linux/man-pages/man7/socket.7.html)의 SO_RCVBUF 반환값을 대조했다. [rsyslog 대기열](https://docs.rsyslog.com/doc/concepts/queues.html)의 종료 시 저장, [omfwd](https://docs.rsyslog.com/doc/configuration/modules/omfwd.html)의 TLS 전용 모드와 [omrelp](https://docs.rsyslog.com/doc/configuration/modules/omrelp.html)를 구분했다. 단순히 TCP 6514를 지정해도 TLS가 켜지지 않는다.
- [nginx](https://nginx.org/en/docs/stream/ngx_stream_proxy_module.html)의 proxy_responses 0은 응답을 기다리지 않는다. [NGINX Plus 능동 점검](https://docs.f5.com/nginx/admin-guide/load-balancer/udp-health-check/)과 [HAProxy 2.9](https://www.haproxy.com/documentation/haproxy-configuration-tutorials/protocol-support/syslog/)의 별도 TCP 또는 agent 점검을 구별했다. 분산만 설정하면 중단된 수신기가 자동 제외된다는 단정을 삭제했다.

C07 · [Custom UDP Logs 2.5.1](https://www.elastic.co/docs/reference/integrations/udp)은 Basic, 최소 Kibana 9.4.0이다. [Elastic Agent 2.9.8 통합 패키지](https://www.elastic.co/docs/reference/integrations/elastic_agent)도 Basic이다. [공식 UDP 패키지](https://epr.elastic.co/epr/udp/udp-2.5.1.zip)의 manifest.yml에서 max_message_size 기본 10KiB와 read_buffer_size, agent/input/udp.yml.hbs에서 read_buffer 전달을 확인했다. 두 조회의 SHA-256은 `9b71fe29ee085ce91c66a7b42107b807c24b21f31721d9da6fdcc124073bb0fb`로 같다. [HAProxy 범용 UDP 모듈](https://www.haproxy.com/documentation/haproxy-enterprise/enterprise-modules/udp-load-balancing/installation/)의 Enterprise 2.8r1 이상 요건도 별도로 적었다. 실제 구독이나 전체 구성의 이용 권한은 판정하지 않았다.

C47 · 두 언어 모두 운영자가 버퍼 변경을 보류할 조건과 반복 비교 순서를 앞세웠다. 단정적 이중화 설명과 동일한 도입을 반복한 대기열 설명을 고쳤다. em dash는 양쪽 모두 없다.

C06·08·21·42·43·44는 미결이다. 입력 gauge와 저장 형식이 달라질 수 있어 [INCREASE의 지원 자료형](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase)을 확인하고 counter일 때만 조회하도록 한정했다. 과거 모니터링 인덱스의 매핑, 11월 화면에 해당하는 송신 원본, System 통합 설정 위치, relay와 VIP 전환 결과, 모든 인용과 배포별 기본값을 전수 확인하지 못했다.

## 통합 재심 · 2026-12-21

[실행 기준과 원본](../../../labs/editorial-103/udp-and-cutover/README.ko.md) · [편별 출처와 해시](batch-packet-sources.tsv) · 한국어 [ea73d33](https://github.com/Munsik/engineering-notes/commit/ea73d3350584e8010d918499ae0b8fd7056bea82) · 영어 [e1fb197](https://github.com/Munsik/engineering-notes/commit/e1fb1972a027800a650c11a946d1d52448d0ccc3)

송신 뒤에 읽기 시작한 512바이트 데이터그램 64개 중 작은 버퍼에서 7개, 큰 버퍼에서 64개가 도착했다. 회차 간 차이는 없다. Linux가 돌려준 값은 8,192와 425,984바이트였다. 기존 4바이트 시험의 9개와 비교해 메시지 크기만의 효과로 해석하지 않았다. 장비와 부하가 달라 두 시험의 결과를 합산하지 않는다.

한영 대조에서 한국어에만 500이 중복 표기돼 원본 검사가 실패했다. 목표 500 EPS와 관측 501 EPS를 남기고 표현을 맞췄다. 분산기 점검으로 수신 성공을 보장할 수 없다는 조건을 양쪽 색인에서도 맞췄다. 전체 구성에 대한 확인을 대신하지 않도록 기획의 설정 위치와 저장 형식, 릴레이 재시작과 VIP 전환을 구분했다.

[첫 모델 응답](batch-packet-first.jsonl)에서 영문은 입력 드롭 표본이 0이라는 이유로 과거 누락 전부가 소켓에서 발생했을 수 없다고 판단했다. 이 회차의 소켓 기록 부재를 양쪽에 명시했다. 한국어 단답은 수신 수만으로 전체 누락률을 계산할 수 있는지 묻자 개정 전과 후 모두 Y라고 했다. 영문은 N이었다. 재심 자유 응답은 양쪽 모두 누락률 0을 단정하지 않았다. 판정 형식에 따라 결과가 달라 C26은 다시 열었다. 이유를 붙이면 한국어 N, 영어 U였고 영문 설명은 누락률이 미확인이라고 답했다. 영문 발췌 재심 역시 소켓에서 사라진 수량은 미상이라고 답했으나 판정은 N이었다. 설명과 기호를 따로 보존했다. 재심 한국어 [192702b](https://github.com/Munsik/engineering-notes/commit/192702b2e0c41ec0ee50984d92bd747298cf2ef3) · 영어 [bef7f77](https://github.com/Munsik/engineering-notes/commit/bef7f77f4b8abf7b167a68d70ead8be7dad8cc3e)

[발췌 질문](section-questions.tsv)의 [최종 응답](batch-packet-reader.jsonl)에서 기대 기호와 일치한 답은 5/6건이다. en Were all 25,480 missing IDs in the first stop trial at a target of 8,000 EPS dropped at the receiving socket? 기대 U, 관측 N.

[자유 응답](../../../labs/editorial-103/reader/after.jsonl), [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl), [근거 포함](../../../labs/editorial-103/reader/transfer/explain.jsonl)을 분리했다. 질문과 본문 발췌의 해시가 같을 때 기존 응답을 재사용했다. 실제 초독자 시험은 미확인이다. 로컬 빌드에서 한영 본문 진입, 표 너비, 핵심 판단 링크와 언어 전환을 320px와 1,280px에서 확인했다. 본문에 별도 예측·초기화 위젯은 없다. 외부 실습과 실사이트는 미확인이다. 추가 기준 V02·03·06·10의 명시한 범위만 기록하고 최종 승인을 보류한다.

## 2026-12-22 · 수신 건수가 같은 두 기록

[한국어 및 번역 기준](https://github.com/Munsik/engineering-notes/commit/42162f0f6ea9bfa4636bb4318099f18a69f0d527) · [영어](https://github.com/Munsik/engineering-notes/commit/be7439894c9a97ef3e2b03400671021708135425). [출처 1623과 실행 기록](../../../labs/editorial-103/receipt-and-silence/README.ko.md)에서 사전 비교 조건, run1.json, run2.json을 확인할 수 있다. 9.6.0 자체 관리형 Trial 노드를 매회 새로 띄워 같은 합성 입력을 두 번 비교했다. 결론은 정해 둔 입력과 시각에 한정한다. 실제 독자 시험은 하지 않았다.

- V01 ingest/04-syslog-udp.md main 8261b4a와 착수본 1ab09a9, 열린 PR 100·101·102, 공유 트리와 작업 경로를 확인했다. 양쪽 색인과 본문, 실험, [체크리스트 차이](project-v1.md) 49개와 추가 5개, 출처·문체·영문 용어와 권리 기준을 비교했다. 본문 CC BY 4.0, 코드 MIT, 상표와 제3자 자료는 별도다. 발행 시 LICENSE 재확인이 남는다. [기획 2-4](../../collections/02-ingest.md)의 수집 당직자는 03에서 배운 노드 중지 대응과 05의 재처리 사이에서 무엇을 누락으로 셀지 결정한다. 수신 건수로 분모를 아는가, 드롭 증가량이 같으면 원인을 특정할 수 있는가를 개정 전에 물었다. 같은 구간의 송신 성공 ID, 저장된 고유 ID, 추가 사본을 남긴다. 장비별 버퍼 용량은 정하지 않는다.

### C26 재심

송신 기록이 없을 때 추정치를 보고해도 된다는 오독을 줄이려고 한영 요점 첫 문장에 수신 건수만으로 유실률을 계산할 수 없다고 명시했다. 운영 책임자가 받은 네 건이면 충분하다고 가정해 보자. 1, 2, 2, 3을 ES|QL로 묶으면 추가 사본 한 건이다. 송신이 1~3이면 0/3, 1~4이면 1/4가 없다. 늦은 4를 넣으면 0/4로 돌아오지만 추가 사본은 한 건이다. 두 회차 차이는 0건이다. UDP 전송이나 처리량을 측정하지 않았다.

수집 담당자가 드롭 증가량을 그대로 유실 원인으로 지목한다면 개별 ID가 연결되는지부터 본다. [보관한 전송 시험](../../../labs/replay/results) 12개와 [별도 계측](../../../labs/controlled/results) 8개에서 ids를 풀어 범위와 발송 오류, 고유 순번, 추가 사본을 다시 셌다. 중지 8,000 EPS에서 64,000개 중 38,520개와 50,063개가 고유하다. 누락 25,480개와 13,937개의 차이는 18.04%p, 추가 사본은 각각 1,600건이다. 별도 path-2-stop-256의 12,294건은 소켓 드롭 증가와 같은 수일 뿐이다. 개별 ID를 매칭할 수 없고 첫 시험의 원인은 모른다. 같은 부하에서 버퍼만 바꿔 개선이 반복되지 않으면 적용을 보류한다.

[출처 대조](batch-packet-sources.tsv)에서 Custom UDP Logs 2.5.1의 Basic과 최소 Kibana 9.4.0, Filebeat UDP Metrics의 received_events_total과 Linux system_packet_drops, Logstash 배포 문서의 UDP 확인 응답 한계를 구분했다. Filebeat 결과를 패키지 성능으로 옮기지 않는다.

[종전 단답](https://github.com/Munsik/engineering-notes/blob/1ab09a9296d75fa223b7d2984361619a8e897a27/labs/editorial-103/reader/transfer/responses.jsonl)의 한국어 오답을 보존했다. 같은 질문에 [단답](../../../labs/editorial-103/reader/transfer/responses.jsonl)과 [설명](../../../labs/editorial-103/reader/transfer/explain.jsonl)은 한영 모두 N, [자유 응답](../../../labs/editorial-103/reader/after.jsonl)은 모두 송신 기록 대조를 요구했다. [새 발췌 시험](coverage38-packet-reader.jsonl)도 25%, 중복 유지, 지연 초 미상에 양쪽 모두 Y/N/U로 답했다. 핵심 판단의 조치와 반례, 도입·결과 링크를 대조해 C26을 확인한다. 문구 수정 뒤의 모델 재시험이다.

한영 Chrome 320·1280px에서 일반 진입, 표 7개씩, 도식과 이미지, 언어 전환, 요점 직접 진입을 확인했다. 페이지 넘침 0px, 390px 요점도 잘리지 않았다. C06·08·21·42·43·44는 설정·과거 원본·문장별 인용·복구 범위가 남아 보류한다.

## 2026-12-23 · 메시지 길이

[한국어](https://github.com/Munsik/engineering-notes/commit/c6a2f870f670717728cf9b3b50e84f3d3493769c) · [영어](https://github.com/Munsik/engineering-notes/commit/a8e8634d4a0dd947fa2aae780886f0ece3167876) · [원본 1627](../../../labs/editorial-103/payload-and-expiry/README.ko.md) · [출처](batch-packet-sources.tsv)

- C08. [2-4의 확인 목록](../../collections/02-ingest.md)을 다시 열었다. 358 Metrics의 큐 길이와 시스템 드롭은 Linux 전용이며 357은 8.14.0부터 폐기 예정으로 360을 안내한다. 1382의 Custom UDP Logs 2.5.1은 Basic, 최소 Kibana 9.4.0이다. [공식 패키지](https://epr.elastic.co/epr/udp/udp-2.5.1.zip) SHA-256 `9b71fe29ee085ce91c66a7b42107b807c24b21f31721d9da6fdcc124073bb0fb`의 manifest.yml과 agent/input/udp.yml.hbs를 재대조했다. read_buffer_size는 read_buffer로 전달되고 max_message_size는 기본 10KiB다. 1391·1392·1393의 syslog 전달 2.3, 분산 2.9, 일반 UDP Enterprise 모듈 2.8r1과 26의 정상 종료 시 저장 조건을 확인했다. System 입력 설정, 과거 모니터링 필드 형식, relay 재시작과 VIP 전환 결과는 확인 필요다. [기존 검산](../../../labs/editorial-103/udp-and-cutover/verify.py)의 18.0359375%p는 기존 기록에서 구했다.
- V08 ingest/04-syslog-udp.md 피크 시간대에 드롭이 0이면 어디부터 볼지 묻는 한영 도입과 커널·Agent 지표, 버퍼 조정, 판단 기준을 대조했다. 기존 한도 설명에 수신 담당자가 파싱 전 확인할 앞 순번과 끝 표시를 넣었다. 소켓 대기열과 한 번에 읽는 크기를 양쪽에서 구분했다. 제목과 요점은 유지했다.
- 책임자가 세 건을 다 받았다고 해도 10,240바이트 한도에서 세 번째 끝은 END가 아닌 xEN이다. 실무자가 큐 확대를 제안해도 두 회차 모두 같은 소켓에서 읽기 한도만 1바이트 늘려 재송신하면 세 원문과 일치했다. 한도 이하에서도 잘리면 이 원인만으로 설명할 수 없다. Linux 루프백의 새 소켓으로 확인했다. 실제 패키지와 저장 결과는 미확인이다. [발췌 응답](section42-packet-reader.jsonl)은 한영 각 N·Y·U가 근거와 맞았다.

최종 한영 원고에서 320·1280px 일반 진입, 언어 전환, 요점 직접 진입과 표 7개, 도식 하나와 이미지 한 장을 확인했다. 문서 가로 넘침은 0px다. 390px에서 요점 두 언어가 잘리지 않았다. 본문에 별도 조작형 실습은 없다. 실제 독자 시험과 연결된 다른 글의 실습은 미확인이다. C06·21·42·43·44는 모든 기능 상태와 문장별 인용을 재심할 때까지 보류한다.

## 2026-12-24 입력 범위 재심

- V11 ingest/04-syslog-udp.md IPv4·IPv6 명령, 계측 불가 시의 보류와 누락 12,294건의 적용 범위를 대조했다. 표와 경로도, Discover 이미지, 양쪽 도입과 결과 링크, 요점 직행과 언어 전환을 확인했다. [PC·모바일 시험과 한계](batch69-review.md). 직접 조작할 내장 실습은 없다. 실제 독자 검증은 별도다.

## 2026-12-24 · 합성 입력과 관측 시각 재심

- V11 ingest/04-syslog-udp.md 수신 표본 3·5·9, 5분 경계와 두 매핑, 전용 전달 규칙, 송신 기록 부재 시 보류를 한영 대조했다. 320·1280px 일반 진입과 요점 직행, 표와 이미지, 언어 전환을 확인했다. 실제 독자는 미확인이다. [수정과 재시험, V09 보류 사유](batch85-review.md).

## 2026-12-25 · 점수와 순번의 범위 재심

- V11 ingest/04-syslog-udp.md · 10 KiB 초과 잘림과 OS 버퍼, 재시작 뒤 순번, 드롭 표본 0과 누락 12,294건을 양쪽에서 구분했다. 기존 추가 문항의 변경 조건 누락은 해소되지 않아 V09를 보류한다. 320·1280px 일반 진입·언어 전환·요점 링크와 직행·표를 확인했다. 별도 조작형 웹 실습은 없다. V04·05·07 및 실제 독자와 최종 승인은 미확인이다. [공식 근거·실험과 반론](batch102-review.md).

## 105회차 후속

- V04 ingest/04-syslog-udp.md 정의·구현 동작을 공식 문서 44개 URL과 대조하고 버퍼 효과 권고를 같은 부하 반복 비교의 재현 조건으로 줄였다. 2023~2026 연구에서 같은 조건의 동료 심사 결과는 찾지 못했고 프리프린트·과거 측정과 본문의 반대 결과를 함께 기록했다. [105회차 검토](batch105-review.md)

## 2026-12-26 · 요점 재심

- V09 ingest/04-syslog-udp.md · 한영 요점이 같다. 기대 N인 전이 질문(UDP 수신 수만으로 전체 유실률을 계산할 수 있나)에 31b 단답·설명형이 한영 N으로 두 회차 같았다. 320·1280px 한영 화면을 확인했다. 모델 대리 독해이며 실제 독자는 미확인이다. [126회차](batch126-review.md)
