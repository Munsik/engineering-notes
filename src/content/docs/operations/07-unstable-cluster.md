---
title: "Elasticsearch에서 node-left가 반복되거나 마스터가 바뀔 때"
description: "이탈 당시 마스터가 기록한 사유를 재합류 로그와 대조합니다. 연결 단절, 응답 지연, 재시작을 구분하고 실제 문서 조회에 미친 영향을 확인합니다."
related:
  - operations/03-node-failure-triage
  - data/06-mappings-and-fields
  - change/07-cluster-config
sidebar:
  label: 07. 불안정한 클러스터
  order: 7
---

같은 노드가 빠졌다가 돌아왔습니다. 마스터에는 `disconnected`가 남았습니다. 방화벽부터 점검해야 할까요? [노드 이탈 진단 절차](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)에 따라 먼저 같은 노드의 다음 합류 기록을 찾으세요. 프로세스가 재시작했을 때도 연결은 끊깁니다.

:::note[적용 범위]
2026년 12월 20일 직접 운영하는 Linux 환경 기준으로 확인했습니다. [새 실험](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left)은 Docker의 Elasticsearch 9.6.0 Basic에서 보안을 끄고 진행했습니다. [직접 운영하는 환경의 구독표](https://www.elastic.co/subscriptions)에서 클러스터 구성과 `flattened` 필드 타입은 Basic에 포함됩니다. 관리형 서비스의 호스트 설정과 역할별 접근 권한은 시험하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

## 통계보다 로그를 본다

[현재 마스터](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-master)와 [노드별 역할과 가동 시간](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes)을 확인합니다. [상태 보고서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)에서 마스터의 안정성을 살피고 [클러스터 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)에서 샤드 할당 상태를 확인하세요. 아래 [조회 예제](https://github.com/Munsik/engineering-notes/blob/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/unstable-cluster.console)는 클러스터 모니터링 권한(`monitor`)이 필요합니다.

```console
GET _cat/master?v&h=node
GET _cat/nodes?v&h=name,node.role,master,uptime&s=name
GET _health_report/master_is_stable
GET _cluster/health
```

지금의 마스터와 장애 당시의 마스터가 다를 수 있습니다. [선출 기록](https://www.elastic.co/docs/troubleshoot/elasticsearch/discovery-troubleshooting)의 `elected-as-master`와 각 노드의 `master node changed`를 시각순으로 맞춥니다. 당시 마스터의 [`NodeLeftExecutor`와 `NodeJoinExecutor`](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)에서 노드 ID가 같은 이탈과 합류를 연결하세요. `joining after restart`가 있으면 [해당 노드의 종료 기록](../03-node-failure-triage/)을 먼저 확인합니다.

## 빠진 이유 세 가지

| 마스터의 기록 | 확인된 사실 | 다음에 볼 기록 |
| --- | --- | --- |
| `disconnected` | 마스터에서 해당 노드로 연결된 통신 경로가 닫혔습니다. | 재시작 여부, 양쪽 전송 로그 |
| `lagging` | 노드가 정해진 시간 안에 새 클러스터 상태를 적용하지 못했습니다. | 상태 변경 이력, GC와 디스크 지연 |
| `followers check retry count exceeded` | 마스터가 보낸 상태 확인 요청이 연속으로 거절되거나 시간 안에 끝나지 않았습니다. | 실패와 시간 초과 횟수, 노드 정지와 통신 지연 |

[장애 감지](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-fault-detection)에서 연결이 닫힌 것을 감지하면 재시도를 기다리지 않고 노드 제거를 시도합니다. [기본 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings)에서 마스터가 다른 노드를 확인하는 간격은 1초, 요청별 제한은 10초, 연속 실패 기준은 3회입니다. 이 값만으로는 노드가 언제 빠질지 정확히 예측할 수 없습니다.

[클러스터 상태 배포](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-state-overview)는 별도 절차입니다. 기본 30초(`cluster.publish.timeout`) 안에 변경이 확정되지 않으면 마스터가 물러납니다. 변경은 확정됐지만 적용 확인이 늦은 노드에는 추가로 기본 90초(`cluster.follower_lag.timeout`)를 줍니다. 두 값을 모든 이탈에 공통인 대기 시간으로 더하면 안 됩니다.

## 네트워크 문제와 노드 문제 구분

[이탈 사유](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)만으로 네트워크 지연과 노드 과부하를 가릴 수 없습니다. 같은 시간대의 두 기록을 비교하세요.

```mermaid
flowchart TD
    A["이탈과 재합류를 노드 ID로 연결"] --> B{"재시작 기록이 있는가?"}
    B -- 예 --> C["종료 원인과 재시작 시각 확인"]
    B -- 아니오 또는 불명 --> D["통신 경로와 노드 부하를 함께 확인"]
    D --> E{"이탈 시각과 일치하는 근거가 있는가?"}
    E -- 예 --> F["같은 조건에서 다시 발생하는지 확인"]
    E -- 아니오 --> G["원인 판단을 보류하고 양쪽 로그 수집"]
```

### 연결이 밖에서 끊길 때

재시작이 없다면 [장기 TCP 연결](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings)을 끊을 수 있는 방화벽의 유휴 제한이나 세션 수명과 양쪽 노드의 연결 기록을 비교하세요. [Linux TCP 재전송 지침](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/system-config-tcpretries)은 `net.ipv4.tcp_retries2`를 5로 낮추는 예를 듭니다. 이 값은 다른 애플리케이션의 TCP 연결에도 영향을 줍니다. 손실이 많은 경로에서는 더 큰 값이 필요할 수 있습니다. 변경 전에 현재 값과 영향을 확인하세요. 재전송을 줄여도 패킷 손실 자체가 해결되지는 않습니다.

### 노드가 느려서 빠질 때

[노드 성능 진단](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)에서는 긴 가비지 컬렉션(GC), 가상 머신 정지, 스레드 대기와 이탈 시각을 대조합니다. `lagging`이 반복되면 마스터에서 `org.elasticsearch.cluster.coordination.LagDetector`를 잠시 DEBUG로 설정해 볼 수 있습니다. 문제가 생긴 노드에서 바쁜 스레드 정보를 가져오려는 시도도 실패할 수 있으므로 해당 노드의 JVM 기록을 함께 보세요.

## master가 자주 바뀔 때

[모든 노드에서 최소 5분간의 로그](https://www.elastic.co/docs/troubleshoot/elasticsearch/discovery-troubleshooting)를 모으세요. 선출 자체가 안 되면 [현재 투표 구성의 과반](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-quorums)이 서로 통신할 수 있는지 확인합니다. 선출이 반복되면 당선된 노드가 언제 왜 물러났는지 확인합니다.

마스터가 없을 때 [`cluster.no_master_block`의 기본값](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings)인 `write`는 쓰기를 막습니다. 읽기는 마지막으로 알려진 상태를 바탕으로 처리돼 오래되거나 일부만 담긴 결과가 올 수 있습니다. 조회 성공만으로 선출 완료를 판단하지 마세요.

[소규모 클러스터](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters)에서 마스터 후보 세 대 중 두 대의 표로 선출할 수 있는 구성과 [마스터 전용 노드](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles)로 부하를 분리하는 결정은 구분하세요. 후보 세 대가 모두 전용 노드여야 하는 것은 아닙니다.

## cluster state가 클 때

[클러스터 상태](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-state-overview)에는 인덱스 매핑과 샤드 배치 정보가 들어갑니다. 보통 바뀐 부분을 전송합니다. [대기 작업](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-pending-tasks)에 `put-mapping`이 쌓이면 [클러스터 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-stats)에서 필드 수의 추세를 보고 [필드 기능 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps)로 대상 인덱스에 어떤 필드가 생겼는지 확인합니다. [설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)에서 읽은 기본값과 실제 적용한 값도 구분하세요.

[매핑이 급증](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion)하면 값이 달라질 때마다 새 키가 생기는지 확인하세요. [기본 한도 1,000개](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)에는 객체 매핑과 별칭도 포함됩니다. 키를 예측하기 힘들면 [`flattened`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)로 객체를 한 필드로 매핑할 수 있습니다. 하위 값은 키워드처럼 색인하므로 숫자 범위 검색이 필요하면 별도 숫자 필드를 검토하세요.

### 문서를 받았는데 필드 검색이 안 되는 경우

[두 회차](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left) 모두 기본 샤드가 하나인 인덱스 두 개에 `seq`를 미리 매핑하고 필드 한도를 1로 정했습니다. 같은 문서 `{"seq":1,"extra":42}`를 두 인덱스에 보내고 `index.mapping.total_fields.ignore_dynamic_beyond_limit`만 다르게 설정했습니다.

| 설정값 | 문서 쓰기 | 전체 조회 | extra가 42인 문서 검색 |
| --- | --- | --- | --- |
| `false` | HTTP 400 · `document_parsing_exception` | 0건 | 0건 |
| `true` | HTTP 201 | 1건 | 0건 |

두 회차에서 응답 코드와 건수는 같았습니다. 문서를 받은 쪽은 [원문](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)에 `extra: 42`가 남았지만 [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field)에 `extra`가 기록됐습니다. 검색에 필요한 필드라면 쓰기 성공률과 별도로 실제 값으로 조회되는지 확인하세요. 이 시험에서는 필드 한도 초과가 노드 이탈을 일으키는지 측정하지 않았습니다.

<span id="green인데-조회가-먼저-끊긴-33초"></span>

## green일 때 조회가 끊긴 이유

2026년 12월 18일 [Rancher Desktop의 9.6.0 노드 세 대](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks) 중 마스터 후보 두 대는 그대로 두고 데이터 노드 n3의 Docker 네트워크만 분리했습니다. `single`은 n3에만, `paired`는 n1과 n3에 한 부씩 있었습니다. [측정 코드](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/partition.py)는 n1에서 상태를 확인한 뒤 `preference=_local`로 single과 paired를 차례로 읽었습니다. 문서 조회의 클라이언트 제한 시간은 0.8초였습니다.

| 회차 | 두 노드와 red를 처음 관측 | single 성공 | paired 성공 | 재연결 후 세 노드와 green을 처음 관측 |
| --- | --- | --- | --- | --- |
| 1 | 32.502초 | 0/28 | 28/28 | 0.422초 |
| 2 | 32.856초 | 0/28 | 28/28 | 0.863초 |

[과거 원본](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/partition.json)에서 분리 중 각 인덱스의 조회 시도 28건 중 HTTP 200인 비율은 두 회차 모두 0%와 100%였습니다. 매회 single은 시간 초과 26번, HTTP 502 한 번, 503 한 번 순서였습니다. 502의 원인은 상태 코드만으로 알 수 없습니다. 처음 27번은 조회 직전 상태가 green이었습니다. 상태와 조회는 동시에 측정하지 않았습니다.

시간은 네트워크 명령 종료부터 해당 상태를 처음 확인할 때까지입니다. 중간 조회와 대기를 포함하며 두 회차 차이는 분리 후 0.354초, 재연결 후 0.441초였습니다. 성공률이 높을수록 이 경로에서 해당 문서를 더 자주 읽을 수 있었다는 뜻입니다. 다른 샤드와 실제 사용자 요청도 확인하세요.

## 프로세스가 멈춘 경우와 다시 시작한 경우

2026년 12월 20일 [별도의 두 노드 실험](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left)에서 마스터 후보는 lead 하나였습니다. 두 회차 모두 peer 컨테이너를 일시 정지했다가 재개하고, 재합류한 뒤 강제 종료하고 다시 시작했습니다. 앞선 세 노드 실험과 달리 노드의 네트워크를 분리하지 않았습니다.

| 조치 | 마스터의 이탈 기록 | 재합류 기록 | 한 노드로 관측하기까지 1회 / 2회 |
| --- | --- | --- | --- |
| 일시 정지 | `followers check retry count exceeded` · 시간 초과 3회 | 재시작 표시 없음 | 32.268초 / 32.429초 |
| 강제 종료 | `disconnected` | `joining after restart` | 0.065초 / 0.059초 |

각 조치가 끝난 뒤 노드 수가 하나라는 상태 응답을 받기까지 걸린 시간의 회차 간 차이는 일시 정지 0.161초, 강제 종료 0.006초였습니다. 로그가 찍히기까지의 시간이나 복구 시간은 아닙니다. 일시 정지만으로도 확인 요청이 실패했고 강제 종료해도 연결 단절로 기록됐습니다. 운영 환경에서 같은 로그를 보더라도 당시 노드의 정지나 종료 기록이 없다면 원인을 단정하지 마세요.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**노드가 반복해서 이탈하면 당시 master가 남긴 node-left 사유부터 읽으세요.**

연결 단절과 상태 반영 지연은 점검할 곳이 다릅니다. 해당 시각의 연결 기록이나 노드 부하와 맞지 않으면 원인을 확정하지 마세요.

</aside>
