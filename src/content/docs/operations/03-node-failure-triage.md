---
title: "Elasticsearch 노드 종료 원인 진단과 JVM·OS OOM 구분"
description: "종료 시각을 기준으로 Elasticsearch 로그와 JVM, 운영체제 기록을 대조합니다. 프로세스 종료와 circuit breaker가 요청을 거부한 429를 구분합니다."
related:
  - operations/07-unstable-cluster
  - operations/06-expensive-queries
  - operations/09-offline-diagnostics
sidebar:
  label: 03. 노드 장애
  order: 3
---

노드가 다시 올라왔지만 Elasticsearch 로그에는 종료 직전의 오류가 없습니다. JVM이 스스로 종료했는지 운영체제가 프로세스를 중단했는지 가리려면 어느 시각의 기록을 맞춰야 할까요?

:::note[정정 · 2026년 12월 19일]
모든 배포판에서 같은 파일이 우선한다고 설명한 부분을 바로잡았습니다. 직접 재현한 범위는 Ubuntu 24.04입니다. 다른 환경에서는 링크와 TuneD 설정을 확인하고 재부팅 뒤 실제 값을 읽으세요.
:::

:::note[기준]
- Elasticsearch 9.x, Linux 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 명령 모음은 [`labs/operations/node-triage.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/node-triage.console)에 있습니다.
- 명령 모음은 2026년 11월 30일 Elastic Cloud Hosted 9.5.5 lab에서 모두 실행해 200을 확인했습니다. OS 명령은 lab에서 실행할 수 없어 확인하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

## 메모리 구조

| 영역 | 크기 | 넘치면 |
| --- | --- | --- |
| JVM heap | 기본은 노드 역할과 메모리로 자동 설정. 직접 정하면 물리 메모리의 50% 이하, compressed oops 경계 이하(대부분 26GB는 안전, 일부 시스템은 30GB) | circuit breaker 429, GC 증가, JVM OOM |
| off-heap(네트워크 버퍼, direct memory) | heap 밖 | 프로세스 메모리 증가, OS OOM killer |
| OS page cache | 남은 메모리 전부 | 줄면 검색, 적재 성능 저하(죽지는 않음) |

근거: [JVM settings](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings). 같은 문서는 자동 heap 설정을 권하고, 같은 호스트에 노드가 여럿이면 heap 합이 메모리의 50%를 넘지 않게 하라고 설명합니다.

## 종료 원인부터 구분한다

| 흔적 | 의미 | 확인 |
| --- | --- | --- |
| 종료 코드 143과 Elasticsearch 종료 메시지 | SIGTERM을 받았을 가능성. 종료 요청자와 정상 종료 여부는 따로 확인 | 서비스와 컨테이너의 종료 사유, 종료 완료 로그, 배포 이력 |
| 로그에 `OutOfMemoryError`, `.hprof` 파일 생성 | JVM heap OOM | heap dump 위치(9.1부터 기본 logs 디렉터리, 9.0은 data 디렉터리) |
| 로그가 갑자기 끊김, 커널 로그에 `Out of memory: Killed process` | OS OOM killer | `dmesg -T`, `journalctl -k` |
| 로그 끝부분에 긴 GC, 응답 없음 뒤 재시작 | GC가 heap을 회수하지 못해 멈춤 | GC 로그, 모니터링의 heap 그래프 |

Linux Bash 5.2.37에서 [별도의 셸 두 개](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/operations/exit-status.sh)를 띄워 하나는 직접 `exit 143`으로 종료하고 다른 하나는 자신에게 SIGTERM을 보냈습니다. 두 번 반복해도 부모 셸에서 읽은 값은 모두 143이었습니다. 코드만 보고 Elasticsearch가 어떤 신호를 받았다고 단정할 수 없습니다. heap dump 기본 위치는 [JVM settings](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)에 있습니다.

커널이 프로세스를 종료했다면 종료 시점의 호스트 여유 메모리와 컨테이너 한도를 확인합니다. heap 이외에 쓰인 메모리와 같은 한도를 공유한 다른 프로세스도 함께 보세요. 종료된 프로세스가 메모리 압박을 일으켰다고 단정할 수 없습니다.

## circuit breaker 429

circuit breaker는 요청이 heap 한도를 넘을 것으로 예상되면 요청을 거부해 노드를 지킵니다. 거부된 요청은 HTTP 429와 `circuit_breaking_exception`을 받습니다([Circuit breaker errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors)).

| breaker | 기본 한도 |
| --- | --- |
| parent | `indices.breaker.total.use_real_memory: true`(기본)면 heap의 95%, 아니면 70% |
| request(aggregation 등 요청 단위 구조) | heap의 60% |
| fielddata | heap의 40% |
| inflight_requests(전송 중 요청 크기) | heap의 100%(parent에 묶임) |

근거: [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings).

```console
GET _cat/circuit_breaker?v
GET _nodes/stats?filter_path=nodes.*.name,nodes.*.breakers.*.tripped,nodes.*.breakers.*.estimated_size,nodes.*.breakers.*.limit_size
```

9.5.5의 노드 통계에는 이 밖에 `model_inference`, `eql_sequence` breaker도 보입니다(로컬 확인). 오류 메시지의 `[parent]`, `[request]`, `[fielddata]`가 어떤 breaker인지 알려 줍니다. `[parent]`는 heap 전체가 높다는 뜻이라 특정 요청보다 heap 압박 자체를 봐야 하고, `[request]`는 대개 큰 aggregation입니다.
429는 circuit breaker만 내는 것이 아닙니다. thread pool queue가 차거나 indexing pressure 한도(기본 heap의 10%)를 넘어도 `es_rejected_execution_exception`과 함께 429가 납니다. 오류 이름으로 둘을 구분합니다([Rejected requests](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)).

breaker 한도를 올리는 것은 해결이 아닙니다. 노드를 지키는 장치를 끄는 것이라 OOM으로 이어질 수 있습니다.

## heap 압박의 원인 좁히기

공식 문서는 heap 사용률이 계속 85%를 넘으면 압박을 줄이라고 권합니다([High JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)).

| 순서 | 볼 것 | 명령 |
| --- | --- | --- |
| 1 | 어느 노드가, 언제부터 | `GET _cat/nodes?v&h=name,node.role,heap.percent,ram.percent,cpu&s=heap.percent:desc` |
| 2 | GC가 기준을 벗어나는지(Young 50ms 미만, Old 1초 미만, 10분에 한 번 이하) | GC 로그, `GET _nodes/stats/jvm` |
| 3 | 지금 무엇이 돌고 있나 | `GET _tasks?detailed=true&actions=*search*`, `GET _nodes/hot_threads` |
| 4 | 구조적 부담 | shard 수, 필드 수, segment 수(`GET _cluster/stats`) |
| 5 | 정확한 원인 | heap 사용률이 높을 때 heap dump |

자주 보는 원인입니다.

| 원인 | 신호 | 조치 |
| --- | --- | --- |
| 큰 aggregation(고 cardinality terms, 큰 `size`) | request breaker, 특정 시간대 dashboard | [06](../06-expensive-queries/)의 보호 설정, composite aggregation |
| 큰 bulk, 동시 bulk 과다 | indexing pressure 거부, coordinating 노드 heap | bulk 크기 줄이기([데이터 설계 04](../../data/04-shards-and-bulk/)) |
| shard, index, 필드가 너무 많음 | 평소에도 heap이 높고 내려가지 않음 | shard 정리, rollover 크기 기준, mapping explosion 방지 |
| fielddata(text 필드 집계) | fielddata breaker | text 필드 집계를 keyword로 |

GC가 계속 돌아도 heap이 줄지 않는 상태는 저절로 회복되지 않는 경우가 많습니다. 원인 요청을 취소할 수 없으면 해당 노드를 재시작하는 편이 장애 시간을 줄입니다. 재시작 전에 hot threads와 tasks를 저장해 둡니다.

## OS 설정 점검

공식 문서의 important system configuration 항목입니다([Important system configuration](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-system-configuration)).

| 항목 | 공식 권장 | 확인 |
| --- | --- | --- |
| swap | 완전히 끄는 것이 우선. 안 되면 swappiness를 낮추거나 `bootstrap.memory_lock` | `GET _nodes?filter_path=**.mlockall`, `free -m` |
| `vm.max_map_count` | 1048576보다 낮으면 1048576으로 | `sysctl vm.max_map_count` |
| file descriptor | 최소 65,535. RPM, Debian 패키지는 기본 적용 | `GET _nodes/stats/process?filter_path=**.max_file_descriptors` |
| thread 수 | 최소 4,096 | `ulimit -u` |
| TCP retransmission | `net.ipv4.tcp_retries2`를 낮춰(예: 5) 장애를 빨리 감지 | `sysctl net.ipv4.tcp_retries2` |
| 백신 | data 디렉터리를 검사 대상에서 제외 | [Important settings configuration](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-settings-configuration) |

`vm.max_map_count`는 패키지 업그레이드 뒤에 바뀌어 있을 수 있습니다.

- 9.5.5 RPM, Debian 패키지는 `/usr/lib/sysctl.d/elasticsearch.conf`에 `vm.max_map_count=262144`를 넣고, 설치와 업그레이드 때 `systemd-sysctl`을 다시 시작합니다(Elasticsearch 9.5.5 소스 `distribution/packages`). 9.0부터 9.5까지는 262144이고, 9.6부터는 1048576입니다([vm.max_map_count](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count)).
- systemd의 sysctl.d는 디렉터리와 상관없이 파일 이름의 사전 순서로 적용하고, 같은 설정이 여러 파일에 있으면 이름이 가장 뒤인 파일의 설정이 적용됩니다. `/etc/sysctl.d/99-custom.conf`의 값은 이름 순서상 뒤인 `elasticsearch.conf`(`9`보다 `e`가 뒤)에 덮입니다. `/etc/sysctl.d/elasticsearch.conf`처럼 같은 이름으로 두면 `/usr/lib/sysctl.d`의 패키지 파일을 대체합니다([systemd sysctl.d(5)](https://www.freedesktop.org/software/systemd/man/latest/sysctl.d.html)).
- 공식 문서도 패키지로 설치했다면 같은 이름의 `/etc/sysctl.d/elasticsearch.conf`에 값을 두고, 예전에 `/etc/sysctl.conf`나 다른 sysctl.d 파일에 넣은 값은 지우라고 안내합니다([vm.max_map_count](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count)). Debian 13처럼 부팅 때 `/etc/sysctl.conf`를 읽지 않는 배포판도 있습니다. `systemd-sysctl`은 `/etc/sysctl.conf`를 직접 읽지 않습니다. 배포판이 `99-sysctl.conf`라는 이름의 링크로 연결해 둔 경우에만 읽고, 이 이름은 `elasticsearch.conf`보다 앞이라 패키지 값에 덮입니다.
- Ubuntu 24.04(systemd 255, procps-ng 4.0.4)에서 재현했습니다. `/etc/sysctl.conf`에 1048576, `/usr/lib/sysctl.d/elasticsearch.conf`에 262144를 두고 실행한 결과입니다. 패키지를 설치하는 대신 9.5.5 패키지와 같은 내용의 파일을 같은 위치에 두었습니다.

| 적용 경로 | 언제 도나 | 결과 |
| --- | --- | --- |
| `systemd-sysctl` | 부팅, 패키지 설치와 업그레이드(postinst) | 262144. 패키지 값이 이김 |
| `sysctl --system`(procps) | 사람이 직접 실행할 때 | 1048576. `/etc/sysctl.conf`를 맨 마지막에 읽음 |
| `/etc/sysctl.d/elasticsearch.conf`에 1048576 | 둘 다 | 1048576. 같은 이름이 패키지 파일을 대체 |

- 같은 설정이 여러 파일에 있으면 파일명과 실제 값을 함께 확인하세요. 예를 들어 `10-map-count.conf`에 1048576을 두어도 뒤에 읽는 `elasticsearch.conf`에 262144가 있으면 앞의 값이 바뀝니다.
- 위 시험은 Ubuntu 24.04에서 했습니다. 다른 배포판에서는 `/etc/sysctl.d/99-sysctl.conf`가 실제로 어디를 가리키는지 확인하세요. [Debian 13 릴리스 노트](https://www.debian.org/releases/trixie/release-notes/issues.html#etc-sysctl-conf-is-no-longer-honored)는 이 링크를 제거한 영향을 설명합니다.
- [Red Hat에 공개된 질문](https://access.redhat.com/solutions/3726391)은 TuneD를 쓰지 않는 RHEL 7에서 `/etc/sysctl.d/99-sysctl.conf` 링크가 없거나 끊긴 경우를 다룹니다. 대상 서버에서 링크 상태를 확인하세요. TuneD가 실행 중이면 프로필 적용 후 시스템 설정을 다시 읽는지 [`reapply_sysctl` 설정](https://github.com/redhat-performance/tuned/blob/master/tuned-main.conf)도 확인하세요. 이 실험에서는 RHEL의 부팅 순서를 재현하지 않았습니다.
- 시험한 패키지에서는 `/etc/sysctl.d/elasticsearch.conf`로 같은 이름의 배포 파일을 대체했습니다. 업그레이드와 재부팅 뒤에는 `sysctl vm.max_map_count`로 실제 값을 확인하고 기대값과 다르면 마지막으로 적용한 설정을 추적하세요.

THP(transparent huge pages), glibc malloc arena 같은 튜닝은 공식 important system configuration에 없습니다. 근거 없이 바꾸지 않습니다.

## 종료 코드 137만 찾으면 놓치는 경우

2026년 12월 18일 Rancher Desktop에서 네트워크를 끈 Elasticsearch 9.6.0 컨테이너를 매번 새로 만들었습니다. heap은 512 MiB로 고정하고 `AlwaysPreTouch`를 켰습니다. 컨테이너 메모리 상한을 바꾸고 Docker가 남긴 종료 상태를 대조했습니다.

| 조건 | 종료 코드 1회 / 2회 | `State.OOMKilled` 1회 / 2회 |
| --- | --- | --- |
| 상한 1,400 MiB, 시작 로그 확인 후 SIGKILL | 137 / 137 | false / false |
| 상한 384 MiB, 시작 중 메모리 부족 | 70 / 70 | true / true |

두 조건 모두 같은 결과가 반복됐습니다. 이 네 건에서 137만 OOM으로 분류하면 강제 종료 두 건을 모두 잘못 분류하고, 런타임이 OOM으로 기록한 두 건은 모두 놓칩니다. 70도 OOM 전용 코드는 아닙니다. 컨테이너를 다시 만들기 전에 `docker inspect`의 종료 상태, 메모리 제한과 같은 시각의 커널 기록을 함께 확보하세요.

이 실험은 컨테이너 시작 시점의 메모리 부족을 다뤘습니다. 실행 중 JVM heap을 소진시키거나 호스트 전체의 메모리를 고갈시키지 않았습니다. 컨테이너 안에서 호스트 커널 로그를 볼 수 없어 커널이 종료한 세부 프로세스까지는 확인하지 못했습니다.

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [diagnostics.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/diagnostics.py) · [exit.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/exit.json)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**노드 장애 조사는 프로세스가 종료된 시각부터 시작하세요.**

429 응답만으로 JVM 종료를 단정할 수 없습니다. 같은 시각의 Elasticsearch와 JVM, 운영체제 기록을 대조하고 프로세스가 살아 있었다면 요청 거부 원인을 조사하세요.

</aside>

| 상황 | 먼저 할 것 |
| --- | --- |
| 노드가 재시작됨 | 종료 흔적으로 SIGTERM, JVM OOM, OS OOM, GC 정지 중 무엇인지 가름 |
| 429가 간헐적으로 | breaker 종류 확인, `request`면 aggregation, `parent`면 heap 전체 |
| heap이 평소에도 85% 이상 | shard, 필드 수부터 줄임. heap 증설은 그다음 |
| OS OOM killer | heap 비율, 다른 프로세스, 컨테이너 한도 |

## 참고 문서

- [JVM settings](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)
- [Circuit breaker errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors)
- [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)
- [Rejected requests](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)
- [High JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)
- [Important system configuration](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-system-configuration)
- [Important settings configuration](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-settings-configuration)
- [systemd sysctl.d(5)](https://www.freedesktop.org/software/systemd/man/latest/sysctl.d.html)
- [vm.max_map_count](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count)
- [Red Hat solution 3726391](https://access.redhat.com/solutions/3726391)
- [Debian 13 release notes 5.1.15](https://www.debian.org/releases/trixie/release-notes/issues.html)
- [TuneD · reapply_sysctl](https://github.com/redhat-performance/tuned/blob/master/tuned-main.conf)
