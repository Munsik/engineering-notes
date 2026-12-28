---
title: "Elasticsearch 노드 교체와 rolling restart 점검 순서"
description: "노드 교체 전에 남은 노드가 master를 선출하고 shard를 받을 수 있는지 확인합니다. 한 단계씩 작업하고 다음 노드로 넘어가기 전에 클러스터 상태를 다시 봅니다."
related:
  - operations/08-recoverability
  - operations/07-unstable-cluster
  - change/02-change-process
sidebar:
  label: 07. 클러스터 구성 변경
  order: 7
tags: [changes, incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-21'
---

인증서를 교체한 노드가 목록에 돌아왔고 주문 검색도 됩니다. 다음 노드를 내려도 될까요? 지금 응답하는 노드 가운데 누가 투표에 참여하는지, 주문을 담은 shard의 복사본이 어디에 있는지부터 확인해야 합니다.

:::note[기준]
- 2026-12-21에 자체 관리형 Elasticsearch 9.6.0 Basic에서 [노드 재시작과 할당 설정 복원](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset/README.md)을 두 번 시험했습니다. 관리형 서비스의 노드 교체 절차와 버전 업그레이드는 다루지 않습니다.
- [점검 명령](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/cluster-config.console)은 조회부터 시작합니다. 실험에서는 외부 연결을 차단하고 인증을 껐습니다. 인증서와 API 키 교체는 공식 절차를 확인했으며 이 환경에서 실행하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

## rolling restart

노드를 한 대씩 재시작할 때도 남은 노드가 맡을 일을 두 가지로 나눠 봅니다. master는 클러스터 상태 변경을 조율합니다. 데이터 노드는 실제 shard를 보관합니다. 한 노드가 [두 역할](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles)을 맡으면 그 노드를 내리는 순간 투표와 데이터 양쪽에 영향을 줍니다.

| 작업 전 질문 | 다음 단계로 넘어가지 않는 경우 |
| --- | --- |
| [남은 노드로 선출이 가능한가?](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-quorums) | 현재 투표 구성의 과반이 서로 통신할 수 없거나 master가 될 후보가 남지 않습니다. |
| [필요한 복사본이 남는가?](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards) | 업무에 필요한 shard의 활성 복사본이 중단할 노드에만 있습니다. |
| [복구할 곳이 있는가?](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) | 할당 필터, 디스크 여유 공간 또는 같은 shard 복사본의 배치 제약 때문에 복구할 노드가 없습니다. |

[상태가 green](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)이어도 replica를 요청하지 않은 index는 primary shard만으로 정상입니다. 예를 들어 primary shard 하나에 replica가 0개라면 그 shard가 있는 노드를 내리는 동안 해당 데이터가 필요할 때 어떻게 처리할지 먼저 정해야 합니다.

```console
GET _cluster/health
GET _cat/shards/orders?v&h=index,shard,prirep,state,node
GET _cluster/settings?flat_settings=true
GET _nodes/settings?filter_path=nodes.*.name,nodes.*.settings.cluster.routing.allocation.enable
```

1. [클러스터 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)과 [노드별 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info)을 저장합니다. `include_defaults=true`는 한 노드의 설정과 기본값을 사용합니다. 노드마다 구성이 다르면 이 응답 하나로 전부 판단할 수 없습니다.
2. [공식 재시작 절차](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures)에 따라 데이터 노드가 잠시 빠지는 동안 불필요한 replica 할당을 줄이려면 `cluster.routing.allocation.enable`을 `primaries`로 제한합니다. 이 설정은 [이후의 할당](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)에 적용됩니다. 이미 배치된 replica를 제거하지 않습니다. 쓰기를 잠시 줄이고 플러시할 수 있는지도 검토합니다.
3. 한 대를 재시작한 뒤 합류를 확인하고 작업 전 설정을 복원합니다. [클러스터 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)에서 시간 초과, 미할당, 초기화와 이동 중인 shard를 확인합니다. 복구가 끝났을 때 업무 조회와 다음 노드의 투표·복사본 조건을 다시 확인합니다.

## 설정 해제와 이전 값 복원

[동적 설정의 우선순위](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings)는 `transient`, `persistent`, `elasticsearch.yml`, 제품 기본값 순입니다. 새 변경에는 `persistent`를 권장합니다. `null`은 지정한 계층의 값을 지웁니다. 그 자리에 과거 값이 자동으로 다시 들어오지는 않습니다.

[이전 9.6.0 실험](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)은 master 전용 한 대와 데이터 노드 두 대를 사용했습니다. [두 차례의 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json)에서 데이터 노드가 돌아왔을 때 `protected`의 문서 800건을 셀 수 있었지만 미할당 replica가 1개였습니다. 이전에 명시한 할당 값이 없어 `null`로 해제하자 두 번 모두 미할당이 0개가 됐습니다. master 한 대만 둔 구성으로 선출 장애까지 검증할 수는 없습니다.

<span id="재합류한-노드와-미할당-복제본"></span>

### 재합류한 노드와 미할당 replica

이번에는 [새 클러스터 두 곳](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset/run.py)에 각각 투표 노드 3대를 두고 그중 2대에만 데이터를 저장했습니다. `orders`에는 합성 주문 1건, primary shard 1개와 replica 1개가 있습니다. 모든 노드의 시작 설정은 `primaries`이고 작업 전에는 `persistent`에 `all`을 명시했습니다. 원인을 구별하려고 실험 index에서만 [노드 이탈 후 할당 지연](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/delaying-allocation-when-node-leaves)을 0으로 뒀습니다.

아래 숫자는 `orders`의 미할당 shard 수입니다. 두 번 모두 primary shard가 계속 활성 상태여서 1은 replica 하나가 빠졌다는 뜻입니다. [문서 수](https://www.elastic.co/docs/api/elasticsearch/operation/operation-count)는 매 단계에서 1건이었습니다.

| 단계 | [1회차](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset/raw/run1.jsonl) 미할당 | [2회차](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset/raw/run2.jsonl) 미할당 | index 상태 |
| --- | --- | --- | --- |
| 작업 전 | 0 | 0 | green |
| `primaries`로 제한하고 한 대 중단 | 1 | 1 | yellow |
| 노드 재합류 | 1 | 1 | yellow |
| `persistent`에 `null` 전송 | 1 | 1 | yellow |
| 원래 값 `all` 복원 | 0 | 0 | green |

`null` 요청은 두 번 다 성공했지만 노드의 `primaries`가 다시 적용됐습니다. [할당 설명](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain)에서 두 데이터 노드 모두 `enable` 항목이 `NO`였습니다. **이때는 다음 노드를 내리지 않습니다.** 원래 값 `all`을 복원한 뒤에야 복사본이 두 개로 돌아왔습니다. [단계별 검산](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset/check.py)에서 미할당 수와 문서 수의 회차 간 절대 차이는 각각 0이었습니다. 복구에 걸린 시간은 측정하지 않아 어느 회차가 더 빨랐는지 알 수 없습니다. 두 노드를 동시에 중단한 경우도 시험하지 않았습니다.

[핵심 판단으로 이동](#key-takeaway)

## 노드 추가와 제거

잠시 재시작할 노드와 영구히 뺄 노드는 다르게 처리합니다. [데이터 노드를 제거](https://www.elastic.co/docs/deploy-manage/maintenance/add-and-remove-elasticsearch-nodes)할 때는 기존 제외 목록을 보관한 뒤 `cluster.routing.allocation.exclude._name`에 대상 이름을 반영합니다. 다른 작업의 제외 항목을 덮어쓰지 마세요. shard가 실제로 빠져나갔는지 확인한 뒤 노드를 내리고 이번에 추가한 제외만 해제합니다.

[디스크 할당 기준](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)의 기본 사용률은 low 85%, high 90%입니다. low를 넘은 노드는 일반적으로 새 복사본을 받지 않습니다. 새 index의 primary shard는 예외지만 replica에는 이 제한이 적용됩니다. high를 넘으면 Elasticsearch가 shard를 다른 곳으로 옮기려고 합니다. 비율 기준에는 필요한 여유 공간의 상한도 있으므로 실제 설정을 확인하세요. 티어와 영역 조건까지 만족하는 후보가 모두 막히면 클러스터 전체에 빈 공간이 있어도 이동할 수 없습니다.

[데이터 역할을 제거](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles)할 때도 먼저 shard를 비웁니다. shard 데이터가 남으면 데이터 역할이 없는 노드는 시작을 거부합니다. 데이터와 master 역할을 모두 뺀다면 빈 데이터 경로로 새 노드를 구성하는 방법을 먼저 검토하세요.

## master 후보 노드 교체

[현재 투표 구성](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-voting)은 master 후보 목록과 다를 수 있습니다. 다음 요청에서 `last_committed_config`의 ID를 `nodes`의 이름과 대조하세요. [클러스터 상태 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-state)는 내부 구조를 반환하고 반복 호출하면 부담이 크므로 교체 시점에만 필요한 항목을 조회합니다.

```console
GET _cluster/state?filter_path=metadata.cluster_coordination.last_committed_config,nodes.*.name
```

투표 구성원이 3대라면 과반은 2대입니다. 2대만 남은 상태에서 그중 한 대를 더 내리면 현재 구성으로는 선출할 수 없습니다. 새 노드가 목록에 보이더라도 투표 구성이 갱신됐는지 확인하세요. [투표 전용 노드](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles)는 표를 행사해도 master가 될 수 없습니다.

영구 축소로 투표 구성이 3대 미만이 되거나 master 후보의 절반 이상을 한꺼번에 제거하려면 [투표 제외 절차](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-post-voting-config-exclusions)를 먼저 따릅니다. 성공 응답을 확인하고 대상 노드를 중단한 뒤 [제외 목록을 정리](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-delete-voting-config-exclusions)합니다. 일시적인 재시작에는 이 절차를 적용하지 않습니다.

## TLS 인증서 교체

[인증서 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates)에서 `expiry`와 사용 경로를 확인합니다. 응답에는 신뢰용 인증서도 포함되며 자바 런타임의 기본 SSL 컨텍스트에서 가져온 인증서는 빠질 수 있습니다. 기존 연결이 유지돼도 교체한 인증서로 새 연결이 된다는 보장은 없습니다. 노드 간 통신과 애플리케이션의 HTTPS 요청을 각각 새로 연결해 확인하세요.

![인증서 목록에서 경로와 주체, 만료 시각을 조회한 화면입니다.](../../../assets/change/ssl-certificates-expiry.jpg)

- [같은 인증 기관(CA)](https://www.elastic.co/docs/deploy-manage/security/same-ca)에서 갱신하고 설정과 비밀번호가 같으면 같은 파일 이름으로 교체해 [자동으로 다시 읽게](https://www.elastic.co/docs/deploy-manage/security/updating-certificates) 할 수 있습니다. 인증서와 개인 키를 별도 PEM 파일로 관리한다면 동시에 바꿉니다. Elastic은 rolling restart를 권장합니다.
- 키 저장소 비밀번호도 바꾸면 [새 파일 이름](https://www.elastic.co/docs/deploy-manage/security/same-ca)을 사용해 조기 로드를 피하고 설정과 비밀번호를 갱신한 뒤 rolling restart합니다.
- [CA를 변경](https://www.elastic.co/docs/deploy-manage/security/different-ca)한다면 먼저 새 CA를 신뢰하도록 설정합니다. 노드와 관련 클라이언트가 새 체인을 검증하는지 확인하고 이전 CA에 의존하는 연결이 없어진 뒤에만 이전 신뢰 항목을 제거합니다.

## plugin

패치 버전만 달라져도 대부분의 [plugin](https://www.elastic.co/docs/reference/elasticsearch/plugins/listing-removing-updating)은 실행할 Elasticsearch 버전과 정확히 맞는 빌드가 필요합니다. 예외는 안정화된 plugin API로 만든 텍스트 분석 plugin입니다. 같은 메이저 안에서 쓸 수 있지만 빌드 기준보다 낮은 버전으로 내리면 호환을 전제할 수 없습니다.

[번들 JVM](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/installing-elasticsearch)을 기본으로 검토하세요. `ES_JAVA_HOME`으로 별도 JDK를 지정했다면 대상 버전과의 호환성을 따로 확인합니다. 운영체제 변경 후 시작이 거부되면 [시작 전 검사](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/bootstrap-checks)에서 실패한 항목부터 확인하세요.

## 재시작과 별도로 확인할 변경

| 변경 | 확인할 기록과 조치 |
| --- | --- |
| [라이선스](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get) | 자체 관리형의 기본 Basic은 [만료되지 않습니다](https://www.elastic.co/docs/deploy-manage/license/manage-your-license-in-self-managed-cluster). 유료 라이선스를 바꾸면 재시작 없이 적용됩니다. [변경 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-post)에 사라질 기능이 나오면 [구독표](https://www.elastic.co/subscriptions)와 사용 현황을 대조한 뒤 진행하세요. |
| [REST API 키](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) | 생성 당시 권한을 기준으로 하므로 사용자 역할만 줄인 뒤 기존 키까지 바뀌었다고 판단하지 마세요. [유효한 키](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-get-api-key)는 소유자 자격으로 [갱신](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-update-api-key)할 수 있습니다. 갱신할 때마다 소유자의 현재 권한을 반영하므로 기존 권한 명세와 함께 확인합니다. |
| [스냅샷 저장소](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/self-managed) | 한 저장소에는 한 클러스터만 쓰도록 하고 다른 클러스터는 읽기 전용으로 등록합니다. [저장소 분석](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-repository-analyze)은 실제로 읽고 씁니다. 성공해도 모든 오류를 배제할 수 없으므로 전환 전에 별도 복원 시험을 하세요. |

[이전 Hosted 9.5.5 점검](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/README.md)은 요약만 남았습니다. 투표 제외는 실행하지 않았고 설정에는 `null`을 보냈습니다. 기존 값을 지울 수 있는 요청이므로 운영에서 설정 이름만 확인하려고 이 방법을 쓰지 마세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**다음 노드를 내리기 전에 남은 노드로 선출과 할당이 가능한지 다시 판단하세요.**

첫 교체가 끝나도 shard 이동은 진행 중일 수 있습니다. 선출에 필요한 노드나 수용 공간이 부족하면 교체를 멈추고 복구를 확인하세요.

</aside>
