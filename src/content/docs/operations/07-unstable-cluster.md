---
title: "Elasticsearch에서 node-left가 반복되거나 마스터가 바뀔 때"
description: "이탈 당시 마스터의 node-left 사유를 같은 노드의 재합류·종료 기록과 대조합니다. 마스터가 바뀐 시각과 문서 조회 실패도 따로 확인합니다."
related:
  - operations/03-node-failure-triage
  - data/06-mappings-and-fields
  - change/07-cluster-config
sidebar:
  label: 07. 불안정한 클러스터
  order: 7
tags: [incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

같은 노드가 빠졌다가 돌아왔습니다. 마스터에는 `disconnected`가 남았습니다. 방화벽부터 점검해야 할까요? [노드 이탈 진단 절차](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)에 따라 먼저 같은 노드의 다음 합류 기록을 찾으세요. 프로세스가 재시작했을 때도 연결은 끊깁니다.

:::note[적용 범위]
직접 운영하는 Linux 환경이 대상입니다. 2026년 12월 28일 공식 문서를 대조했습니다. 12월 20일 [두 노드 실험](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left)은 Docker의 Elasticsearch 9.6.0 Basic에서 보안을 끄고 진행했습니다. [직접 운영하는 환경의 구독표](https://www.elastic.co/subscriptions)에서 클러스터 구성과 `flattened` 필드 타입은 Basic에 포함됩니다. 관리형 서비스의 호스트 설정과 역할별 접근 권한은 시험하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

## 통계보다 로그를 본다

[현재 마스터](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-master)와 [노드별 역할과 가동 시간](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes)을 확인합니다. [상태 보고서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)에서 마스터의 안정성을 살피고 [클러스터 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)에서 shard 할당 상태를 확인하세요. [조회 예제](https://github.com/Munsik/engineering-notes/blob/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/unstable-cluster.console) 중 아래 네 요청에는 클러스터 모니터링 권한(`monitor`)이 필요합니다.

```console
GET _cat/master?v&h=node
GET _cat/nodes?v&h=name,node.role,master,uptime&s=name
GET _health_report/master_is_stable
GET _cluster/health
```

지금의 마스터와 장애 당시의 마스터가 다를 수 있습니다. [선출 기록](https://www.elastic.co/docs/troubleshoot/elasticsearch/discovery-troubleshooting)의 `elected-as-master`와 각 노드의 `master node changed`를 시각순으로 맞춥니다. 이탈과 재합류 사이에 마스터가 바뀌었다면 각 시점에 마스터였던 노드의 로그를 찾으세요. [`NodeLeftExecutor`와 `NodeJoinExecutor`](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)에서 노드 ID가 같은 이탈과 합류를 연결하세요. `joining after restart`가 있으면 [해당 노드의 종료 기록](../03-node-failure-triage/)을 먼저 확인합니다.

## 빠진 이유 세 가지

| 마스터의 기록 | 확인된 사실 | 다음에 볼 기록 |
| --- | --- | --- |
| `disconnected` | 마스터에서 해당 노드로 연결된 통신 경로가 닫혔습니다. | 재시작 여부, 양쪽 전송 로그 |
| `lagging` | 노드가 정해진 시간 안에 새 클러스터 상태를 적용하지 못했습니다. | 상태 변경 이력, GC와 디스크 지연 |
| `followers check retry count exceeded` | 마스터가 보낸 상태 확인 요청이 연속으로 거절되거나 시간 안에 끝나지 않았습니다. | 실패와 시간 초과 횟수, 노드 정지와 통신 지연 |

[장애 감지](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-fault-detection)에서 연결이 닫힌 것을 감지하면 재시도를 기다리지 않고 노드 제거를 시도합니다. [기본 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings)에서 마스터가 다른 노드를 확인하는 간격은 1초, 요청별 제한은 10초, 연속 실패 기준은 3회입니다. 이 값만으로는 노드가 언제 빠질지 정확히 예측할 수 없습니다.

[클러스터 상태 배포](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-state-overview)는 별도 절차입니다. 배포 시작부터 기본 30초(`cluster.publish.timeout`) 안에 변경을 확정하지 못하면 마스터가 물러납니다. 제때 확정했어도 배포 기한까지 적용 확인을 보내지 않은 노드에는 기본 90초(`cluster.follower_lag.timeout`)를 더 줍니다. 두 값을 모든 이탈에 공통인 대기 시간으로 더하면 안 됩니다.

## 네트워크 문제와 노드 문제 구분

[이탈 사유](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)만으로 네트워크 지연과 노드 과부하를 가릴 수 없습니다. 같은 시간대의 두 기록을 비교하세요.

```mermaid
flowchart TD
    A{"같은 노드 ID의 다음 합류 기록이 있나?"}
    A -- 아니오 --> H["재시작 판단 보류<br/>시각과 로그 범위 확인"]
    A -- 예 --> B{"재시작 표시가 있나?"}
    B -- 예 --> C["종료 원인과 재시작 시각 확인"]
    B -- 아니오 --> D["통신 경로와 노드 부하를 함께 확인"]
    D --> E{"이탈 시각과 일치하는 근거가 있는가?"}
    E -- 예 --> F["같은 조건에서 다시 발생하는지 확인"]
    E -- 아니오 --> G["원인 판단을 보류하고 양쪽 로그 수집"]
```

### 연결이 밖에서 끊길 때

재시작이 없다면 [장기 TCP 연결](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings)을 끊을 수 있는 방화벽의 유휴 제한이나 세션 수명과 양쪽 노드의 연결 기록을 비교하세요. [Linux TCP 재전송 지침](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/system-config-tcpretries)은 `net.ipv4.tcp_retries2`를 5로 낮추는 예를 듭니다. 이 값은 다른 애플리케이션의 TCP 연결에도 영향을 줍니다. 손실이 많은 경로에서는 더 큰 값이 필요할 수 있습니다. 변경 전에 현재 값과 예상 영향을 기록하고 원래 값으로 되돌릴 조건을 정하세요. 재전송을 줄여도 패킷 손실 자체가 해결되지는 않습니다.

### 노드가 느려서 빠질 때

[노드 성능 진단](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)에서는 긴 가비지 컬렉션(GC), 가상 머신 정지, 스레드 대기와 이탈 시각을 대조합니다. `lagging`이 반복되면 마스터에서 `org.elasticsearch.cluster.coordination.LagDetector`를 잠시 DEBUG로 설정해 볼 수 있습니다. 문제가 생긴 노드에서 바쁜 스레드 정보를 가져오려는 시도도 실패할 수 있으므로 해당 노드의 JVM 기록을 함께 보세요.

## master가 자주 바뀔 때

[모든 노드에서 최소 5분간의 로그](https://www.elastic.co/docs/troubleshoot/elasticsearch/discovery-troubleshooting)를 모으세요. 선출 자체가 안 되면 [현재 투표 구성의 과반](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-quorums)이 서로 통신할 수 있는지 확인합니다. 선출이 반복되면 당선된 노드가 언제 왜 물러났는지 확인합니다.

마스터가 없을 때 [`cluster.no_master_block`의 기본값](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings)인 `write`는 쓰기를 막습니다. 읽기는 마지막으로 알려진 상태를 바탕으로 처리돼 오래되거나 일부만 담긴 결과가 올 수 있습니다. 조회 성공만으로 선출 완료를 판단하지 마세요.

[소규모 클러스터](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters)에서 마스터 후보 세 대 중 두 대의 표로 선출할 수 있는 구성과 [마스터 전용 노드](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles)로 부하를 분리하는 결정은 구분하세요. 후보 세 대가 모두 전용 노드여야 하는 것은 아닙니다.

## cluster state가 클 때

[클러스터 상태](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-state-overview)에는 index mapping과 shard 배치 정보가 들어갑니다. 보통 바뀐 부분을 전송합니다. [대기 작업](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-pending-tasks)에 `put-mapping`이 쌓이면 [클러스터 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-stats)에서 필드 수의 추세를 보고 [필드 기능 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps)로 대상 index에 어떤 필드가 생겼는지 확인합니다. [설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)에서 읽은 기본값과 실제 적용한 값도 구분하세요.

조회 예제의 `_field_caps`에는 대상 index 권한도 필요합니다. 권한을 확인할 때는 API 문서의 `view_index_metadata`와 `read` 항목을 보세요. 설정 조회 예제의 `filter_path`는 `defaults` 일부만 남깁니다. 이 응답만으로 모든 노드에 같은 설정이 적용됐다고 판단할 수 없습니다. 운영 환경에서는 명시적으로 지정한 클러스터 설정과 노드별 설정도 대조하세요.

[mapping이 급증](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion)하면 값이 달라질 때마다 새 키가 생기는지 확인하세요. [기본 한도 1,000개](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)에는 객체 mapping과 별칭도 포함됩니다. 키를 예측하기 힘들면 [`flattened`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)로 객체를 한 필드로 mapping할 수 있습니다. 하위 값은 키워드처럼 색인하므로 숫자 범위 검색이 필요하면 별도 숫자 필드를 검토하세요.

### 문서를 받았는데 필드 검색이 안 되는 경우

2026년 12월 20일 [두 노드 실험](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left)에서 노드를 멈추기 전에 필드 검색을 따로 확인했습니다. 각 회차에 index 두 개를 만들고 primary shard 한 개씩을 `lead`에 배치했습니다. replica는 두지 않았습니다. `seq`를 미리 매핑하고 필드 한도를 1로 정한 뒤 `index.mapping.total_fields.ignore_dynamic_beyond_limit`만 다르게 설정했습니다. 두 index에 같은 문서 `{"seq":1,"extra":42}`를 보냈습니다.

정식 두 회차에서는 `false`일 때 한도 초과로 문서가 거절되고, `true`일 때 문서는 저장돼도 새 필드는 검색되지 않을 것으로 예상했습니다. 두 회차의 결과는 같았습니다.

| 확인 항목 | `false` | `true` |
| --- | --- | --- |
| 문서 쓰기 | HTTP 400 | HTTP 201 |
| 전체 조회 | 0건 | 1건 |
| `extra`가 42인 문서 검색 | 0건 | 0건 |

HTTP 400의 오류 유형은 `document_parsing_exception`이었고 원인에 필드 한도 초과가 명시됐습니다. HTTP 201을 받은 쪽은 [원문](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)에 `extra: 42`가 남았지만 [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field)에 `extra`가 기록됐습니다. 필요한 필드가 있다면 쓰기 성공률과 함께 해당 값이 검색되는지 확인하세요. 이 비교로 필드 증가와 노드 이탈의 인과관계를 알 수는 없습니다.

<span id="green인데-조회가-먼저-끊긴-33초"></span>

<span id="green일-때-조회가-끊긴-이유"></span>

## green 확인 뒤 조회가 실패한 사례

2026년 12월 18일에는 [Rancher Desktop에서 Elasticsearch 9.6.0 노드 세 대](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks)로 별도 실험을 진행했습니다. 한 클러스터에서 마스터 후보 두 대는 그대로 두고 데이터 노드 `n3`의 Docker 네트워크를 두 차례 분리했다가 다시 연결했습니다. 당시 구독 유형을 확인할 라이선스 응답은 남아 있지 않습니다. `single`은 `n3`에만, `paired`는 `n1`과 `n3`에 한 부씩 있었습니다. [측정 코드](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/partition.py)는 `n1`에서 상태를 본 뒤 `preference=_local`로 `single`과 `paired`의 문서를 차례로 읽었습니다. 조회마다 클라이언트 제한 시간은 0.8초였습니다.

| 분리·재연결 기록 | 1회 | 2회 |
| --- | --- | --- |
| 두 노드와 red를 처음 관측 | 32.502초 | 32.856초 |
| `single` 조회 성공 | 0/28 | 0/28 |
| `paired` 조회 성공 | 28/28 | 28/28 |
| 재연결 후 세 노드와 green을 처음 관측 | 0.422초 | 0.863초 |

[과거 원본](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/partition.json)에서 분리 중 회차별로 각 index를 28번씩 읽었습니다. 시간 초과를 포함하고 분리 전과 재연결 뒤의 조회는 제외했습니다. `single`은 매회 시간 초과 26번, HTTP 502 한 번, 503 한 번 순이었습니다. HTTP 200 비율은 두 회차 모두 `single`이 0%, `paired`가 100%였습니다.

처음 27번은 상태 확인에서 green을 본 뒤 `single` 조회가 실패했습니다. 조회가 실패한 순간에도 여전히 green이었는지는 알 수 없습니다. 당시 마스터의 이탈 로그나 502 응답 본문이 없어 해당 이탈 사유와 502의 원인도 확정할 수 없습니다.

시간은 네트워크 명령이 끝난 뒤 해당 상태를 처음 확인할 때까지입니다. 중간 조회와 대기를 포함하며 두 회차 차이는 분리 후 0.354초, 재연결 후 0.441초였습니다. 이 한 문서의 결과를 사용자 전체에 적용하지 말고 다른 shard의 조회와 실제 사용자 요청을 확인하세요.

## 프로세스가 멈춘 경우와 다시 시작한 경우

2026년 12월 20일의 [두 노드 실험](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left)에서는 네트워크를 분리하지 않았습니다. 기동 직후 라이선스 조회가 HTTP 404였던 예비 두 회차는 제외했습니다. 정식 두 회차에서는 매번 새 클러스터를 만들어 Basic 라이선스를 확인한 뒤 진행했습니다. 마스터 후보는 `lead` 하나였습니다.

첫 예비 결과가 나온 뒤 정식 두 회차의 비교 기준을 정했습니다. `peer`를 일시 정지하면 확인 요청이 세 번 시간 초과되고, 재개 후 합류 기록에는 재시작 표시가 없어야 합니다. 그다음 강제 종료하면 `disconnected`가, 다시 시작하면 `joining after restart`가 있어야 합니다. 각 조치에서 한 노드로 줄었다가 두 노드와 green으로 돌아오는지도 확인했습니다.

각 회차에서 같은 노드 ID로 `peer`의 이탈 두 건과 재합류 두 건을 연결했습니다. 회차가 바뀌면 노드 ID도 달라졌습니다. 두 회차 모두 조치할 때마다 노드 수가 2대에서 1대로 줄었다가 다시 2대로 돌아왔습니다. 한 대만 남았을 때도 상태는 green이었습니다. 시험 index의 primary shard는 모두 `lead`에 있었고 replica는 없었습니다.

| 두 회차의 관측 | 일시 정지 후 재개 | 강제 종료 후 재시작 |
| --- | --- | --- |
| 이탈 사유 | `followers check retry count exceeded` · 시간 초과 3회 | `disconnected` |
| 재합류 | 재시작 표시 없음 | `joining after restart` |
| 한 노드로 확인하기까지 · 1회 | 32.268초 | 0.065초 |
| 한 노드로 확인하기까지 · 2회 | 32.429초 | 0.059초 |

표의 시간은 일시 정지 또는 강제 종료 명령이 끝난 뒤 노드가 한 대라는 상태 응답을 받을 때까지 잰 값입니다. 회차 간 차이는 일시 정지 0.161초, 강제 종료 0.006초였습니다. 상태 조회에는 70초 제한을 뒀습니다. 표의 값은 그 안에서 관측한 시간이며 로그가 찍히거나 서비스가 복구되기까지 걸린 시간은 알 수 없습니다. 두 회차의 조치 순서는 같았습니다.

두 회차 모두 예상한 이탈과 재합류 기록이 남았습니다. 일시 정지만으로도 확인 요청이 시간 안에 끝나지 않았고, 네트워크를 분리하지 않아도 프로세스가 종료되자 연결이 끊겼습니다. 선출된 마스터의 상실은 시험하지 않았고, 두 회차의 이탈 기록에 `lagging`은 없었습니다.

장애 대응을 마치기 전에 [조회에서 빠진 문서](../10-incident-runbook/#녹색으로-돌아온-뒤에도-문서가-한-건인-이유)를 확인하세요. 앞의 단일 문서 조회와 달리 이 절차는 검색에서 실패한 shard와 누락된 문서 ID를 대조합니다.

[핵심 판단](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**이탈 당시 마스터의 `node-left` 사유를 먼저 읽고, 같은 노드 ID의 다음 합류 기록과 대조하세요.**

`disconnected`만으로 방화벽 문제를 확정할 수 없습니다. 두 회차 모두 강제 종료 뒤에 이 기록이 남았습니다. `joining after restart`가 있으면 해당 노드의 종료 사유와 재시작 시각부터 확인하세요.

합류 기록을 찾지 못했다면 재시작하지 않았다고 단정하지 마세요. 시각이 맞지 않거나 기록이 부족하면 원인 판단을 보류하고 양쪽 전송 로그와 노드 부하를 대조하세요. 상태가 `green`으로 돌아와도 복구 판단은 보류하세요. 실패했던 경로에서 필요한 문서를 다시 읽어 확인하세요.

</aside>
