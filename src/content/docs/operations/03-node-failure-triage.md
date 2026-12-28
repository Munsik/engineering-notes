---
title: "Elasticsearch 노드 종료 원인 진단과 JVM·OS OOM 구분"
description: "프로세스가 종료된 시각에 맞춰 Elasticsearch와 JVM, 운영체제 기록을 대조합니다. 종료 코드와 컨테이너 상태로 알 수 있는 범위, HTTP 429의 원인을 따로 확인합니다."
related:
  - operations/07-unstable-cluster
  - operations/06-expensive-queries
  - operations/09-offline-diagnostics
sidebar:
  label: 03. 노드 장애
  order: 3
tags: [incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

노드가 돌아왔는데 마지막 로그에는 오류가 없습니다. dashboard에서 같은 시각에 HTTP 429가 보였다면 그 요청 때문에 노드가 종료됐다고 볼 수 있을까요?

:::note[기준과 전제]
2026년 12월 28일에 Linux에서 직접 운영하는 Elasticsearch 9.x의 문서와 기존 기록을 대조했습니다. 12월 20일의 [진단 요청 7개](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-triage.console)는 [9.6.0 Basic 격리 시험](https://github.com/Munsik/engineering-notes/tree/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-exit)에서 보안을 끈 채 기동한 노드에 보냈습니다. 보안을 켠 환경에서는 아래 API의 클러스터 `monitor` 권한을 확인하세요. 호스트 설정을 바꾸는 절차는 Hosted에 적용하지 않습니다. 과거 Hosted 9.5.5의 개별 응답은 보존되지 않아 검증에서 제외했습니다.
:::

[핵심 판단](#key-takeaway)

## 종료 원인부터 구분한다

서비스 관리자나 컨테이너 기록에서 이전 프로세스의 ID와 시작·종료 시각을 찾으세요. 모든 기록을 같은 시간대로 맞춘 뒤 종료 시각을 기준으로 Elasticsearch, 자바 가상 머신(JVM), 운영체제 로그를 대조합니다. 같은 프로세스가 살아 있는데 클러스터에서만 빠졌다면 [노드 이탈](../07-unstable-cluster/)부터 조사하세요.

| 흔적 | 무엇을 더 확인할까 |
| --- | --- |
| 종료 코드 143 | 중지 요청자와 배포 이력, 정상 종료 완료 메시지를 확인합니다. [자식 셸 두 개](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/exit-status.sh)를 비교하니 직접 `exit 143`을 실행한 경우와 자신에게 SIGTERM을 보낸 경우 모두 부모가 읽은 값은 143이었습니다. 두 회차 모두 같았습니다. |
| `OutOfMemoryError: Java heap space` | [자바 heap에 객체를 할당하지 못했습니다](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html). 오류 이름만으로 메모리 누수나 프로세스 종료를 확정하지 마세요. [heap 덤프](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)의 기본 위치는 9.0에서 data, 9.1부터 logs입니다. 실제 `-XX:HeapDumpPath`도 확인합니다. |
| 로그가 갑자기 끊김 | 호스트의 커널 기록과 컨테이너 기록에서 프로세스 ID와 시작 시각이 같은 프로세스를 가리키는지 확인하세요. [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)의 `memory.events.local`에서 `oom_kill` 증가량은 해당 그룹에서 메모리 부족으로 종료된 프로세스 수입니다. 같은 그룹이 유지된 구간에서만 비교하며 하위 그룹은 합산하지 않습니다. 이 수치로 메모리 압박을 일으킨 프로세스를 가릴 수는 없습니다. |
| 응답 지연과 긴 가비지 컬렉션(GC) | [GC 로그](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)에서 멈춘 시간과 회수 후 heap 추세를 봅니다. 긴 지연만으로 재시작을 단정하지 않습니다. |

## 종료 코드 137만 찾으면 놓치는 경우

12월 18일에 네트워크를 끈 Elasticsearch 9.6.0 컨테이너 네 개를 차례로 실행했습니다. heap은 512 MiB로 고정하고 `AlwaysPreTouch`를 켰습니다. [당시 실행 코드](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/diagnostics.py)와 [종료 기록](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/exit.json)을 다시 대조했습니다.

| 조건 | 종료 코드 1회 / 2회 | `State.OOMKilled` 1회 / 2회 |
| --- | --- | --- |
| 1,400 MiB, 시작 로그 확인 후 SIGKILL | 137 / 137 | false / false |
| 384 MiB, 시작 중 종료 | 70 / 70 | true / true |

Docker 기록과 대조해 보니 종료 코드 137만 찾으면 강제 종료 두 건을 메모리 부족으로 잘못 분류하고 정작 `OOMKilled=true`인 두 건을 모두 놓칩니다. 70도 그 자체로 원인을 알려 주지 않습니다. [당시 시험](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks)에서는 메모리 상한과 강제 종료 여부가 함께 달랐습니다.

12월 20일에는 강제로 종료하지 않고 회차마다 새 컨테이너 두 개를 차례로 띄웠습니다. 두 조건 모두 CPU 한도를 2개로, heap을 512 MiB로 고정했습니다. `AlwaysPreTouch`를 켜고 추가 스왑을 허용하지 않은 채 [메모리 상한](https://docs.docker.com/engine/containers/resource_constraints/)만 바꿨습니다. 384 MiB는 기동 실패를 살펴보려고 heap보다 낮게 정한 시험값입니다. [1회차](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-exit/raw/run1.json)와 [2회차](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-exit/raw/run2.json)의 관측 결과는 같았습니다.

| 12월 20일 상한 | 검사 시점의 상태 | 회차별 진단 응답 |
| --- | --- | --- |
| 1,400 MiB | 두 번 모두 실행 중, `OOMKilled=false` | 7건 중 7건 HTTP 200 |
| 384 MiB | 두 번 모두 기동 중 종료, 코드 70과 `OOMKilled=true` | 저장된 진단 응답 0건 |

기동한 두 노드에서 버전과 구독을 확인한 요청은 진단 7건과 별개입니다. 검사 시점에 실행 중이던 컨테이너의 `State.ExitCode` 값 0은 종료 결과로 세지 않았습니다. 두 시험 모두 호스트 커널 로그가 없어 커널이 종료한 프로세스의 ID는 확인하지 못했습니다. 운영 중인 JVM의 heap을 소진시킨 시험도 아닙니다.

컨테이너를 교체하기 전에 [`docker inspect`](https://docs.docker.com/reference/cli/docker/inspect/)로 조사에 필요한 이전 상태와 한도만 비공개로 보존하고 같은 시간대의 커널 기록을 확보하세요.

[핵심 판단](#key-takeaway)

## circuit breaker 429

[메모리 차단기(circuit breaker)](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors)가 요청을 거부하면 HTTP 429와 `circuit_breaking_exception`이 나타납니다. [기본 한도](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)는 heap 대비 비율입니다. 차단기는 모든 메모리 할당을 추적하지 않으므로 한도를 올리면 보호 여유가 줄어듭니다.

| 오류에 표시된 차단기 | 기본값과 조사 대상 |
| --- | --- |
| parent | 실제 사용량을 보는 기본 설정은 95%. `indices.breaker.total.use_real_memory=false`이면 하위 차단기 예약량을 기준으로 70% |
| request | 60%. 큰 집계 등 요청 처리에 쓰는 구조 |
| fielddata | 40%. 필드 데이터를 heap에 올리는 비용 |
| inflight_requests | 100%. 전송 중인 요청에도 parent 한도 적용 |

12월 20일에 기동한 두 노드에서 위 네 차단기의 `tripped`는 조회 당시 모두 0이었습니다. 이 기동 시험에서는 429를 유발하지 않았습니다. 장애 후 새 프로세스에서 읽은 누계로 이전 프로세스의 거부 여부를 판단할 수도 없습니다.

[노드 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats)에서 같은 프로세스의 `breakers.*.tripped` 누계가 조사 구간에 얼마나 늘었는지 보세요. [대기열 포화](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)나 [색인 부하](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-pressure-settings)로도 429가 발생합니다. `es_rejected_execution_exception`이면 거부 사유에 따라 [검색 동시성](../05-slow-cluster/)이나 [bulk 크기](../../data/04-shards-and-bulk/)를 줄여 재확인하세요.

<span id="힙이-회복되는지-확인하기"></span>

## heap이 회복되는지 확인하기

[노드 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes)의 `heap.percent`는 전체 heap을 한순간에 본 값입니다. [JVM 메모리 압박](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)을 확인하려면 같은 노드에서 아래 요청을 반복하세요.

```console
GET _nodes/stats/jvm?filter_path=nodes.*.name,nodes.*.jvm.mem.pools.old
```

old 영역의 사용률은 `100 × used_in_bytes / max_in_bytes`입니다. 최댓값이 없거나 0 이하면 계산을 보류하세요. 12월 20일에 기동한 두 노드의 첫 JVM 통계에서 전체 heap 사용률은 모두 21%였습니다. old 영역은 각각 13.18%와 13.79%로 0.61%p 차이가 났습니다. 서로 다른 노드에서 기동 직후 한 번씩 읽은 값으로는 부하를 받은 뒤의 회복 추이를 알 수 없습니다.

압박이 계속 85%를 넘으면 부하를 줄이세요. 특정 dashboard를 열 때만 치솟는다면 [실행 중인 검색 작업](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list)과 [활동이 많은 스레드](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads)를 대조합니다. 작업 목록 API는 실험 단계입니다. 조용한 시간에도 높으면 shard와 필드 수를 점검합니다. [진단 자료](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic)는 수집 시점의 상태이므로 장애 당시의 로그와 함께 보관하세요. 호스트 정보가 포함될 수 있으니 공개하지 마세요.

<span id="호스트-한도와-힙을-함께-확인하기"></span>

## 호스트 한도와 heap을 함께 확인하기

[JVM 설정](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)은 역할과 가용 메모리에 따른 자동 크기 조정을 권합니다. 직접 지정할 때는 `Xms`와 `Xmx`를 같게 두고 컨테이너라면 그 안에서 쓸 수 있는 메모리의 50%를 상한으로 잡습니다. 호스트를 공유하는 노드의 heap 합계도 전체 가용량의 50% 이내로 둡니다. 네트워크 버퍼 같은 heap 외부 메모리와 파일 시스템 캐시에도 공간이 필요합니다.

| [Linux 점검 항목](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-system-configuration) | 확인할 값과 예외 |
| --- | --- |
| [스왑](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/setup-configuration-memory) | 가능하면 끕니다. 메모리 잠금을 택했다면 [노드 정보](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info)의 `process.mlockall`을 확인합니다. heap 외부까지 잠긴다고 가정하지 않습니다. |
| [파일 디스크립터](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/file-descriptors)와 [스레드](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/bootstrap-checks) | 서비스 계정이 파일을 최소 65,535개 열고 스레드를 최소 4,096개 만들 수 있는지 확인합니다. 로그인 셸의 한도와 비교할 때 실제 서비스 설정을 우선합니다. |
| [TCP 재전송](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/system-config-tcpretries) | `net.ipv4.tcp_retries2`를 낮추면 장애를 빨리 감지할 수 있지만 다른 TCP 연결도 영향을 받습니다. 불안정한 네트워크에서 문서 예시 5를 일괄 적용하지 마세요. |

[시작 검사](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/bootstrap-checks)와 [권장 설정](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count)을 구분하세요. Linux에서 메모리 mapping을 쓰는 경우 검사 하한은 262144이고 권장값은 1048576 이상입니다. systemd 기반 RPM·Debian 패키지가 설정하는 값은 9.0~9.5에서 262144, 9.6부터 1048576입니다.

:::note[정정]
모든 배포판에서 특정 파일이 마지막에 적용된다는 설명을 철회했습니다. 이전 Ubuntu 시험은 실행 원본이 없어 결과표를 뺐습니다. 위 패키지의 기본값을 바꿔야 한다면 `/etc/sysctl.d/elasticsearch.conf`에 설정을 모으고 중복 항목을 확인하세요. 업그레이드나 재부팅 뒤에는 `sysctl vm.max_map_count`로 실제 값을 읽으세요.
:::

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**프로세스가 종료됐다면 그 시각을 기준으로 JVM과 운영체제 기록을 대조하세요.**

컨테이너를 교체하기 전에 이전 프로세스의 ID와 시작·종료 시각, 컨테이너 상태와 메모리 한도를 보존하세요. 종료 코드가 137이고 같은 시각에 HTTP 429가 있었어도 두 값만으로는 메모리 부족이나 종료 원인을 확정할 수 없습니다.

같은 프로세스가 계속 실행 중이면 JVM이 종료됐다고 판단하지 마세요. 노드가 클러스터에서 이탈했는지부터 확인하세요. 429는 응답에 적힌 사유와 해당 프로세스에서 차단기 작동 횟수나 스레드 풀 거부 횟수가 얼마나 늘었는지 따로 대조하세요.

</aside>
