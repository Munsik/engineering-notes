---
title: "UDP syslog 유실 지점 찾기와 수신 버퍼 조정"
description: "UDP에는 수신 확인이 없어 수신기만으로 무손실을 보장할 수 없습니다. 송신 건수, 커널 drop과 Elastic Agent 입력 지표를 같은 시간대로 대조합니다."
related:
  - ingest/05-count-reconciliation
  - ingest/03-no-gap-ingest
  - ingest/06-flow-dashboard
sidebar:
  label: 04. UDP syslog
  order: 4
tags: [ingest, performance]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

장비가 UDP 514로 보낸 로그가 피크 시간에만 줄어듭니다. 수신기의 드롭 지표는 0입니다. 수신 버퍼를 늘릴까요, 아니면 로그가 어느 구간에서 빠졌는지부터 확인할까요?

:::note[정정 · 2026년 12월 19일과 21일]
12월 19일에는 과거 UDP 시험의 송수신 원본을 확인할 수 없어 해당 손실률과 손실 지점에 대한 추정을 뺐습니다. 순번을 대조할 수 있는 실험으로 계산 근거를 바꿨습니다.

2026년 12월 21일에는 한 대를 중지한 두 회차의 누락률 차이를 18.03%p에서 18.04%p로 고쳤습니다. 표에 반올림해 표시한 비율 대신 원본의 누락 수로 계산했습니다. 유실 지점에 관한 판단은 그대로입니다.
:::

:::note[기준]
- Linux에서 UDP syslog를 받는 경우를 다룹니다. 2026년 12월 25일 확인한 [Custom UDP Logs 2.5.1](https://www.elastic.co/docs/reference/integrations/udp)은 Basic 구독에서 사용할 수 있고 Kibana 9.4.0 이상이 필요합니다. 아래 실험은 이 패키지의 성능을 측정하지 않았습니다.
- [수신 설정 예시](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/syslog-udp)와 아래 실측은 범위가 다릅니다. 로컬 소켓과 Filebeat 시험에서는 relay나 부하 분산기 설정을 검증하지 않았습니다.
- 로컬 Elasticsearch 9.6.0 + Filebeat / Logstash 9.5.5 환경에서 전송 경로와 부하에 따른 UDP 누락률도 두 차례 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## UDP 구간에서 남는 위험

[UDP 송신에 성공해도 수신 여부는 알 수 없습니다](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash). 장비 가까이에서 로그를 받아 다음 구간부터 TCP로 전달해도 첫 수신기가 멈추거나 버퍼가 차면 로그가 빠질 수 있습니다. 송신 장비와 첫 수신기 양쪽에 기록을 남기세요.

여기서는 전송과 파싱을 구분합니다. [Filebeat syslog 입력](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-syslog)은 8.14.0부터 사용 중단 예정입니다. UDP 입력에서 받은 메시지는 [syslog 프로세서](https://www.elastic.co/docs/reference/beats/filebeat/syslog)로 파싱할 수 있습니다.

<span id="udp-유실이-생기는-네-지점"></span>

## UDP 수신 경로에서 확인할 네 지점

```mermaid
flowchart LR
    D["송신 장비<br/>(송신 버퍼)"] -- "① 네트워크" --> K["수신 서버 커널<br/>② socket 수신 버퍼"]
    K --> A["Agent UDP input<br/>③ 읽기 속도"]
    A --> Q["Agent memory queue<br/>④ 출력 지연"]
    Q --> ES["Elasticsearch"]
```

| 지점 | 무엇이 넘치나 | 어떻게 보나 |
| --- | --- | --- |
| ① 네트워크 | 경로 위 장비의 버퍼, 링크 대역폭 | 네트워크 장비 통계. 수신 서버에서는 보이지 않음 |
| ② 커널 socket 수신 버퍼 | 애플리케이션이 읽기 전에 버퍼가 가득 참 | [`/proc/net/snmp`](https://codebrowser.dev/linux/linux/net/ipv4/proc.c.html#165) (IPv4), [`/proc/net/snmp6`](https://codebrowser.dev/linux/linux/net/ipv6/proc.c.html#106) (IPv6) |
| ③ UDP input 읽기 | 입력이 버퍼를 비우는 속도가 들어오는 속도보다 느림 | Agent UDP input 지표 `receive_queue_length`, `system_packet_drops` |
| ④ 출력 지연 | 출력이 늦어져 [메모리 큐](https://www.elastic.co/docs/reference/beats/filebeat/configuring-internal-queue)가 가득 차면 새 이벤트가 대기함. 소켓에서 읽는 속도까지 떨어지면 ②가 넘칠 수 있음 | Agent의 큐 사용률과 출력 오류 |

처리가 느려진 뒤 drop이 늘었다면 ④부터 확인하세요. [Filebeat 9.2.0부터는 UDP 읽기와 발행을 분리합니다](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp). 같은 송신 속도에서 출력 대기열이 먼저 차고 수신 소켓의 drop이 뒤따르는지 보세요. 두 현상이 겹쳐도 원인은 아직 모릅니다. 다른 조건을 고정하고 추가한 처리만 뺀 뒤 다시 비교하세요.

## 계측

### 커널 카운터

```bash
# 누적값. 몇 분 간격으로 두 번 보고 차이를 본다
grep '^Udp:' /proc/net/snmp
grep '^Udp6RcvbufErrors' /proc/net/snmp6
```

수신 프로세스와 같은 네트워크 네임스페이스에서 확인하세요. 첫 명령의 `RcvbufErrors`는 IPv4용입니다. 이 값이 그대로여도 IPv6 수신 버퍼에서 패킷이 빠질 수 있습니다. IPv6로 받는다면 같은 시간대의 `Udp6RcvbufErrors` 증가량을 확인하세요. 두 카운터 모두 해당 IP 버전의 UDP 소켓 전체를 집계합니다. [포트별 소켓 기록](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/controlled/kernel.py)과 대조하기 전까지는 어느 수신기에서 버렸는지 판단을 보류하세요.

### Agent UDP input 지표

독립형 Filebeat의 [HTTP 모니터링 엔드포인트](https://www.elastic.co/docs/reference/beats/filebeat/http-endpoint)는 기술 미리보기 기능으로, 기본적으로 꺼져 있습니다. 이미 사용 중이라면 수신 서버에서 `/inputs`의 `device`로 [UDP 입력](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)의 주소와 포트를 확인하세요.

| 지표 | 의미 |
| --- | --- |
| `udp_read_buffer_length_gauge` | UDP 소켓의 수신 버퍼 크기(바이트) |
| `receive_queue_length` | IPv4와 IPv6 수신 대기열 크기의 합계(Linux 전용) |
| `system_packet_drops` | 시스템의 IPv4와 IPv6 패킷 드롭 수 합계(Linux 전용) |

`system_packet_drops`는 조회 시점의 집계값(gauge)입니다. 값이 0이어도 해당 소켓의 드롭이 0이라고 단정할 수 없습니다. 같은 구간의 [수신 소켓별 드롭 증가량](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/controlled/kernel.py)과 대조하세요.

Fleet에서 [Agent 모니터링](https://www.elastic.co/docs/reference/integrations/elastic_agent)을 켰다면 먼저 입력 지표가 어느 data stream에 저장되는지 확인하세요. 아래 예시와 같은 이름을 쓴다면 `GET metrics-elastic_agent.filebeat_input-*/_mapping`으로 [필드 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping)을 확인하세요.

아래 예시는 `TS`와 `INCREASE`가 정식 지원되는 Elastic Stack 9.4 이상을 기준으로 합니다. [시계열 data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)에서 `filebeat_input.system_packet_drops`의 `time_series_metric`이 `counter`일 때만 사용하세요. [TS](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts)는 와일드카드에 일치해도 시계열이 아닌 index를 건너뜁니다. [INCREASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase)는 시계열별 증가량을 계산합니다. 필드가 없거나 `gauge`로 저장됐다면 이 query를 건너뛰세요. mapping이 `counter`여도 수집한 표본이 실제 누적값인지는 별도로 확인하세요. 결과가 비어 있어도 드롭 0건으로 집계하지 마세요.

```sql
TS metrics-elastic_agent.filebeat_input-*
| WHERE @timestamp >= NOW() - 6 hours AND filebeat_input.input == "udp"
| STATS drops = SUM(INCREASE(filebeat_input.system_packet_drops)) BY t = TBUCKET(5 minutes), agent.name
| SORT t
```

이 query의 증가량을 유실 건수로 보고해도 될까요? [자체 관리형 Elasticsearch 9.6.0 Trial에서](https://github.com/Munsik/engineering-notes/tree/ec7ed0cbb70c20b4269c04e19328614ac64eb23f/labs/editorial-103/counters-and-partitions) 수신기 한 대의 누적값을 3, 5, 9로 고정하고 00:00부터 00:05 직전까지 조회했습니다. 1분, 2분, 3분에 기록하면 첫값과 끝값의 차이는 6인데 query 결과는 8이었습니다. 같은 값을 00:00:00, 00:02:00, 00:04:59.999에 기록하면 약 6.00002가 나왔습니다. 두 조건을 각각 두 번 실행해 같은 결과를 얻었습니다.

같은 필드를 `counter` 대신 `gauge`로 매핑하면 네 번 모두 HTTP 400으로 query가 거부됐습니다. 이 비교에는 직접 만든 시계열 index를 썼습니다. 실제 수신기의 드롭 건수를 확인하려면 조회 경계와 원본 표본 시각을 함께 남기고 소켓 카운터와 대조하세요.

[수집 흐름 dashboard](../06-flow-dashboard/)에 패널을 추가한다면 수신기와 조회 구간을 송신 기록에 맞추세요.

![Discover에서 분 단위로 집계한 UDP 수신량과 drop 증가량. 11월 26일 23시 26분 무렵 수신량이 급증합니다.](../../../assets/ingest/ingest-udp-input-metrics.jpg)

이 화면은 2026년 11월 26일의 별도 관측입니다. 당시 송신 순번 원본이 없어 화면만으로 누락률을 계산할 수 없습니다.

<span id="같은-component를-쓰는-입력은-서로-영향을-준다"></span>

### 입력 간 영향 확인

여러 입력이 같은 `component.id`로 집계되면 장비별 지연이 가려질 수 있습니다. [수집 흐름 지표](../06-flow-dashboard/)에서 같은 이름으로 보인다는 사실만으로 입력이 같은 대기열을 쓴다고 단정할 수 없습니다.

한 장비의 파싱 비용이 다른 장비의 수집 지연에 영향을 주는지 보려면 같은 입력을 공유 구성과 분리 구성에 재생하세요. 장비별 송신량을 고정하고 수신 지연과 누락 순번을 비교합니다. 장비를 분리해도 차이가 없다면 공통 출력 경로를 확인하세요.

분리한 구성에서만 지연과 누락이 줄었다면 별도 정책의 Agent로 분리하는 방안을 검토하세요. [한 Agent에는 정책 하나만 적용됩니다](https://www.elastic.co/docs/reference/fleet/agent-policy). [정책 설계](../08-fleet-at-scale/#정책-설계)도 확인하세요.

## 수신 버퍼 조정

[Custom UDP Logs](https://www.elastic.co/docs/reference/integrations/udp)의 `read_buffer_size`와 [독립형 Filebeat](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)의 `read_buffer`는 수신 버퍼 요청값입니다.

순번은 모두 있는데 로그 끝이 잘렸다면 메시지 한 건의 크기부터 확인하세요. [Filebeat UDP 입력](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)의 `max_message_size` 기본값은 10 KiB입니다. [Custom UDP Logs 2.5.1](https://www.elastic.co/docs/reference/integrations/udp)의 **Max Message Size**도 기본 10 KiB이며, 이 한도를 넘으면 메시지 끝이 잘립니다. 정책에 적용된 값을 확인하세요. 수신 버퍼는 그대로 두고 한도 바로 아래와 위의 시험 메시지를 한 건씩 보내세요. 순번은 앞에, 확인용 표시는 끝에 넣고 파싱 전 원문을 대조하세요. 짧은 메시지에서도 끝 표시가 빠졌다면 이 한도만으로는 설명할 수 없습니다.

[Linux 루프백에서 두 번 확인했습니다](https://github.com/Munsik/engineering-notes/tree/c230d7dda3e3ad494ca220bfab5011669dbc700b/labs/editorial-103/payload-and-expiry). 10,239·10,240·10,241바이트를 한 건씩 보냈습니다. `recvmsg`로 한 번에 10,240바이트까지 읽으면 순번 세 개는 모두 남았지만 마지막 메시지의 끝 한 바이트가 빠졌습니다. 읽기 한도를 10,241바이트로 늘려 다시 보내자 세 건 모두 원문과 일치했습니다. 이 시험은 소켓을 직접 사용했습니다. Agent나 Filebeat가 저장한 결과는 아닙니다.

[Linux 설정](https://docs.kernel.org/admin-guide/sysctl/net.html)에서 `rmem_max`는 일반 소켓의 수신 버퍼 요청 상한이고 `rmem_default`는 기본값입니다. `netdev_max_backlog`는 패킷 처리 대기열의 한도입니다. 아래 값은 예시입니다. 세 값을 한꺼번에 바꾸면 어떤 변경이 영향을 줬는지 알기 어렵습니다.

```bash
# /etc/sysctl.d/90-udp-syslog.conf
net.core.rmem_max = 33554432
net.core.rmem_default = 33554432
net.core.netdev_max_backlog = 50000
```

```yaml
# Custom UDP Logs 2.5.1 패키지 변수 예시
read_buffer_size: 32MiB
max_message_size: 64KiB
```

위 예시는 수신 버퍼로 32 MiB를 요청하고 메시지 한 건의 읽기 한도를 64 KiB로 지정합니다. System 통합의 syslog 입력에서도 같은 변수를 쓸 수 있는지는 확인이 필요합니다. 정책에서 생성한 입력 설정과 소켓에서 읽은 값을 따로 기록하세요.

[Linux의 SO_RCVBUF](https://man7.org/linux/man-pages/man7/socket.7.html)는 관리에 필요한 공간까지 포함해 설정값을 두 배로 돌려줍니다. 그 값 전체를 메시지에 쓸 수는 없습니다. 버퍼를 늘려도 계속 쌓인다면 송신량을 처리 속도와 비교하세요.

## 구성 패턴

| 패턴 | 하는 일 | 남는 위험 |
| --- | --- | --- |
| A. syslog relay에서 TCP로 바꾸기 | 장비 가까이의 rsyslog가 UDP를 받아 disk-assisted queue에 두고 TCP로 Agent나 Logstash에 넘김 | relay 자체의 재시작, 장애 구간 |
| B. UDP 부하 분산 | VIP 뒤에 수신기 여러 대. 중단된 대상을 제외하고 나머지로 전달하도록 구성 | VIP 전환 순간의 유실, 부하 분산기 성능 |
| C. 이중 송신 | 장비가 수신기 두 곳으로 같은 로그를 보냄 | 저장 단계 중복 제거 필요, 장비 부하 |

### A. rsyslog relay

전달 규칙을 [기본 규칙 집합](https://docs.rsyslog.com/doc/concepts/multi_ruleset.html)에 두면 같은 규칙을 쓰는 로컬 로그도 전달될 수 있습니다. 아래 예시는 [`imudp`의 `ruleset`](https://docs.rsyslog.com/doc/reference/parameters/imudp-ruleset.html)으로 UDP 514 입력만 `forward_udp514`에 연결합니다. 이 입력에는 기존 기본 규칙이 적용되지 않습니다.

[대기열 파일을 저장할 디렉터리](https://docs.rsyslog.com/doc/tutorials/reliable_forwarding.html)를 미리 만들고 rsyslog가 쓸 수 있는지 확인하세요. `queue.filename`은 전달 작업마다 다르게 지정합니다.

```text
# /etc/rsyslog.d/10-relay.conf
global(workDirectory="/var/spool/rsyslog")
module(load="imudp")

ruleset(name="forward_udp514") {
    action(type="omfwd" target="10.0.0.100" port="6514" protocol="tcp"
           action.resumeRetryCount="-1"
           queue.type="LinkedList"
           queue.filename="fwd_elastic"
           queue.maxDiskSpace="20g"
           queue.saveOnShutdown="on")
}

input(type="imudp" port="514" ruleset="forward_udp514")
```

이 예시는 [`rcvbufSize`](https://docs.rsyslog.com/doc/reference/parameters/imudp-rcvbufsize.html)를 생략해 운영체제의 수신 버퍼 설정을 유지합니다. 크기를 직접 지정한다면 변경 전후에 실제 소켓 버퍼 크기와 드롭 수를 비교하세요.

- 위 예는 평문 TCP입니다. 6514번 포트를 지정해도 암호화되지 않습니다. TLS를 요구하는 수신기에는 [omfwd의 TLS 설정](https://docs.rsyslog.com/doc/configuration/modules/omfwd.html)을 적용하고 인증서 검증과 연결을 확인하세요. 출력이 끊기면 relay가 대기열 용량 안에서 재전송을 시도합니다.
- [디스크 보조 대기열](https://docs.rsyslog.com/doc/concepts/queues.html)은 대기 건수가 `queue.highWatermark`에 이르면 디스크에 쓰기 시작합니다. `queue.saveOnShutdown`은 정상 종료 때 메모리에 남은 메시지를 저장합니다. 강제 종료나 정전 때 메모리에 남은 메시지까지 보존하지는 못합니다.
- TCP 연결 상태만으로는 상대가 메시지를 처리했는지 알 수 없습니다. [omfwd 문서](https://docs.rsyslog.com/doc/configuration/modules/omfwd.html)는 확인 응답이 필요하면 [RELP](https://docs.rsyslog.com/doc/configuration/modules/omrelp.html)를 쓰라고 안내합니다. 양쪽이 RELP를 지원하는지 확인하세요. 그 응답도 최종 저장 여부와는 별개입니다.
- 파싱과 변환은 다음 계층에 두면 규칙을 바꿀 때마다 relay를 재시작할 필요가 줄어듭니다.

### B. UDP 부하 분산

수신 Agent 여러 대를 VIP 뒤에 둡니다. nginx stream 모듈은 UDP 부하 분산을 지원합니다([nginx: TCP and UDP load balancing](https://docs.nginx.com/nginx/admin-guide/load-balancer/tcp-udp-load-balancer/)).

```text
stream {
    upstream syslog_udp {
        server 10.0.0.21:514;
        server 10.0.0.22:514;
    }
    server {
        listen 514 udp;
        proxy_pass syslog_udp;
        proxy_responses 0;
    }
}
```

- [수동 상태 점검](https://docs.nginx.com/nginx/admin-guide/load-balancer/udp-health-check/)은 실제 전달 과정에서 관측한 오류에 의존합니다. 능동 점검은 NGINX Plus 기능입니다.
- 이 예에서 [`proxy_responses 0`](https://nginx.org/en/docs/stream/ngx_stream_proxy_module.html)은 응답을 기대하지 않는다는 뜻입니다. UDP syslog 수신기가 조용하다는 이유만으로 정상과 중단을 가려낼 수 없습니다. 수신기 중지 시험에서 새 순번이 다른 수신기에 도착하는지, 중단된 대상이 분산 목록에서 빠지는지 따로 확인하세요.

- HAProxy는 [2.3부터 UDP syslog를 받아 전달](https://www.haproxy.com/documentation/haproxy-configuration-tutorials/protocol-support/syslog-forwarding/)하고 [2.9부터 여러 수신기로 분산](https://www.haproxy.com/documentation/haproxy-configuration-tutorials/protocol-support/syslog/)할 수 있습니다. UDP syslog 서비스 자체를 검사할 수 없어 별도 TCP 점검이나 agent 점검이 필요합니다. [범용 UDP 모듈](https://www.haproxy.com/documentation/haproxy-enterprise/enterprise-modules/udp-load-balancing/installation/)은 HAProxy Enterprise 2.8r1 이상에서 제공합니다.
- 수신 기록으로 장비를 구분한다면 같은 순번을 보낸 장비의 IP와 수신기에서 본 송신 IP를 대조하세요. 서로 다르면 nginx의 [`proxy_bind`와 `transparent`](https://nginx.org/en/docs/stream/ngx_stream_proxy_module.html)에서 요구하는 권한과 라우팅 조건부터 확인하세요.

### C. 이중 송신

장비가 syslog 대상을 두 개 지원하면 두 수신기로 같은 로그를 보냅니다. 한쪽이 멈춰도 다른 쪽으로 보낼 수 있지만, 양쪽에 도착한 로그는 두 번 집계될 수 있습니다. 메시지 내용과 장비, 시각으로 fingerprint를 만들어 `_id`로 쓰는 방법은 [05](../05-count-reconciliation/#중복-찾기와-막기)에서 다룹니다. 같은 내용의 로그가 같은 초에 정당하게 여러 번 찍히는 장비라면 이 방법은 쓸 수 없습니다.

## 직접 측정하는 절차

1. 송신기에서 순번을 붙인 syslog를 정해진 속도로 보냅니다. [`labs/ingest/_sender/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/_sender)의 스크립트를 쓸 수 있습니다.
2. 보내기 전후에 수신 경로에 맞는 `RcvbufErrors`(IPv4) 또는 `Udp6RcvbufErrors`(IPv6)와 Agent의 `system_packet_drops`를 기록합니다. 카운터를 읽을 수 없으면 미확인으로 남깁니다.
3. Elasticsearch에서 순번을 집계해 빠진 구간을 찾습니다([05](../05-count-reconciliation/#순번으로-유실-구간-찾기)).
4. 속도를 단계적으로 올리며 drop이 시작되는 지점을 찾고, 버퍼와 수신기 수를 한 번에 하나씩 바꿔 같은 입력을 각각 두 번 이상 측정합니다.
5. 같은 속도에서 수신 Agent를 재시작해 직접 수신과 relay 경유의 차이를 봅니다.

[Linux 루프백 실험](https://github.com/Munsik/engineering-notes/tree/444a7dc04a41dfe78dd3145d1c6007d0b15bfefa/labs/editorial-103/udp)에서는 같은 컴퓨터 안에서 4바이트 순번 64개를 보낸 뒤에야 수신기가 읽기 시작했습니다. 매번 새 소켓을 열고 요청한 수신 버퍼 크기만 바꿨습니다. 두 회차 결과는 같았습니다.

| 요청한 버퍼 | 소켓에서 읽은 설정값 | 송신 성공 | 수신한 순번 | 누락 | RcvbufErrors 증가 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 KiB | 8 KiB | 64 | 9 | 55 | 55 |
| 128 KiB | 256 KiB | 64 | 64 | 0 | 0 |

## lab에서 본 것

작은 버퍼에서는 송신이 전부 성공해도 순번 55개가 빠졌습니다. 같은 시점에 커널 수신 버퍼 오류도 55건 늘었습니다. 이 카운터는 같은 네트워크 네임스페이스 안의 다른 UDP 통신에도 영향을 받습니다. 여러 입력이 함께 동작하면 대상 소켓의 누락 수도 대조하세요.

이 실험은 짧은 시간에 한꺼번에 보냈을 때의 결과입니다. 운영 버퍼 크기를 정하려면 수신기가 계속 읽고 있는 상태에서 출력 경로까지 포함해 비교해야 합니다. 아래 실험에서는 같은 버퍼로도 두 회차의 손실률이 달랐습니다.

<span id="같은-송신량에서-경로별로-얼마나-빠졌나"></span>

## 네 건을 보냈는데 네 건이 저장됐다면

같은 장비의 한 전송 구간에서 저장된 순번이 1, 2, 2, 3입니다. 송신에 성공한 순번이 1부터 4까지라면 4번이 빠져 누락률은 25%입니다. 2번의 중복 한 건이 차이를 가렸습니다. 송신에 성공한 순번이 1부터 3까지라면 같은 저장 기록에서 누락률은 0%입니다.

첫 경우에 4번이 늦게 도착하자 누락률은 0%로 바뀌었고 중복은 그대로 남았습니다. 두 번 모두 같은 결과였습니다. 수집 담당자는 대사를 마친 시각도 함께 기록하세요. 여기서는 합성 문서를 Elasticsearch 9.6.0에서 순번별로 집계하고 Python에서 송신 원장과 대조했습니다. 실제 UDP 전송은 아래에서 따로 다룹니다.

[두 회차의 입력과 응답](https://github.com/Munsik/engineering-notes/tree/c35de1f71f6539e941513ad238ddea80c027bb9e/labs/editorial-103/receipt-and-silence)

장비가 재시작할 때 순번을 1부터 다시 쓴다면 송신 기록에 실행 ID도 남기세요. [Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/e0fa29f9a35e1881437fb5ded15e7da89109c349/labs/editorial-103/window-and-restart) 한 장비가 재시작 전후에 각각 1번과 2번을 보냈다고 가정하고 합성 문서를 조회했습니다. 순번만 세면 1번과 2번이 두 건씩입니다. 실행 ID까지 나누자 재시작 전 2번은 두 건이고 재시작 후 2번은 없었습니다. 뒤늦게 후자의 문서를 추가하니 네 건이 모두 확인됐고 중복 한 건은 남았습니다. 이 비교에서는 UDP로 전송하지 않았습니다.

## 같은 송신량에서 경로별로 빠진 순번

로컬 브리지에서 256바이트 UDP 데이터그램을 10건씩 묶어 8초간 보냈습니다. 수신기는 독립형 Filebeat 9.5.5, 버퍼 256 KiB, 메모리 큐 3,200건입니다. Logstash 9.5.5와 Elasticsearch 9.6.0을 사용했습니다. 이 시험은 순번마다 한 번씩 보냈고 송신 오류도 없었습니다. 저장된 순번은 모두 송신 목록에 있어 누락률을 (송신 수 − 저장된 고유 ID 수) ÷ 송신 수로 계산했습니다. 목표 500 EPS에서는 여섯 번 모두 4,000개 순번이 도착했습니다. 한 대 중지 2회차에는 [4,130건](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/replay/results/udp-2-stop-500.json)이 저장돼 130건이 중복됐습니다. 송신 수를 실제 전송 시간으로 나누고 반올림한 속도는 두 부하에서 각각 501 EPS와 8,001 EPS였습니다.

| 8,000 EPS × 8 s | 1 | 2 |
| --- | ---: | ---: |
| Filebeat → ES | 0% | 0% |
| Filebeat → LS × 2 → ES | 24.53% | 16.45% |
| LS × 2 → 1 | 39.81% | 21.78% |

목표 8,000 EPS에서 Logstash 한 대를 중지했을 때 64,000개 중 1회차에 25,480개, 2회차에 13,937개가 빠졌습니다. 누락률 차이는 (25,480 − 13,937) ÷ 64,000 × 100 = 18.0359375%p입니다. 소수 둘째 자리까지 반올림하면 18.04%p입니다. 송신 오류와 관측한 `system_packet_drops`는 모두 0이었습니다. 이 시험에서는 수신 소켓별 드롭 수를 기록하지 않았습니다. 첫 회차의 누락이 전부 수신 소켓에서 발생했을 가능성도, 다른 구간에서 발생했을 가능성도 남아 있습니다. 공유 VM에서 짧게 측정한 결과라 제품의 처리 한계도 알 수 없습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [UDP × 12](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)

## 버퍼를 늘렸는데 두 번째는 더 많이 잃었습니다

같은 브리지에서 8,000 EPS로 8초간 64,000건씩 다시 보내면서 Filebeat 컨테이너의 Linux UDP 통계와 5514번 소켓의 드롭 수를 전후로 읽었습니다. 숫자는 요청한 수신 버퍼 크기(KiB)입니다. Elasticsearch 직결, Logstash 두 대 분산, 송신 시작 약 2초 뒤 한 대 중지를 비교했습니다. 2회차는 순서를 뒤집었습니다.

표의 값은 **누락 / RcvbufErrors 증가 / 중복**입니다. 누락은 64,000에서 저장된 고유 순번 수를 뺀 값이고 중복은 저장 건수에서 고유 순번 수를 뺀 값입니다.

| 경로와 버퍼 | 1회 | 2회 |
| --- | --- | --- |
| 직결 256 | 0 / 0 / 0 | 0 / 0 / 0 |
| 두 대 64 | 30,483 / 30,483 / 0 | 3,355 / 3,355 / 0 |
| 두 대 256 | 1,144 / 1,144 / 0 | 8,734 / 8,734 / 0 |
| 한 대 중지 256 | 294 / 294 / 0 | 12,294 / 12,294 / 1,600 |

여덟 조건 모두에서 소켓 drop과 커널 수신 버퍼 오류가 각각 누락 수와 일치했습니다. [Filebeat 입력 지표](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)의 `system_packet_drops` 표본은 모두 0이었습니다. Filebeat가 읽은 건수와 출력에서 확인 응답을 받은 건수도 같았습니다. 한 대 중지 2회차에서는 51,706개 순번이 저장됐지만 중복 1,600건 때문에 문서 수는 53,306건이었습니다.

64 KiB에서 회차 간 누락 수 차이가 27,128건이었습니다. 256 KiB로 늘리면 1회차에는 누락이 줄고 2회차에는 늘었습니다. 수신 소켓에서 버려진 사실은 확인했지만 하류 처리 지연과 공유 VM의 영향을 분리하지 못했습니다. 버퍼를 결정하기 전에 처리 대기열과 소켓을 함께 관찰하고 부하를 길게 유지해 보세요.

[별도 소켓 시험](https://github.com/Munsik/engineering-notes/tree/7718abae8c1f2081a7f6dd7d3ae8150034641787/labs/editorial-103/udp-and-cutover)에서 수신 프로그램이 읽기 전에 512바이트짜리 UDP 데이터그램 64개를 연달아 보냈습니다. 두 번 모두 운영체제가 보고한 수신 버퍼가 8,192바이트일 때는 7개, 425,984바이트일 때는 64개를 읽었습니다. 앞의 4바이트 순번 시험과 메시지 크기가 다릅니다. 두 시험의 결과를 합쳐 운영 버퍼를 정하지 마세요.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [UDP × 8](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled/results) · [핵심 판단](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**UDP 수신 건수만으로는 전체 유실률을 계산할 수 없습니다. 송신 기록이 없으면 유실률 보고와 버퍼 변경을 모두 보류하세요. 송신 기록을 확보한 뒤 같은 부하에서 버퍼만 바꿔 누락이 반복해서 줄어들 때 적용하세요.**

수집 담당자는 같은 시간대의 송신 성공 순번과 저장된 고유 순번을 대조하세요. 송신한 순번 중 저장되지 않은 비율이 전체 유실률입니다. 중복은 따로 세세요.

소켓을 계측한 두 번째 중지 시험에서 송신한 64,000개 중 12,294개가 저장되지 않았습니다. 입력 드롭 지표의 표본은 모두 0이었지만 소켓 드롭은 12,294건 늘었습니다. 누락 수와 소켓 드롭 증가량이 다르면 구간별 기록부터 확인하세요. 두 수가 같아도 버퍼를 늘리면 해결된다는 보장은 없습니다.

</aside>

| 상황 | 권장 |
| --- | --- |
| 장비가 TCP를 지원 | TCP로 바꾸고 03의 L4 부하 분산 |
| UDP만 되고 수집 계층을 자주 바꿈 | 장비 가까이 rsyslog relay(disk-assisted queue) → TCP → 수집 계층 |
| UDP만 되고 relay를 둘 수 없음 | UDP 부하 분산 + 수신 Agent 2대 이상. 버퍼는 같은 부하에서 변경 전후 드롭을 반복 비교해 개선이 재현될 때만 바꿈 |
| 감사 요구가 강함 | 송신 원장과 최종 저장 ID 대사, 미확인 구간 기록, 중복 제거로 서로 다른 이벤트가 합쳐지지 않는지 점검 |
| 피크 때만 건수가 줄어듦 | 같은 구간의 송신 순번과 소켓 drop, 입력·출력 대기열을 대조한 뒤 한 조건씩 바꿔 다시 측정 |
| 한 장비 때문에 다른 장비 수집까지 늦어짐 | 별도 Agent를 썼을 때 지연이 줄어드는지 확인한 뒤 분리 결정 |

## 참고 문서

- [Filebeat UDP input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)
- [Filebeat syslog processor](https://www.elastic.co/docs/reference/beats/filebeat/syslog)
- [Deploying and scaling Logstash: TCP, UDP, and HTTP protocols, Centralized syslog servers](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [rsyslog: Reliable forwarding of syslog messages](https://docs.rsyslog.com/doc/tutorials/reliable_forwarding.html)
- [nginx: TCP and UDP load balancing](https://docs.nginx.com/nginx/admin-guide/load-balancer/tcp-udp-load-balancer/)
