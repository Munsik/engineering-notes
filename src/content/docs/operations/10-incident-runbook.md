---
title: "Elasticsearch 장애 대응 첫 30분의 점검과 복구 순서"
description: "서비스 영향을 확인하고 복구와 기록을 분담합니다. 급하면 먼저 피해를 줄이고, 조치 뒤 같은 검색으로 실패한 shard와 원본 시스템의 업무 ID를 대조합니다."
related:
  - operations/02-red-yellow
  - operations/05-slow-cluster
  - operations/09-offline-diagnostics
sidebar:
  label: 10. 첫 30분
  order: 10
tags: [incidents, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

검색 요청이 밀리자 팀에서 재시작을 제안했습니다. 지금 재시작하면 어떤 단서가 사라질까요? 서비스 영향이 커서 기다릴 수 없다면 한 사람은 복구를 맡고 다른 사람은 남길 수 있는 기록부터 확보합니다.

:::note[기준과 전제]
- Linux에 직접 설치한 Elasticsearch 9.x를 기준으로 2026년 12월 28일에 문서를 재검토했습니다. [콘솔 요청 12건](https://github.com/Munsik/engineering-notes/blob/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-first-30min.console)과 검색 결과는 [12월 20일의 9.6.0 Basic 시험](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence)에서 확인했습니다. 매회 새 격리 노드에서 보안을 끄고 실행했으므로 실제 계정 복구와 Hosted 권한은 검증하지 않았습니다.
- 아래 시간은 대응 순서의 예시입니다. 복구가 급하면 다음 시간대까지 기다리지 마세요. [Task management API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list)는 실험 단계로 응답 형식이 바뀔 수 있습니다.
:::

[핵심 판단](#key-takeaway)

## 시간 순서

```mermaid
flowchart TD
    A["서비스 영향과 시작 시각 확인"] --> B{"완화가 급한가?"}
    B -->|예| C["먼저 피해를 줄이고 놓친 기록 표시"]
    B -->|아니요| D["요청과 노드 상태 보존 후 조치"]
    C --> E["안전한 재조회나 동등한 요청으로 ID 대조"]
    D --> E
```

## 0에서 5분 동안 영향 확인

대응 책임자는 복구와 기록을 나눠 맡기고 서비스 담당자에게 영향 범위와 다음 공유 시각을 알립니다. 혼자 대응할 때는 가능하면 실패한 요청의 시각과 응답을 먼저 남기세요. 기다릴수록 피해가 커진다면 완화를 먼저 시작하고 놓친 기록과 시간대를 적습니다.

| 확인할 내용 | 기록할 근거 |
| --- | --- |
| 검색과 적재 중 어디가 막혔나 | 실제 검색 응답, [소스별 마지막 수신 시각](../../ingest/06-flow-dashboard/), 수집기 대기량 |
| 일부 사용자만 겪는가 | 사용자별 오류, 대상 index, Kibana와 애플리케이션의 차이 |
| 언제 시작됐나 | 첫 실패 시각, 알림 시각, 직전 배포와 설정 변경 시각 |

아래는 [상태 지표](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)와 [노드별 가동 시간](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes)을 확인하는 요청입니다. `verbose=false`는 비용이 큰 원인 분석을 생략합니다. 기록에는 같은 시간대를 쓰고 관측과 조치를 구분합니다.

```console
GET _health_report?verbose=false
GET _cat/health?v
GET _cat/nodes?v&h=name,node.role,master,heap.percent,cpu,disk.used_percent,uptime&s=name
```

## 5에서 10분 동안 재시작 전 상태 보존

노드를 재시작하면 그때 실행 중이던 작업이나 스레드의 상태를 같은 조건으로 다시 볼 수 없습니다. 대상 index와 요청 조건, 시각, HTTP 코드, `timed_out`, `_shards`와 응답 본문을 접근이 제한된 곳에 보관하세요. 재실행에 부담이 있으면 원래 응답을 이용합니다. 여유가 있을 때 아래에서 필요한 요청만 고르세요.

```console
GET _health_report
GET _nodes/hot_threads?threads=10
GET _tasks?detailed=true&human=true&group_by=parents
GET _cat/thread_pool?v&h=node_name,name,active,queue,rejected
GET _cluster/pending_tasks
GET _cluster/allocation/explain
GET _nodes/stats/jvm,breaker,indexing_pressure?human
GET _cluster/settings?flat_settings=true
```

- [실행 중인 작업](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list)과 [클러스터 상태 변경 대기열](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-pending-tasks)은 목적이 다릅니다. 같은 작업이 양쪽에 보일 수 있으므로 건수를 단순히 더하지 마세요. [Hot threads](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads)는 짧은 구간의 표본입니다. [스레드 하나만으로 특정 요청을 지목할 수는 없습니다](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage).
- [수집 시험](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence)은 상태별로 같은 GET 12건을 실행했습니다. 설정 조회를 앞뒤에 한 번씩 포함했습니다. 녹색일 때는 두 회차 모두 11건이 200이었고, shard를 지정하지 않은 [할당 설명](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain)만 미할당 shard가 없어 400이었습니다. replica 하나가 미할당 상태가 되자 두 회차 모두 12건이 200이었습니다. [수집 결과를 읽는 순서](../09-offline-diagnostics/#읽는-순서)에 따라 응답 본문을 확인하세요.
- 노드가 응답하지 않으면 해당 노드의 서비스 로그, GC 로그와 OS 기록을 보관합니다. 재시작 전 상태를 수집하지 못했다면 비어 있는 시간대도 적습니다.

### 녹색으로 돌아온 뒤에도 문서가 한 건인 이유

[이전 두 회차](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness)는 `size: 0`으로 일치 건수만 확인했습니다. [12월 20일 별도 검색 시험 두 회차](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence/hits)에서는 `auditread-*` 범위와 `match_all`, `track_total_hits: true`를 유지하고 `size`를 2로 바꿔 반환된 ID도 확인했습니다. 회차마다 기록한 요청과 응답 43쌍 중 이 범위를 검색한 것은 10쌍입니다. 다섯 가지 상태에서 부분 결과를 허용할 때와 허용하지 않을 때를 각각 확인했습니다. 첫 번째 index에는 ID 1을 넣었고 두 번째 index는 비어 있는 동안 primary shard의 할당을 막았습니다.

| 시점 | 부분 결과 허용 | 검색 응답과 문서 ID |
| --- | --- | --- |
| 두 번째 primary shard 미할당 | 예 | 200, 실패한 shard 1개, ID 1 |
| 같은 상태 | 아니요 | 503, 검색 실패 |
| 할당 제약을 풀고 녹색으로 복귀 | 아니요 | 200, 실패한 shard 0개, ID 1 |
| 두 번째 index에 ID 2를 처음 쓴 뒤 | 아니요 | 200, 실패한 shard 0개, ID 1과 2 |

두 회차의 검색 상태 코드와 반환된 ID, 200 응답에서 실패한 shard 수가 같았습니다. 녹색으로 돌아오자 primary shard 두 개가 모두 활성화됐지만 ID 2는 아직 쓰기 전이었습니다. 그 뒤에 ID 2를 처음 썼을 때의 상태는 201이고 표의 마지막 200은 이어서 보낸 검색의 응답입니다. 문서 손실이나 복구 시간을 측정한 시험은 아닙니다.

실제 장애라면 [부분 결과 허용 여부](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)를 확인하고 같은 시간 범위의 원본 시스템의 업무 ID와 검색 결과를 대조하세요. 대상 index나 페이지 크기 때문에 목록에 없는 ID도 있을 수 있습니다. 빠진 이유가 확인되기 전에는 쓰기를 반복하지 마세요.

[핵심 판단](#key-takeaway)

## 10에서 20분 동안 증상별로 원인 좁히기

| 증상 | 먼저 볼 글 |
| --- | --- |
| health RED, YELLOW | [02. RED와 YELLOW](../02-red-yellow/) |
| 노드 재시작 또는 429 `circuit_breaking_exception` | [03. 노드 장애](../03-node-failure-triage/) |
| 쓰기가 `index.blocks.read_only_allow_delete`로 실패 | [04. 디스크 부족](../04-disk-full/#read-only-풀기) |
| 검색, 적재가 느림, 429 `es_rejected_execution_exception` | [05. 성능 저하](../05-slow-cluster/) |
| 특정 사용자나 dashboard에서만 느림 | [06. 무거운 query](../06-expensive-queries/) |
| 노드 이탈 반복, 마스터 교체, `master_not_discovered_exception` | [07. 불안정한 클러스터](../07-unstable-cluster/) |
| 클러스터는 정상인데 수집이 끊김 | [수집 시리즈](../../ingest/), 특히 [03 무중단 수집](../../ingest/03-no-gap-ingest/)과 [05 건수 정합성](../../ingest/05-count-reconciliation/) |

노드 이탈이 반복되면 [선출된 마스터의 로그](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)에서 이탈과 재합류 시각을 대조하세요. 마스터와 노드 구성이 안정된 뒤 다른 증상을 다시 봅니다. 429는 [circuit breaker](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors)와 [실행 거부](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests) 모두에서 나올 수 있으므로 오류 유형과 사유를 확인하세요.

## 20에서 30분 동안 영향 줄이기

증상에 맞는 조치를 하나 고르세요. 담당자와 변경 전 값, 영향을 다시 확인할 시각과 원상 복구 조건을 기록합니다. 피해가 줄지 않거나 다른 서비스의 오류가 늘면 같은 조치를 반복하기 전에 원인과 범위를 다시 확인하세요.

| 상황 | 먼저 할 일 | 조치 후 확인 |
| --- | --- | --- |
| 특정 검색이 자원을 많이 씀 | 소유자와 중단 영향을 확인하고 `cancellable: true`인 대상 작업의 ID를 확인한 뒤 필요하면 [취소](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-cancel)합니다. | `cancelled: true`는 취소 요청을 받았다는 뜻입니다. 작업이 끝났는지, 요청이 다시 몰리는지 확인합니다. |
| 적재가 밀림 | [수집기](../../ingest/03-no-gap-ingest/)가 대기 중인 데이터를 얼마나 보관할 수 있는지 확인한 뒤 유입량을 조절합니다. | 가장 오래 대기한 이벤트와 재처리 건수를 확인하고 속도를 복원합니다. |
| 디스크 쓰기 차단 | [용량을 확보](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)하고 쓰기 차단 상태를 확인합니다. | replica 수를 복원해도 [삭제한 index](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-delete)의 데이터는 돌아오지 않습니다. 삭제 전 보관·복구 요건을 따로 확인합니다. |
| 노드 재시작이 필요함 | 남을 shard 복사본과 마스터 선출 가능 여부를 확인하고 [재시작 절차](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures)를 따릅니다. | 노드 재합류, 할당 복구와 서비스 응답을 확인한 뒤 다음 노드 작업을 결정합니다. |

검색을 취소하기 전에 대상 버전에서 전용 역할의 권한을 확인하세요. [query 작업 관리 안내](https://www.elastic.co/docs/reference/query-languages/query-task-management)와 [클러스터 권한 목록](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)은 `cancel_task`를 설명하고, 취소 API 참조에는 `manage`가 적혀 있습니다. 이 차이만 보고 운영 권한을 넓히지 마세요.

circuit breaker 한도를 먼저 올리거나 [데이터 디렉터리](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-settings-configuration)의 파일을 직접 지우지 마세요. [오래된 primary shard 승격과 빈 primary shard 할당](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)은 정상 복사본이 뒤늦게 합류해도 데이터를 잃을 수 있습니다. [다른 복구 경로](../02-red-yellow/#남은-복사본이-없을-때)를 먼저 검토하세요.

## 로그인이 안 될 때

[인증 확인 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-authenticate)의 401은 인증에 실패했다는 뜻입니다. 이것만으로 `.security`의 장애를 확정할 수 없습니다. 요청 대상과 인증 정보, 노드 로그, 다른 계정의 접근 여부를 확인합니다.

자체 관리형에서는 [Basic 구독](https://www.elastic.co/subscriptions)에도 파일 기반 인증이 포함됩니다. 기존 관리자 접근이 불가능해 복구가 필요하면 담당자가 승인된 [file realm 복구 절차](https://www.elastic.co/docs/troubleshoot/elasticsearch/file-based-recovery)를 따릅니다. [기본 구성](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/file-based)과 실제 설정이 같은지 먼저 확인하세요. 한 노드에서만 사용자를 만들었다면 인증서를 검증하며 그 노드에 직접 연결합니다. 복구 후 임시 접근 권한과 계정을 제거합니다.

## 지원 요청에 붙일 것

영향 범위와 시작 시각, 버전과 노드 구성, 최근 변경, 시도한 조치와 결과를 같은 시간대로 정리합니다. [진단 자료](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic)와 관련 로그 중 [반출이 허용된 범위](../09-offline-diagnostics/)만 첨부합니다. 수집하지 못한 구간은 따로 표시합니다.

## 사후 분석 양식

| 항목 | 기록할 내용 |
| --- | --- |
| 영향과 복구 기준 | 영향받은 요청과 기간, 정상 응답과 기대한 업무 데이터가 확인된 시각 |
| 타임라인 | 첫 징후, 인지, 조치, 서비스 회복, 임시 설정 복원 |
| 원인과 남은 의문 | 관측으로 확인한 원인, 다른 설명과 아직 비어 있는 기록 |
| 재발 방지 | [일상 점검](../01-daily-checks/)이나 알림에 반영할 내용, 담당자와 기한 |

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**복구가 급하면 먼저 피해를 줄이고 어떤 기록을 놓쳤는지 남기세요.** 재시작이 꼭 필요한지 따로 판단하세요. 복구를 늦추지 않고 확보할 수 있다면 실패한 요청의 시각과 응답부터 보관하고, 실행 중인 작업과 스레드 상태도 남깁니다.

조치 뒤에는 같은 검색을 안전하게 반복할 수 있을 때만 다시 보내세요. 재실행에 위험이 있다면 같은 조건으로 새로 들어온 요청의 응답을 확인하세요.

상태가 녹색으로 돌아와도 검색 결과가 온전한지는 별도로 확인해야 합니다. 실패한 shard 수를 확인하고, 같은 시간대에 원본 시스템에 기록된 ID와 검색된 ID를 대조하세요. 차이가 있으면 원인을 확인할 때까지 재적재를 보류하세요.

</aside>

조치 전과 같은 [클러스터 설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)를 반복해 임시 변경이 남았는지 확인합니다. 정상 응답을 처음 확인한 시각과 기대한 업무 데이터를 확인한 시각을 따로 기록하세요.

```console
GET _cluster/settings?flat_settings=true
```
