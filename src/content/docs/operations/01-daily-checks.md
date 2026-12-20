---
title: "Elasticsearch 클러스터 일상 점검과 경보 기준"
description: "health report로 영향이 있는 항목부터 확인합니다. heap, GC, 디스크와 shard 수는 현재 값과 최근 추이를 함께 보고 이상 징후를 찾습니다."
related:
  - operations/10-incident-runbook
  - operations/04-disk-full
  - ml/anomaly-detection/06-operations
sidebar:
  label: 01. 평소 점검
  order: 1
---

아침 점검에서 JVM heap 사용률이 높습니다. 메모리 회수 뒤에도 기준선이 오르는지, 같은 시각 사용자의 요청이 밀렸는지에 따라 추적할 문제가 달라집니다.

:::note[기준]
- Elasticsearch 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 명령 모음은 [`labs/operations/daily-checks.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/daily-checks.console)에 있습니다.
- 명령 모음은 2026년 11월 30일 Elastic Cloud Hosted 9.5.5 lab에서 모두 실행해 200을 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## 한 번에 보기: health report

상태가 green으로 돌아왔는데 검색 건수는 그대로라면 무엇을 확인할까요? [9.6.0에서 두 번](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) 빈 인덱스의 기본 샤드를 할당하지 못하게 했다가 제약을 풀었습니다. 두 인덱스를 함께 조회하자 부분 결과를 허용한 검색은 복구 전후 모두 한 건을 반환했습니다. 달라진 것은 실패한 샤드 수였습니다. 새 문서를 쓴 뒤에야 두 건이 됐습니다. 샤드 복구는 `_shards.failed`로, 예상 문서의 도착은 원본의 업무 키로 따로 확인합니다.

`GET _health_report`는 클러스터 상태를 indicator별로 나눠 green, yellow, red와 원인, 영향, 조치 방법을 함께 돌려줍니다. `_cluster/health`가 shard 할당 상태만 알려 주는 것과 달리, 디스크, shard 용량, master 안정성, ILM, SLM, repository 같은 항목을 함께 봅니다([Health report API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)).

```console
GET _health_report?verbose=false
GET _health_report/disk
GET _health_report/shards_capacity
```

indicator 이름은 경로에 하나씩 넣습니다. `disk,shards_capacity`처럼 여러 개를 쉼표로 이으면 404가 납니다(로컬 9.5.5 확인).

- `verbose=false`는 원인 분석 없이 상태만 빨리 돌려줍니다. 자주 부르는 모니터링 스크립트에 씁니다.
- 상태가 green이 아닌 indicator만 상세 조회해 `diagnosis`의 조치 방법을 읽습니다.

## 지켜볼 지표와 임계값

공식 문서에 수치가 있는 것만 모았습니다.

| 지표 | 기준 | 근거 |
| --- | --- | --- |
| JVM heap 사용률 | 계속 85%를 넘으면 메모리 압박을 줄이는 조치 | [High JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure) |
| parent circuit breaker | 실제 메모리 기준 사용 시 heap의 95%에서 요청 거부(429) | [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) |
| Young GC | 완료 50ms 미만, 대략 10초에 한 번 | High JVM memory pressure |
| Old GC | 완료 1초 미만, 10분에 한 번 이하 | 같은 문서 |
| 디스크 | 85% low, 90% high, 95% flood-stage. 큰 디스크는 남은 공간 상한(200GB, 150GB, 100GB)이 먼저 적용([04](../04-disk-full/#큰-디스크에서는-남은-공간이-기준이-된다)) | [Watermark errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) |
| shard 크기 | 10GB에서 50GB, 2억 건 미만 | [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |
| 노드당 shard | `cluster.max_shards_per_node` 기본 1,000(frozen 3,000) | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |
| master heap | heap 1GB당 index 3,000개 미만 | Size your shards |

공식 수치가 없는 항목은 제 기준입니다.

| 지표 | 기준 |
| --- | --- |
| thread pool rejection(`write`, `search`) | 0이 아니면 원인 확인. 늘어나는 추세면 알림 |
| pending cluster tasks | 계속 쌓이면 master 과부하 의심 |
| 노드 수 | 기대 노드 수와 다르면 즉시 알림 |
| 노드 uptime | 의도하지 않은 재시작(uptime이 갑자기 0)을 알림 |
| snapshot | 마지막 성공 snapshot이 정책 주기의 두 배보다 오래됨 |

## 점검표

### 매일

```console
GET _health_report?verbose=false
GET _cat/nodes?v&h=name,node.role,heap.percent,ram.percent,cpu,load_1m,disk.used_percent,uptime&s=name
GET _cat/thread_pool/write,search?v&h=node_name,name,active,queue,rejected&s=node_name
GET _cat/allocation?v&s=disk.percent:desc
```

- 노드 수, heap, 디스크, rejection을 봅니다.
- `uptime`이 짧은 노드가 있으면 재시작 원인을 확인합니다([03](../03-node-failure-triage/)).

### 매주

```console
GET _cluster/stats?filter_path=indices.count,indices.shards.total,indices.mappings.total_field_count,nodes.count
GET _cat/shards?v&h=index,shard,prirep,store,docs&s=store:desc&bytes=gb
GET _slm/stats
GET */_ilm/explain?only_errors=true
```

- 전체 shard 수가 노드당 한도에 얼마나 가까운지, 50GB를 넘는 shard가 있는지 봅니다.
- ILM 오류가 있는 index를 찾습니다. ILM이 멈추면 rollover가 안 돼 shard가 커지고 디스크가 찹니다.
- snapshot 실패 횟수를 봅니다.

### 매월

- 디스크 증가 추세로 언제 85%에 닿을지 계산합니다.
- 사용 중인 버전의 known issue와 보안 공지를 확인합니다([Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)). 예를 들어 9.5.0에서 9.5.2에는 디스크와 recovery에 영향을 주는 known issue가 있어 9.5.3 이상으로 올리라고 권합니다([04](../04-disk-full/#디스크가-이유-없이-늘-때)).
- [인증서 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates)의 만료일을 실제 사용하는 인증서와 대조하세요. [인증서 교체](https://www.elastic.co/docs/deploy-manage/security/updating-certificates) 뒤에는 노드 사이와 클라이언트에서 각각 새로 연결해 보세요. 기존 연결이 유지돼 문제를 놓칠 수 있습니다. 라이선스는 [`GET _license`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get)로 따로 확인합니다. 시작 직후 404가 나오면 잠시 기다렸다가 다시 조회하세요. 여기서는 한두 달 전에 갱신 일정을 잡습니다.
- 복원 연습을 합니다. snapshot이 있어도 복원해 본 적이 없으면 장애 때 시간을 잃습니다.

## 모니터링 도구

| 도구 | 특징 |
| --- | --- |
| AutoOps | [Hosted와 Serverless](https://www.elastic.co/docs/deploy-manage/monitor/autoops/ec-autoops-regions)는 지원 리전에서 자동으로 활성화됩니다. Hosted는 AWS와 GCP 서울 리전을 지원합니다. 자체 구축, ECE, ECK에서는 [Cloud Connect](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-as-cloud-connected)로 연결하며 모든 자체 구축 라이선스에서 추가 요금 없이 AutoOps를 쓸 수 있습니다. 이때는 [지표 저장 리전](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-metrics-storage-locations)을 별도로 선택합니다. AWS의 도쿄와 싱가포르는 목록에 있지만 서울은 없습니다. 연결 전에 국외 전송 관련 내부 기준을 확인하세요. |
| Stack Monitoring | 별도 monitoring 클러스터로 지표를 모아 Kibana에서 봄. 알림 규칙 기본 제공 |
| health report + 자체 스크립트 | 외부 연결이 없는 환경에서 최소한의 상태 점검 |

운영 클러스터의 지표는 운영 클러스터가 아닌 곳에 모읍니다. 운영 클러스터가 죽으면 그 안의 모니터링 데이터도 볼 수 없기 때문입니다. 공식 Stack Monitoring 문서도 운영 클러스터와 monitoring 클러스터를 분리한 구성을 전형적인 구조로 제시합니다([Stack Monitoring](https://www.elastic.co/docs/deploy-manage/monitor/stack-monitoring)).

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**heap 사용률 한 번으로 당직자를 호출하기 전에 GC 뒤 회복 여부와 서비스 영향을 확인하세요.**

최근 여러 차례 GC 직후의 사용량과 health report의 영향 항목을 대조하세요. 사용량이 계속 높고 업무 지연도 커지면 해당 노드를 우선 조사하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 외부 연결 가능 | AutoOps를 켜고, 알림을 운영 채널에 연결 |
| 폐쇄망 | 별도 monitoring 클러스터 + health report 스크립트, 09의 수동 점검 |
| 알림이 너무 많음 | 노드 수, health red, 디스크 90%, heap 85% 지속, rejection 증가만 먼저 |

## 참고 문서

- [Health report API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)
- [High JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)
- [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)
- [Watermark errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)
- [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)
- [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings)
- [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)
- [SSL certificate API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates)
- [AutoOps for self-managed clusters](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-as-cloud-connected)
- [Stack Monitoring](https://www.elastic.co/docs/deploy-manage/monitor/stack-monitoring)
