---
title: "Elasticsearch 클러스터 일상 점검과 경보 기준"
description: "검색이 429로 실패하면 오류 본문과 같은 노드의 차단·거부 횟수를 대조합니다. heap은 GC 뒤의 추이와 사용자 영향을 함께 보고, 디스크와 shard 여유도 정기적으로 확인합니다."
related:
  - operations/10-incident-runbook
  - operations/04-disk-full
  - ml/anomaly-detection/06-operations
sidebar:
  label: 01. 평소 점검
  order: 1
tags: [incidents, alerts]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

아침 점검 중 검색이 HTTP 429로 실패했다고 가정해 보겠습니다. JVM heap 사용률은 높은데 검색 스레드 풀에서 거부한 작업은 0건입니다. 사용자 요청도 실패하고 있다면 즉시 장애 대응을 시작하세요. 원인을 좁히려면 어떤 기록을 봐야 할까요?

:::note[기준과 전제]
2026년 12월 28일에 자체 관리형 Elasticsearch 9.x 문서와 기존 시험 기록을 대조했습니다. [상태 보고 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)는 정식 기능이며 클러스터의 `monitor` 권한이 필요합니다. [점검 파일의 조회 명령 12개](https://github.com/Munsik/engineering-notes/blob/a2da21094b0cb4f5aaeb6ee903213b47c854cd11/labs/operations/daily-checks.console)는 [9.6.0 Basic 실험](https://github.com/Munsik/engineering-notes/tree/a2da21094b0cb4f5aaeb6ee903213b47c854cd11/labs/operations/breaker-check) 두 회차에서 모두 200을 반환했습니다. 격리 노드에서는 보안을 껐으므로 실제 계정의 권한을 요청별로 확인하세요. 클러스터의 `monitor` 권한만으로 점검표의 모든 요청을 실행할 수는 없습니다.
:::

[핵심 판단](#key-takeaway)

## 상태 보고서에서 먼저 볼 항목

[클러스터 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)의 색은 shard 할당 상태를 나타냅니다. [상태 보고서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)에서는 디스크 공간이나 shard 추가 여력처럼 항목별로 상태와 증상도 볼 수 있습니다. 반복 조회에서는 `verbose=false`로 비용이 큰 원인 분석을 끕니다. 이상 항목만 다시 조회해 `impacts`와 `diagnosis`가 있으면 영향 범위와 권장 조치를 읽습니다. 진단이 없거나 상태가 `unknown`이면 정상으로 처리하지 마세요.

```console
GET _health_report?verbose=false
GET _health_report/disk
GET _health_report/shards_capacity
```

두 회차 모두 첫 요청에서 디스크 상태와 증상을 함께 확인했습니다. 위 예시처럼 지표를 하나씩 조회하면 각각 200이었습니다. 별도로 두 지표를 `disk,shards_capacity`로 묶어 경로에 넣자 두 번 모두 404였습니다. 이 결과는 시험한 9.6.0에서 관측한 값입니다.

상태가 녹색으로 돌아오면 같은 검색을 다시 실행하세요. [이전 9.6.0 시험 두 회차](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness)에서 빈 index의 primary shard 할당을 막고 다른 index와 함께 검색했습니다. [부분 결과](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)를 허용하자 할당 전후 모두 한 건이었지만 `_shards.failed`는 1에서 0으로 줄었습니다. 두 번째 문서를 넣은 뒤에야 두 건이 됐습니다. 조회할 수 있는 shard가 늘어도 문서 수는 그대로일 수 있습니다. 실제 누락 여부는 원본의 문서 ID와 대조하세요.

<span id="힙-사용률과-메모리-압박"></span>

## heap 사용률과 메모리 압박

[노드 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats)에서 전체 heap의 순간 사용률과 오래 유지된 객체가 쌓이는 영역인 old pool의 사용률을 구분합니다. [JVM 메모리 압박](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)을 조사할 때는 노드별로 `old.used_in_bytes ÷ old.max_in_bytes × 100`을 계산합니다. 최댓값이 없거나 0 이하면 계산을 보류하세요. 가비지 컬렉션(GC)이 메모리를 회수한 직후의 값이 여러 번 연속 높아지는지 GC 로그와 대조합니다.

```console
GET _nodes/stats/jvm?filter_path=nodes.*.name,nodes.*.jvm.mem.heap_used_percent,nodes.*.jvm.mem.pools.old,nodes.*.jvm.gc.collectors
```

[두 회차의 노드 통계](https://github.com/Munsik/engineering-notes/tree/a2da21094b0cb4f5aaeb6ee903213b47c854cd11/labs/operations/breaker-check)는 위 예시보다 넓은 범위에서 JVM과 차단기, 스레드 풀을 한 번에 조회했습니다. 회차마다 새 노드에서 한 번씩 확인한 전체 heap 사용률은 각각 54%와 50%였습니다. old 영역은 805,306,368바이트 중 각각 45,339,544바이트와 65,219,392바이트를 써서 5.63%와 8.10%였습니다.

두 번째 노드의 전체 heap 사용률은 4%p 낮았지만 old 영역의 사용률은 2.47%p 높았습니다. 각 노드에서 아래 집계 전에 읽은 값입니다. 당시 두 노드의 Old GC 누계는 모두 0이었습니다. 한 노드에서 GC 직후의 추이를 측정하거나 429가 발생한 순간의 사용량을 기록한 값은 아닙니다.

| 항목 | 공식 기준과 적용 조건 |
| --- | --- |
| [JVM 메모리 압박](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure) | 85%를 지속해서 넘으면 압박을 줄이는 조치를 검토합니다. 한 번의 급등은 GC 이후 값과 비교합니다. |
| [GC 소요 시간과 빈도](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure) | Young GC는 50 ms 미만에 약 10초마다 한 번, Old GC는 1초 미만에 10분당 한 번 이하가 권장됩니다. 개별 소요 시간은 로그에서 확인합니다. |
| [상위 차단기](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) | 실제 메모리를 반영하는 기본 구성에서는 heap의 95%, 해당 옵션을 끄면 70%가 기본 한도입니다. 현재 사용률만으로 어떤 요청이 거부됐는지는 알 수 없습니다. |

### 검색 거부가 0인데 429가 나온 경우

[요청 차단기](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)는 집계와 같은 작업에 필요한 메모리의 예상량을 제한합니다. [검색 스레드 풀의 `rejected`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool)는 해당 실행기가 거부한 작업 수입니다. 429가 나오면 [오류 본문](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors)에서 오류 유형과 사유를 먼저 읽으세요. 차단기 오류라면 어떤 차단기가 얼마를 예상했고 한도가 얼마였는지 확인합니다.

두 회차 모두 새 단일 노드에서 primary shard 하나에 replica 없이 합성 문서 네 건을 넣었습니다. A와 B가 두 건씩입니다. 요청 캐시와 부분 결과를 끄고 같은 팀별 집계를 세 번 실행했습니다. 요청 차단기 한도만 기본값과 같은 60%, 1바이트, 설정 해제 순으로 바꿨습니다. 1바이트는 이 격리 시험에서만 쓴 값입니다.

| 요청 차단기 한도 | 집계 응답 | 누계 (요청 차단 / 검색 풀 거부) |
| --- | --- | --- |
| 60% | 200, A·B 각 2건 | 0 / 0 |
| 1바이트 | 429, 집계 실패 | 1 / 0 |
| 설정 해제 | 200, A·B 각 2건 | 1 / 0 |

[1회차](https://github.com/Munsik/engineering-notes/blob/a2da21094b0cb4f5aaeb6ee903213b47c854cd11/labs/operations/breaker-check/raw/run1.jsonl)와 [2회차](https://github.com/Munsik/engineering-notes/blob/a2da21094b0cb4f5aaeb6ee903213b47c854cd11/labs/operations/breaker-check/raw/run2.jsonl) 모두 요청과 응답을 31쌍씩 기록했습니다. 두 팀의 건수는 집계 결과입니다. 요청에서 `size: 0`으로 지정해 문서 목록은 받지 않았습니다. 집계 전 두 누계는 모두 0이었고 각 집계 직후의 값은 표와 같았습니다.

두 회차 모두 429 응답의 `root_cause`에서 오류 유형은 `circuit_breaking_exception`이었고 사유는 `[request]`로 시작했습니다. 요청 차단기가 예상한 6,144바이트가 1바이트 한도를 넘었습니다. 설정을 해제한 뒤에는 차단 누계가 1에 머물렀으므로 새 차단은 0건입니다. 검색 풀 거부도 내내 0건이었습니다.

여기서는 검색 대기열을 늘릴 근거가 없습니다. 반대로 오류가 검색 풀 거부를 가리키고 같은 구간에 해당 풀의 거부 횟수가 늘었다면 대기열과 처리량도 조사하세요. 이 시험으로 운영 환경의 heap 부족이나 사용자 지연을 판단할 수는 없습니다.

[핵심 판단](#key-takeaway)

## 점검표

아래 주기는 운영 예시입니다. 사용자가 요청 실패를 겪고 있다면 정기 점검을 기다리지 말고 [장애 대응 절차](../10-incident-runbook/)를 시작하세요.

### 매일

```console
GET _cat/nodes?format=json&h=name,node.role,heap.percent,cpu,uptime&s=name
GET _cat/thread_pool/search,write?v&format=json&h=node_name,name,active,queue,rejected,completed&s=node_name
GET _cat/allocation?format=json&h=node,shards,disk.percent,disk.avail&bytes=b
GET _nodes/stats/jvm,breaker,thread_pool?filter_path=nodes.*.name,nodes.*.jvm.uptime_in_millis,nodes.*.jvm.mem.heap_used_percent,nodes.*.jvm.mem.pools.old,nodes.*.jvm.gc.collectors,nodes.*.breakers.*.tripped,nodes.*.thread_pool.*.rejected
```

- [노드 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes)을 예정된 구성과 대조하고 CPU가 높은 시각에 대기 작업과 지연도 늘었는지 봅니다. 가동 시간이 짧아졌다면 [재시작 기록](../03-node-failure-triage/)부터 확인하세요.
- [거부 원인](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)을 찾을 때는 같은 노드와 풀의 누계에서 직전 값을 빼고 완료 작업 증가량과 함께 봅니다. 재시작 전후는 나눠 보세요. 위 CAT 예시는 `search`와 `write`만 조회합니다. 대량 쓰기의 조정 작업을 맡는 풀은 [9.0까지 `write`, 9.1부터 `write_coordination`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings)입니다. 자동 수집에는 [노드 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats)를 사용하고, 완료 작업 수도 필요하면 필터에 `completed`를 포함하세요.
- [노드별 디스크](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation)의 사용률과 남은 바이트를 함께 봅니다. [기본 경계](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)는 low 85%에서 할당 제한, high 90%에서 shard 이동 시도, flood stage 95%에서 해당 노드에 shard가 있는 index의 쓰기 차단입니다. 새 index의 primary shard는 low 제한의 예외입니다.
- [필요한 여유 공간 상한](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)은 일반 노드에서 순서대로 200GB, 150GB, 100GB가 기본입니다. 비율 기준에만 적용되며 해당 경계값을 직접 지정하면 그 상한의 기본값이 사라집니다. 전용 frozen 노드의 flood stage 상한 기본값은 20GB입니다. [디스크 대응](../04-disk-full/) 전에 실제 설정을 확인하세요.

### 매주

```console
GET _cluster/stats?filter_path=indices.count,indices.shards.total,nodes.count
GET _cat/shards?format=json&h=index,shard,prirep,store,docs&s=store:desc&bytes=b
GET _slm/stats
GET */_ilm/explain?only_errors=true
```

위 필터로는 노드별 통계 수집 실패가 보이지 않습니다. 어느 노드가 응답했는지 확인하세요. 한 노드가 여러 역할을 맡을 수 있어 역할별 수를 더하면 중복될 수 있습니다. shard 생성 여력을 계산할 때는 미할당 복사본도 따로 세세요.

| 점검 대상 | 다음 판단 |
| --- | --- |
| [클러스터 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-stats)와 [개별 shard](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards) | [크기 지침](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)은 shard당 10~50GB와 문서 2억 건 미만입니다. 마스터 후보별 heap 1GB당 index 3,000개 미만도 계획용 기준입니다. 실제 데이터로 검색과 복구 시간을 확인합니다. |
| [shard 생성 한도](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) | 일반 shard는 frozen 전용이 아닌 데이터 노드 수에 1,000을 곱하고 frozen은 해당 노드 수에 3,000을 곱하는 것이 기본입니다. 데이터 노드가 없으면 일반 shard 한도가, frozen 데이터 노드가 없으면 frozen shard 한도가 적용되지 않습니다. 열린 index의 미할당 복사본까지 포함합니다. 노드 한 대에 배치할 수 있는 최대치로 쓰지 마세요. |
| [index 수명 주기 관리(ILM)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle) | 오류가 난 관리 대상만 조회합니다. 결과가 비었을 때는 대상에 정책이 붙어 있는지도 확인합니다. |
| [스냅샷 수명 주기 관리(SLM)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-slm-get-stats) | 정책별 생성 실패와 보관 작업 실패를 나눕니다. 마지막으로 복원할 수 있는 데이터가 [허용 손실 범위](../08-recoverability/) 안에 있는지도 확인합니다. |

### 매월

- 디스크 증가량으로 다음 경계에 닿을 시점을 추정하고 사용 중인 버전의 [알려진 문제](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)를 확인합니다. 복원 연습에서는 원본 문서와 복원본을 대조합니다.
- [인증서 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates)에는 사용하지 않는 저장소 항목도 나올 수 있습니다. 실제 연결의 인증서와 만료일을 대조하고 [교체 후](https://www.elastic.co/docs/deploy-manage/security/updating-certificates) 노드 간 연결과 클라이언트 연결을 새로 맺어 봅니다. 기존 연결이 유지되면 오류를 놓칠 수 있습니다.
- [라이선스 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get)에서 상태와 만료일이 있는지 확인합니다. 시작 직후 404라면 새 클러스터 상태가 만들어지는 중일 수 있으니 잠시 뒤 다시 조회합니다.

## 모니터링 도구

[Hosted와 Serverless의 지원 리전](https://www.elastic.co/docs/deploy-manage/monitor/autoops/ec-autoops-regions)에서는 AutoOps가 자동으로 켜집니다. Hosted의 AWS와 GCP 서울 지원 여부와 [Cloud Connect의 지표 저장 위치](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-metrics-storage-locations)는 별개입니다. 확인일 기준 Hosted는 두 곳 모두 서울을 지원하지만 Cloud Connect의 AWS 저장 위치에는 도쿄와 싱가포르가 있고 서울은 없습니다.

[자체 운영, ECE, ECK용 AutoOps](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-as-cloud-connected)는 모든 자체 운영 라이선스에서 추가 이용료 없이 사용할 수 있습니다. [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect)를 연결하기 전에 전송할 지표와 저장 위치, 인프라와 전송 비용을 확인하세요. 외부 전송이 제한된다면 [Stack Monitoring](https://www.elastic.co/docs/deploy-manage/monitor/stack-monitoring)으로 별도 클러스터에 지표를 모으는 방안을 검토합니다. [자체 운영 구독표](https://www.elastic.co/subscriptions)에서 단일 스택 모니터링은 Basic에 포함되지만 여러 스택을 함께 모니터링하는 Multi-stack monitoring은 Platinum과 Enterprise에 표시됩니다.

[운영 환경 모니터링 문서](https://www.elastic.co/docs/deploy-manage/monitor/stack-monitoring/es-self-monitoring-prod)에는 Gold 이상이라는 설명도 있습니다. 자체 관리형 Gold와 Platinum은 신규 판매가 종료됐습니다. 기존 계약이라면 적용 기간과 지원 범위를 확인하세요.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**heap 사용률이 한 번 높았다는 사실만으로는 당직자를 호출할 근거가 부족합니다.**

먼저 사용자의 요청이 실패하는지 확인하세요. 실패하고 있다면 다음 GC를 기다리지 말고 즉시 장애 대응을 시작하세요. 사용자 영향이 없다면 최근 여러 차례 GC 직후의 heap 사용률과 상태 보고서를 대조합니다. 사용률이 계속 높고 서비스 지연도 늘어난 노드부터 조사하세요.

429 응답이 나오면 오류 유형과 사유를 읽고, 같은 노드에서 해당 시간대에 차단기 작동 횟수와 스레드 풀 거부 횟수가 각각 얼마나 늘었는지 확인하세요.

</aside>

| 관찰한 상황 | 다음 조치 |
| --- | --- |
| 짧게 급등했다가 회복 | 회복한 값을 기록하고 다음 GC 직후와 비교 |
| 429가 늘었지만 검색 풀 거부는 0건 | 오류에 차단기 이름이 있다면 한도를 확인하고 같은 구간의 차단 횟수 증가분과 대조 |
| green으로 돌아왔는데도 사용자가 누락을 보고함 | 같은 조건으로 다시 검색하고 원본 ID와 대조 |
