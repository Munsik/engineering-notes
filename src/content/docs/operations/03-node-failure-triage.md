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

노드가 돌아왔는데 마지막 로그에는 오류가 없습니다. 대시보드에서 같은 시각에 HTTP 429가 보였다면 그 요청 때문에 노드가 종료됐다고 볼 수 있을까요?

:::note[기준과 전제]
2026년 12월 20일에 자체 운영 Linux의 Elasticsearch 9.x를 기준으로 확인했습니다. [조회 명령](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-triage.console)은 [9.6.0 Basic 격리 실험](https://github.com/Munsik/engineering-notes/tree/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-exit)에서 실행했습니다. 보안을 켠 환경에서는 아래 API의 클러스터 `monitor` 권한을 확인하세요. Hosted에서는 호스트 설정을 바꾸는 절차를 적용하지 않습니다. 과거 Hosted 9.5.5의 요청별 응답은 보존되지 않아 이번 검증에서 제외했습니다.
:::

[핵심 판단](#key-takeaway)

## 종료 원인부터 구분한다

서비스 관리자나 컨테이너에서 이전 프로세스의 시작·종료 시각과 ID를 확보하세요. 같은 시간대로 맞춘 뒤 Elasticsearch, 자바 가상 머신(JVM), 호스트 기록을 나란히 놓습니다. 같은 프로세스가 계속 실행 중인데 클러스터에서만 빠졌다면 [노드 이탈](../07-unstable-cluster/)부터 조사하세요.

| 흔적 | 무엇을 더 확인할까 |
| --- | --- |
| 종료 코드 143 | 서비스 중지 요청자, 배포 이력과 정상 종료 완료 메시지를 찾습니다. [자식 셸 두 개](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/exit-status.sh)에서 직접 `exit 143`을 실행하거나 자신에게 SIGTERM을 보냈을 때 부모가 읽은 값은 두 회차 모두 143이었습니다. |
| `OutOfMemoryError: Java heap space` | [자바 힙에 객체를 할당하지 못했습니다](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html). 오류 이름만으로 메모리 누수나 프로세스 종료를 확정하지 마세요. [힙 덤프](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)의 기본 위치는 9.0에서 data, 9.1부터 logs입니다. 실제 `-XX:HeapDumpPath`도 확인합니다. |
| 로그가 갑자기 끊김 | 커널 기록에서 종료된 프로세스 ID를 대조합니다. [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)의 `memory.events.local`에서 `oom_kill` 증가량은 해당 그룹에서 메모리 부족으로 종료된 프로세스 수입니다. 어떤 프로세스가 메모리 압박을 일으켰는지는 알 수 없습니다. |
| 응답 지연과 긴 가비지 컬렉션(GC) | [GC 로그](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)에서 멈춘 시간과 회수 후 힙 추세를 봅니다. 긴 지연만으로 재시작을 단정하지 않습니다. |

## 종료 코드 137만 찾으면 놓치는 경우

12월 18일에 네트워크를 끈 Elasticsearch 9.6.0 컨테이너 네 개를 차례로 실행했습니다. 힙은 512 MiB로 고정하고 `AlwaysPreTouch`를 켰습니다. [당시 실행 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/diagnostics.py)와 [종료 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/exit.json)을 다시 대조했습니다.

| 조건 | 종료 코드 1회 / 2회 | `State.OOMKilled` 1회 / 2회 |
| --- | --- | --- |
| 1,400 MiB, 시작 로그 확인 후 SIGKILL | 137 / 137 | false / false |
| 384 MiB, 시작 중 종료 | 70 / 70 | true / true |

137만 메모리 부족으로 분류하면 강제 종료 두 건을 잘못 분류하고 Docker가 메모리 부족으로 기록한 두 건을 모두 놓칩니다. 70도 원인을 확정하는 코드는 아닙니다. [당시 실험](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks)에서는 상한과 강제 종료 여부가 함께 바뀌었습니다.

12월 20일에는 강제 종료 없이 같은 힙과 시작 옵션으로 새 컨테이너를 띄워 [메모리 상한](https://docs.docker.com/engine/containers/resource_constraints/)만 바꿨습니다. [첫 회차](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-exit/raw/run1.json)와 [두 번째 회차](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-exit/raw/run2.json) 모두 1,400 MiB에서는 진단 요청 7건이 모두 HTTP 200이었고 검사 시점에 노드가 실행 중이었습니다. 384 MiB에서는 두 번 모두 조회 전에 코드 70과 `OOMKilled=true`를 남겼습니다. 같은 조건에서 종료 여부와 OOM 표시가 달라진 경우는 없었습니다.

두 실험 모두 호스트 커널 기록이 없어 커널이 종료한 세부 프로세스는 확인하지 못했습니다. 운영 중인 JVM의 힙을 소진시킨 실험도 아닙니다. 컨테이너를 교체하기 전에 [docker inspect](https://docs.docker.com/reference/cli/docker/inspect/)로 상태와 한도를 보존하고 커널 기록을 확보하세요.

## circuit breaker 429

[회로 차단기(circuit breaker)](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors)가 요청을 거부하면 HTTP 429와 `circuit_breaking_exception`이 나타납니다. [기본 한도](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)는 힙 대비 비율입니다. 차단기는 모든 메모리 할당을 추적하지 않으므로 한도를 올리면 보호 여유가 줄어듭니다.

| 오류에 표시된 차단기 | 기본값과 조사 대상 |
| --- | --- |
| parent | 실제 사용량을 보는 기본 설정은 95%. `indices.breaker.total.use_real_memory=false`이면 하위 차단기 예약량을 기준으로 70% |
| request | 60%. 큰 집계 등 요청 처리에 쓰는 구조 |
| fielddata | 40%. 필드 데이터를 힙에 올리는 비용 |
| inflight_requests | 100%. 전송 중인 요청에도 parent 한도 적용 |

[노드 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats)에서 같은 프로세스의 `breakers.*.tripped` 누계가 조사 구간에 얼마나 늘었는지 보세요. [대기열 포화](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)나 [색인 부하](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-pressure-settings)로도 429가 발생합니다. `es_rejected_execution_exception`이면 거부 사유에 따라 [검색 동시성](../05-slow-cluster/)이나 [bulk 크기](../../data/04-shards-and-bulk/)를 줄여 재확인하세요.

## 힙이 회복되는지 확인하기

[노드 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes)의 `heap.percent`는 전체 힙을 한순간에 본 값입니다. [JVM 메모리 압박](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)을 확인하려면 같은 노드에서 아래 요청을 반복하세요.

```console
GET _nodes/stats/jvm?filter_path=nodes.*.name,nodes.*.jvm.mem.pools.old
```

Old 영역의 사용률은 `100 × used_in_bytes / max_in_bytes`입니다. 앞서 기동한 두 노드의 첫 JVM 통계에서 전체 힙은 모두 21%였지만 Old 영역은 13.18%와 13.79%로 0.61%p 차이가 났습니다. 시작 직후의 낮은 값만으로 부하가 걸린 뒤의 상태를 알 수 없습니다.

압박이 계속 85%를 넘으면 부하를 줄이세요. 특정 대시보드를 열 때만 치솟는다면 [실행 중인 검색 작업](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list)과 [활동이 많은 스레드](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads)를 대조합니다. 작업 목록 API는 실험 단계입니다. 조용한 시간에도 높으면 샤드와 필드 수를 점검합니다. [진단 자료](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic)는 수집 시점의 상태이므로 장애 당시의 로그와 함께 보관하고 호스트 정보가 포함될 수 있어 공개하지 마세요.

## 호스트 한도와 힙을 함께 확인하기

[JVM 설정](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)은 역할과 가용 메모리에 따른 자동 크기 조정을 권합니다. 직접 지정할 때는 `Xms`와 `Xmx`를 같게 두고 컨테이너라면 그 안에서 쓸 수 있는 메모리의 50%를 상한으로 잡습니다. 호스트를 공유하는 노드의 힙 합계도 전체 가용량의 50% 이내로 둡니다. 네트워크 버퍼 같은 힙 외부 메모리와 파일 시스템 캐시에도 공간이 필요합니다.

| [Linux 점검 항목](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-system-configuration) | 확인할 값과 예외 |
| --- | --- |
| [스왑](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/setup-configuration-memory) | 가능하면 끕니다. 메모리 잠금을 택했다면 [노드 정보](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info)의 `process.mlockall`을 확인합니다. 힙 외부까지 잠긴다고 가정하지 않습니다. |
| [파일 디스크립터](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/file-descriptors)와 [스레드](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/bootstrap-checks) | 서비스 계정이 파일을 최소 65,535개 열고 스레드를 최소 4,096개 만들 수 있는지 확인합니다. 로그인 셸의 한도와 비교할 때 실제 서비스 설정을 우선합니다. |
| [TCP 재전송](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/system-config-tcpretries) | `net.ipv4.tcp_retries2`를 낮추면 장애를 빨리 감지할 수 있지만 다른 TCP 연결도 영향을 받습니다. 불안정한 네트워크에서 문서 예시 5를 일괄 적용하지 마세요. |

[시작 검사](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/bootstrap-checks)와 [권장 설정](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count)을 구분하세요. Linux에서 메모리 매핑을 쓰는 경우 검사 하한은 262144이고 권장값은 1048576 이상입니다. systemd 기반 RPM·Debian 패키지가 설정하는 값은 9.0~9.5에서 262144, 9.6부터 1048576입니다.

:::note[정정]
모든 배포판에서 특정 파일이 마지막에 적용된다는 설명을 철회했습니다. 이전 Ubuntu 시험은 실행 원본이 없어 결과표를 뺐습니다. 위 패키지의 기본값을 바꿔야 한다면 `/etc/sysctl.d/elasticsearch.conf`에 설정을 모으고 중복 항목을 확인하세요. 업그레이드나 재부팅 뒤에는 `sysctl vm.max_map_count`로 실제 값을 읽으세요.
:::

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**노드가 사라지면 먼저 이전 프로세스의 종료 여부와 시각을 확인하세요.**

HTTP 429만으로는 JVM이 종료됐는지 알 수 없습니다. 종료 시각을 기준으로 JVM 오류와 운영체제의 커널 기록에서 프로세스 ID를 대조하세요. 실험에서는 강제 종료가 137, 메모리 부족이 70으로 기록됐으므로 컨테이너를 교체하기 전에 종료 상태와 한도도 저장하세요. 프로세스가 살아 있다면 429 응답 본문과 거부 누계의 변화부터 확인하세요.

</aside>
