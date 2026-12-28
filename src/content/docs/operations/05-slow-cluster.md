---
title: "Elasticsearch 검색과 적재가 느릴 때 병목 진단 순서"
description: "검색이나 적재가 느려진 시각에 어느 노드의 대기열이 늘었는지 확인합니다. 거부 횟수의 변화와 실행 중인 작업을 대조하고 서버 처리 시간과 사용자 대기 시간을 구분합니다."
related:
  - operations/06-expensive-queries
  - data/04-shards-and-bulk
  - search/03-esql
sidebar:
  label: 05. 성능 저하
  order: 5
tags: [performance, incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

dashboard가 느려졌는데 클러스터 평균 CPU는 낮고 점검할 때는 검색 대기열도 비어 있습니다. 방금 끝난 요청이 오래 기다렸는지, 특정 노드에서만 거부됐는지 어떻게 확인할까요?

:::note[기준과 전제]
2026년 12월 28일에 자체 운영 Elasticsearch 9.x 문서와 기존 기록을 대조했습니다. 12월 20일의 [조회 명령 여덟 개](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/slow-cluster.console)는 [9.6.0 Basic 격리 실험](https://github.com/Munsik/engineering-notes/tree/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst)에서 예열과 부하 시험 전에 실행했습니다. 실험 노드는 보안을 껐으므로 운영 계정의 권한까지 확인한 결과는 아닙니다. 정식 기능과 미리 보기 기능은 아래에서 구분합니다.
:::

[핵심 판단](#key-takeaway)

## 범위부터 구분한다

느린 패널에서 [Inspect](https://www.elastic.co/docs/explore-analyze/dashboards/using)를 열어 대상 index, 시간 범위와 요청을 기록합니다. 같은 조건에서 검색 자체가 느리면 [검색과 적재 부하](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance)를 살핍니다. 검색이 빨라도 화면이 늦게 뜨면 [Kibana의 트래픽과 응답 처리](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-traffic-scaling-considerations)도 확인하세요. 검색 응답의 [`took`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)은 조정 노드가 요청을 받은 뒤 응답을 보낼 준비가 될 때까지의 시간입니다. 검색 풀 대기는 포함하지만 응답 직렬화와 클라이언트까지의 전송은 빠집니다. 따라서 왕복 시간에서 `took`을 빼도 네트워크 지연만 따로 구할 수는 없습니다.

```mermaid
flowchart TD
    A["같은 시간대의 노드별 CPU와 대기열"] --> B{"어디에 부하가 몰렸나?"}
    B -->|전체| C["공통 요청과 처리량 변화 확인"]
    B -->|일부| D["shard 배치와 노드별 작업 비교"]
    B -->|관측되지 않음| E["거부 누계의 변화와 요청 기록 대조"]
    E --> F["클라이언트 시간과 서버 시간 비교"]
```

```console
GET _cat/nodes?format=json&s=cpu:desc&h=name,node.role,cpu,heap.percent,available_processors
GET _cat/thread_pool/search,write,write_coordination?format=json&h=node_name,name,active,queue,rejected,completed
GET _cluster/pending_tasks
```

[노드 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes)의 `available_processors`는 JVM에 보이는 논리 프로세서 수입니다. [CPU 진단 지침](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage)에서 이 열은 9.3부터 지원합니다. 이전 버전에서는 이 열을 빼세요. 9.0에서는 두 번째 요청에서 `write_coordination`도 빼세요. 여기서 `cpu`는 최근 시스템 CPU 사용률입니다. CPU가 95%를 장시간 넘으면 조사하라는 권고가 있지만, 그 아래에서도 대기와 사용자 지연이 함께 늘면 해당 노드를 살핍니다.

## CPU가 높을 때

[`GET _nodes/hot_threads?threads=5`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads)로 CPU를 많이 쓴 스레드의 호출 경로를 확인합니다. 기본 측정 간격은 500 ms입니다. [호출 경로](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage)에 `org.elasticsearch.search`가 보이면 검색을, `GlobalOrdinalsBuilder.build`는 전역 순번 생성을, `org.elasticsearch.ingest.Pipeline`은 적재 전 처리를 조사합니다. 같은 경로가 반복돼도 동일 작업이 멈췄다고 단정하지 마세요. 작업 ID와 경과 시간을 함께 기록하고 가비지 컬렉션(GC)이 길었다면 [heap 점검](../01-daily-checks/)을 이어갑니다.

## thread pool과 거부

[스레드 풀](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool)에서 `active`와 `queue`는 조회 시점의 실행·대기 작업 수입니다. [누적값](https://www.elastic.co/docs/troubleshoot/elasticsearch/task-queue-backlog)인 `rejected`와 `completed`는 노드 시작 이후 거부·완료한 작업 수입니다. 같은 노드와 풀에서 구간 종료 값과 시작 값의 차이를 구하세요. 재시작 전후는 나눠 봅니다. 거부가 늘어도 [HTTP 429](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)의 오류 유형을 확인하세요. 메모리 차단기도 429를 반환할 수 있습니다.

[스레드 풀의 기본 크기](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings)는 [노드 정보](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info)의 할당 프로세서 수 `P`로 계산합니다. [이전 9.6.0 평가판 노드 두 대](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts)에서는 모두 `P=2`였습니다. 아래 표의 실측값은 두 노드에서 같았습니다.

| 풀 | 기본 스레드 수와 대기열 크기 | 실측 스레드 / 대기열 |
| --- | --- | --- |
| `search` | ⌊3P/2⌋ + 1개, 9.x 대기열은 스레드 수 × 1,000 | 4개 / 4,000칸 |
| `write` | P개, 9.1까지 10,000칸, 이후 10,000과 750P 중 큰 값 | 2개 / 10,000칸 |
| `write_coordination` | P개, 10,000칸. 9.1부터 대량 요청 조정에 사용하며 9.0에서는 `write`가 담당 | 2개 / 10,000칸 |

대기열이 길게 유지되면 오래 걸리는 작업을 찾습니다. 짧은 급등이 반복되면 호출을 나눠 보내고 성공한 요청의 지연과 거부율이 함께 낮아지는지 봅니다. 큐를 늘리기 전에 같은 부하로 시험하세요.

<span id="대기열이-비어도-거부된-검색"></span>

### 대기열이 비었던 두 시점 사이의 검색 거부

12월 20일의 별도 시험에서는 매회 새 9.6.0 Basic 노드에서 검색 스레드를 한 개, 대기열을 네 칸으로 제한했습니다. primary shard 하나에 합성 문서 3만 건을 넣고 요청 캐시를 끈 채 같은 합계 집계로 다섯 번 예열했습니다. 열 건씩 순차, 동시, 다시 순차로 보냈습니다. 각 구간 직전과 직후에 조회한 대기 작업 수는 모두 0이었습니다.

| 구간 | 429 / 전체 요청 | 검색 풀 거부 누계 (전 → 후) |
| --- | --- | --- |
| 처음 순차 | 0/10 | 0 → 0 |
| 동시 | 6/10 | 0 → 6 |
| 다시 순차 | 0/10 | 6 → 6 |

[1회차](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/raw/run1.jsonl)와 [2회차](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/raw/run2.jsonl)의 결과가 같았습니다. 표는 한 회차 기준입니다. 회차별 기록 54행 중 세 구간에서 보낸 검색 30건만 셌습니다. 나머지 24행은 준비와 점검, 예열, 구간 전후 통계와 프로파일링 요청입니다.

동시 구간에서 두 회차 모두 `query` 단계 다섯 건과 `fetch` 단계 한 건이 거부됐습니다. 이때 검색 풀 거부 누계가 6건 늘었습니다. 다시 순차로 보낸 구간에서는 누계가 6에 머물러 새 거부는 0건이었습니다.

거부 순간의 단서는 429 응답에 남았습니다. 회차마다 여섯 건 모두 `error.type`은 `search_phase_execution_exception`이었고 `error.caused_by.type`은 `es_rejected_execution_exception`이었습니다. 내부 사유를 보면 검색 스레드 한 개가 작업 중이었고 대기열 네 칸이 모두 찼습니다. 두 회차 모두 `fetch`에서 거부된 응답은 `error.root_cause` 배열이 비어 있어 이 배열만 읽으면 원인을 놓칩니다.

두 회차 모두 동시 구간에서 `completed`는 32에서 41로 늘었습니다. 검색 풀에서 끝낸 작업은 아홉 건인데 HTTP 요청은 네 건만 성공했습니다. 하나의 검색도 여러 작업으로 나뉠 수 있고, `query`를 마쳐도 `fetch`가 거부되면 요청은 실패합니다. 성공 건수는 응답에서 세세요.

구간 앞뒤의 두 표본만으로 그사이에 기다린 작업이 없었다고 단정할 수 없습니다. 개별 요청의 대기 시간도 알 수 없습니다.

위 표에는 합성 문서를 검색한 시험 요청만 들어 있습니다. 실제 고객의 운영 트래픽은 관찰하지 않았으므로 그 환경에서 몇 건이 거부됐는지는 알 수 없습니다. 운영 환경의 동시 요청 한도를 이 표로 정하지 마세요.

[핵심 판단](#key-takeaway)

## 오래 걸리는 작업 찾기

```console
GET _tasks?detailed=true&group_by=none&actions=indices:data/read/search*,indices:data/read/esql*
GET _tasks?detailed=true&group_by=none&actions=indices:*write*
```

[작업 목록 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list)는 실험 단계입니다. [실행 중인 query 조회](https://www.elastic.co/docs/reference/query-languages/query-task-management)에는 클러스터 `monitor` 권한이 필요합니다. 첫 요청은 일반 검색과 ES|QL을 골라 봅니다. EQL과 SQL 등은 별도 필터를 추가하세요. `running_time_in_nanos`는 작업 시작 후 경과한 나노초입니다. CPU 사용 시간과 구분하세요. `description`과 호출자가 남긴 `X-Opaque-Id`가 있으면 대상과 출처를 대조합니다. 하위 작업도 있어 작업 수를 사용자 요청 수로 해석할 수 없습니다. 짧은 작업은 조회 사이에 끝날 수 있습니다. 취소 전에는 [업무 영향](../06-expensive-queries/)을 먼저 확인하세요.

## cluster 작업이 쌓일 때

[`GET _cluster/pending_tasks`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-pending-tasks)는 클러스터 상태 변경을 보여 줍니다. 검색 대기열과 따로 봅니다. [밀린 작업](https://www.elastic.co/docs/troubleshoot/elasticsearch/task-queue-backlog)에 `put-mapping`이 반복되면 신규 필드 증가를, `shard-started`가 많으면 복구 진행을 확인합니다. index 수명 주기 관리(ILM) 작업은 [기본 점검 간격 10분](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-lifecycle-management-settings)과 실제 설정을 비교합니다. 이름만으로 원인을 확정하지 않습니다.

## 일부 노드만 느릴 때: 쏠림

[쏠림 진단](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)에서는 같은 계층에서 CPU, heap, 디스크 사용률이 반복해서 튀거나 오래 높은 노드를 찾습니다. 문서에 나온 30초는 예시입니다. [할당 현황](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation)과 쓰기 대기열을 나란히 보고 [쓰기 집중](../../data/04-shards-and-bulk/)이 있는지 확인합니다. [index별 노드당 shard 상한](https://www.elastic.co/docs/reference/elasticsearch/index-settings/total-shards-per-node)을 정하기 전에 노드가 빠져도 남은 자리에 모든 복사본이 들어갈지 계산하세요.

## 느린 요청을 기록해 두기

| 확인할 것 | 도구와 범위 |
| --- | --- |
| shard별 query·fetch 시간, 문서별 색인 시간 | [Slow log](https://www.elastic.co/docs/reference/elasticsearch/index-settings/slow-log)는 정식 기능입니다. index별 임계값 기본값은 `-1`로 기록이 꺼져 있습니다. |
| Elasticsearch에서 본 query 전체 시간 | [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs)은 Stack 9.4에서 미리 보기로 도입돼 9.6부터 정식입니다. Serverless는 지원하지 않고 ECE는 4.2 이상이 필요합니다. 과부하 때 일부 기록이 누락될 수 있습니다. |
| 검색 도중의 스레드 상태 | [Search task watchdog](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings)은 9.4부터 정식이며 기본은 꺼져 있습니다. 데이터 노드와 조정 노드의 기준은 각각 3초입니다. 조정 노드에서는 미완료 shard 하위 요청이 없어야 기록합니다. |
| 지금 실행 중인 query | [Kibana Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity)는 Stack 9.4부터 미리 보기입니다. 조회에는 클러스터 monitor와 해당 기능의 읽기 권한이 필요합니다. |

**query 로그의 `-1`은 어떻게 읽어야 할까요?** 검토 당시 [공식 문서](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs)는 `elasticsearch.querylog.threshold`의 기본값을 0으로 설명했습니다. 9.6.0 Basic의 [첫 번째](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/settings/run1.jsonl)와 [두 번째](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/settings/run2.jsonl) 설정 시험에서 조회한 기본값은 모두 `-1`이었습니다. 해당 버전의 [기본값 선언](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/common/logging/activity/QueryLogger.java)과 [실행 시간 비교](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/common/logging/activity/ActivityLogger.java)를 보면 query 로깅을 켰을 때 0과 음수는 모두 실행 시간으로 걸러내지 않습니다. 로깅 자체는 기본적으로 꺼져 있습니다.

설정 시험은 앞의 부하 시험과 다른 노드 두 대에서 각각 요청 19건으로 진행했습니다. 두 회차 모두 query 로깅을 켜고 임계값을 2초로 설정한 뒤 재정의를 지우자 로깅은 다시 꺼지고 임계값도 `-1`로 돌아왔습니다. 반면 shard별 느린 검색 로그에서 `-1`은 해당 수준의 기록을 끕니다.

이 시험은 설정 반영을 확인했습니다. 실제 로그 전달이나 누락률은 측정하지 않았습니다. query 본문과 사용자 정보가 기록될 수 있으므로 접근 범위와 보관 기간을 먼저 정하고 조사가 끝나면 원래 설정으로 돌리세요.

검색 하나를 더 자세히 보려면 [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile)나 [Kibana Search Profiler](https://www.elastic.co/docs/explore-analyze/query-filter/tools/search-profiler)를 사용합니다. [자체 운영 구독표](https://www.elastic.co/subscriptions)의 Query profiler는 Basic에 포함됩니다. 프로파일링은 실행 비용을 늘리고 네트워크, 대기열, 조정 노드의 결과 병합 시간은 측정하지 않습니다. 재현 환경에서 병목 구간을 찾는 데 쓰세요.

## 클러스터는 정상인데 클라이언트만 느릴 때

[검색 본문의 timeout](https://www.elastic.co/docs/solutions/search/the-search-api)은 shard마다 query 단계가 시작될 때부터 적용됩니다. 전체 요청의 마감 시각을 보장하지 않습니다. 부분 응답을 받으면 `timed_out`과 실패한 shard 수를 확인합니다. HTTP 연결이 닫히면 Elasticsearch가 검색을 취소합니다. 클라이언트가 대기를 중단했을 때 실제로 연결을 닫는지, 첫 작업이 남았는지 재시도 전에 확인하세요.

한동안 사용하지 않은 연결을 재사용할 때만 실패하면 새 연결과 비교합니다. 중간 장비의 유휴 제한과 탐사 패킷이 타이머를 초기화하는지 확인합니다. [Linux 기본값](https://docs.kernel.org/networking/ip-sysctl.html)은 TCP keepalive를 켜고 별도로 덮어쓰지 않았을 때 첫 탐사까지 7,200초입니다. [Elasticsearch HTTP 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings)에서 `http.tcp.keep_idle`과 `http.tcp.keep_interval`은 각각 첫 탐사까지의 대기와 이후 간격입니다. Linux와 macOS에서 명시하는 값은 각각 최대 300초입니다. 장비가 탐사를 무시한다면 클라이언트 연결 풀에서 유휴 제한 전에 연결을 교체하는 방법을 시험하세요.

## 동시 요청 수에 따른 거부율과 응답 시간

[2026년 12월 18일 시험](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks)은 열 건씩 보낸 앞의 시험과 구성이 다릅니다. [기존 실행기](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/load.py)는 2 vCPU를 공유하는 [9.6.0 노드 세 대](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/cluster.py) 중 n2에 primary shard 하나를 뒀습니다. 검색 스레드는 한 개, 대기열은 네 칸입니다. 같은 합성 문서 3만 건과 스크립트 집계로 요청 캐시를 끄고 다섯 번 예열했습니다.

같은 클러스터에서 클라이언트 수를 1개, 10개, 1개, 10개 순으로 바꿨습니다. 각 구간에서 6초 동안 요청을 보냈고, 클라이언트마다 응답을 받은 뒤 40 ms를 기다렸다가 다시 요청했습니다. 네 구간에서 모두 1,513건을 보냈습니다.

| 클라이언트와 회차 | HTTP 429 / 전체 요청 | 성공 건수와 왕복 시간 p95 |
| --- | --- | --- |
| 1개, 1회차 | 0 / 82 | 82건, 33.50 ms |
| 10개, 1회차 | 347 / 661 | 314건, 113.04 ms |
| 1개, 2회차 | 0 / 83 | 83건, 32.92 ms |
| 10개, 2회차 | 360 / 687 | 327건, 103.54 ms |

[요청별 기록](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/load.json)에서 429 건수를 전체 요청 수로 나누면 클라이언트가 열 개일 때 각각 52.50%와 52.40%였습니다. 두 구간 모두 검색 풀 거부 누계의 증가량과 429 건수가 같았습니다. 이때의 오류 본문은 남아 있지 않아 개별 요청의 거부 사유나 단계를 확인할 수 없습니다.

성공한 요청의 p95는 HTTP 200의 왕복 시간을 짧은 순으로 정렬하고 성공 건수의 95%를 올림한 순번에서 읽었습니다. 클라이언트가 열 개일 때는 314건 중 299번째와 327건 중 311번째가 각각 p95였습니다. 두 회차의 p95 차이는 클라이언트가 열 개일 때 9.50 ms, 한 개일 때 0.58 ms였습니다. 절반 넘는 시도가 거부된 구간에서 성공한 요청의 지연만으로 사용자 경험을 판단할 수 없습니다.

| 클라이언트와 회차 | n2 프로세스 CPU | GC 누적 시간 증가분 |
| --- | --- | --- |
| 1개, 1회차 | 32.37% | 16 ms |
| 10개, 1회차 | 102.02% | 0 ms |
| 1개, 2회차 | 33.04% | 13 ms |
| 10개, 2회차 | 102.82% | 9 ms |

CPU는 n2의 프로세스 CPU 시간 증가분을 관측 시간으로 나눈 값입니다. 남은 요청이 끝나기를 기다린 시간도 포함하며 한 코어가 100%입니다. GC는 같은 구간의 수집기별 누적 시간 증가분을 합했습니다. 열 개의 클라이언트를 사용한 두 구간 모두 진행 중에 대기열 네 칸이 찬 시점이 있었고, GC 시간 증가분은 한 개일 때보다 작았습니다.

이 경우에는 동시 요청 수를 줄여 같은 작업을 다시 비교해 볼 수 있습니다. 거부율과 성공한 요청의 지연이 함께 줄었는지, 필요한 처리량을 유지했는지 확인하세요. 한 클러스터에서 고정 순서로 관측한 네 구간만으로 기본 설정의 처리 용량이나 개선 폭을 예측할 수 없습니다.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**지연이 발생한 시각에 한 노드의 대기열만 급증했다면 그 노드부터 조사하세요.**

지금 대기열이 비어 있어도 그사이에 작업이 밀렸을 수 있습니다. 같은 노드와 풀에서 거부 누계가 얼마나 늘었는지 보고 429 응답의 내부 사유와 대조하세요. 재시작 전후의 누계는 따로 봅니다. 대기열이 찼다면 그 시간대의 작업과 CPU를 많이 쓴 스레드를 확인하세요.

서버 처리 시간은 짧은데 화면이 늦게 뜬다면 느린 패널의 Inspect에서 시작하세요. 해당 요청의 서버 처리 시간과 클라이언트 왕복 시간, 패널별 응답 시간을 비교한 뒤 대기열을 바꿀 근거가 있는지 판단하세요.

</aside>

| 관찰한 상황 | 다음 확인 |
| --- | --- |
| 대기열이 비었지만 거부 누계가 늘어남 | 오류 유형과 요청이 몰린 시각 |
| 일부 노드만 바쁨 | 노드별 shard 배치와 작업량 |
| 서버 시간은 짧지만 사용자는 오래 기다림 | 클라이언트 측 시간, 연결 재사용과 패널별 요청 |
