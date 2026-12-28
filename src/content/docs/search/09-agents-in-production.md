---
title: "Elastic Agent Builder와 Workflows 운영 권한과 실행 누락 점검"
description: "운영 사용자 권한으로 agent와 workflow를 각각 실행해 봅니다. 예약 실행은 실패 기록과 함께 예정된 시간에 실행 기록 자체가 없는 경우도 감시합니다."
related:
  - access/04-api-keys
  - search/11-agent-traces
  - detection/01-trustworthy-alerting
sidebar:
  label: 09. Agent와 Workflow 운영
  order: 9
tags: [agents, automation]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

09시 03분에 정상 신호가 도착했습니다. 09시 02분에 예약한 작업도 끝났을까요? 다시 실행하기 전에 예정 시각별로 실행 기록과 수신처의 결과를 맞춰 보세요. 관리자가 수동으로 시험할 때와 예약 작업이 돌 때 쓰는 권한도 다를 수 있습니다.

:::note[기준]
- Elastic Stack에서 [Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/elastic-agent-builder)는 9.3부터, [Workflows](https://www.elastic.co/docs/explore-analyze/workflows)는 9.4부터 정식 지원합니다. 공식 문서 확인일은 2026년 12월 25일입니다.
- 기존 실험은 Elastic Cloud Hosted 9.5.5에서 Kibana API로 진행했습니다. 9.6부터 지원하는 workflow `settings.run_as`는 로컬 9.6.0에서 별도로 검증했습니다.
- 실험 정의와 결과는 [`labs/search/agents-in-production/`](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/search/agents-in-production)에 있습니다. agent와 index search tool 실험은 [07](../07-context-assembly/#agent가-검색을-tool로-쓸-때)과 같은 것을 씁니다.

아래 두 구독표에서 Elastic Workflows와 Elastic Inference Service(EIS)는 Enterprise, 문서 수준 보안(DLS)은 Platinum과 Enterprise에 포함됩니다. 자체 관리형 Platinum은 기존 고객에게만 제공됩니다. 구독과 별도로 실행 계정의 권한을 확인하세요. 뒤의 Basic 실험은 합성 문서 조회만 다룹니다. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-25)
:::

[핵심 판단](#key-takeaway)

<span id="누구의-권한으로-실행되는가"></span>

## 실행 주체와 적용 권한

먼저 `settings.run_as` 지정 여부를 확인하세요. 아래 표에서 워크플로 행은 서비스 계정을 지정하지 않았을 때의 기본값입니다.

| 실행 | 권한 주체 | 근거 |
| --- | --- | --- |
| agent와의 대화, agent의 tool 호출 | 대화하는 사용자나 API key | [Agent Builder permissions](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions), 07 실측 |
| workflow 수동 실행(UI, API) | 실행한 사용자 | [Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization) |
| workflow scheduled 실행 | 마지막으로 workflow를 저장한 사용자 | 같은 문서 |
| alert, detection rule이 부르는 workflow | 마지막으로 rule을 저장한 사용자 | 같은 문서 |
| event 기반 실행 | 그 event를 만든 사용자 | 같은 문서 |

[07](../07-context-assembly/#agent가-검색을-tool로-쓸-때)에서 같은 검색 도구를 관리자로 호출하면 근거 문서를 찾았지만 DLS를 적용한 API 키로는 찾지 못했습니다. 이 검색에는 대상 스페이스의 `feature_agentBuilder.read`와 대상 index의 `read`를 부여합니다. 검색 도구가 index mapping을 조회하면 `view_index_metadata`도 필요합니다. Elasticsearch Inference API를 호출하면 `monitor_inference`, Kibana 커넥터를 쓰면 `feature_actions.read`도 필요합니다.

**서비스 계정을 지정하지 않았다면** 전용 운영 계정으로 예약 워크플로를 저장하세요. Workflows 화면의 **Created By** 필터는 마지막으로 저장한 사용자를 가리킵니다. 최초 작성자와 다를 수 있습니다. 사용자를 비활성화하거나 역할을 변경해도 저장된 API 키는 자동 갱신되지 않습니다. 인수할 계정으로 다시 저장하거나 Enabled를 껐다 켜면 이후 실행에 쓸 키를 갱신할 수 있습니다. 규칙이 호출하는 작업이라면 규칙 자체를 마지막으로 저장한 사람을 확인하세요.

**[서비스 계정](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account)을 쓰면** Stack 9.6 이상에서 `settings.run_as`에 `kibana/incident-response` 같은 계정 식별자를 지정합니다. Elasticsearch에 HTTPS를 적용하고 토큰 서비스를 켜 두세요. 지정하려면 Workflows의 Update와 클러스터의 `manage_security` 권한이 필요합니다. 서비스 계정이 지정된 워크플로를 편집하거나 삭제할 때도 해당 Workflows 권한에 더해 `manage_security`가 필요합니다. `run_as`가 있으면 저장 전 정의나 개별 단계는 시험할 수 없습니다. 저장한 워크플로 전체를 시험한 뒤 실행 상세에서 시작한 사람(**Triggered by**)과 실행 계정(**Run as**)을 대조하세요. 계정을 비활성화하면 호출자 권한으로 넘어가지 않고 실패합니다.

Elasticsearch와 Kibana 단계는 지정한 계정의 권한을 쓰며 `ai.agent`의 검색도 기본적으로 이 권한을 따릅니다. 외부 커넥터는 자체 자격 증명으로 인증합니다. 하위 워크플로는 상위 서비스 계정을 자동 상속하지 않습니다. 상위에만 계정을 지정했다면 하위는 상위 실행을 일으킨 주체의 권한을 씁니다.

API key 수명 관리 전체는 [보안과 접근 통제 04](../../access/04-api-keys/)에서 다룹니다.

## scheduled workflow가 조용히 멈추는 경우

1분마다 정상 신호를 문서 한 건으로 남기는 예약 워크플로를 만들고, 실행에 쓰는 API 키를 무효화했습니다.

```yaml
version: "1"
name: lab-wf-heartbeat
enabled: true
settings:
  timeout: "2m"
  concurrency:
    key: "lab-wf-heartbeat"
    strategy: drop
    max: 1
triggers:
  - type: scheduled
    with:
      every: "1m"
steps:
  - name: write_heartbeat
    type: elasticsearch.request
    with:
      method: POST
      path: /lab-wf-heartbeat/_doc
      body:
        "@timestamp": "{{ 'now' | date: '%Y-%m-%dT%H:%M:%S' }}.000Z"
        workflow: lab-wf-heartbeat
        execution_id: "{{ execution.id }}"
```

아래 표의 실행 시각은 시작 시각입니다. 원본에는 시간대와 종료 시각이 없습니다. Kibana는 이 workflow를 위해 `TaskManager: workflow:scheduled - elastic`이라는 API key를 만들었습니다. 이 키에는 만료일이 없었습니다. 이 무효화 시험은 한 번만 진행했고 사용자 삭제나 역할 변경은 시험하지 않았습니다.

| 시각 | 일 | 실행 결과 |
| --- | --- | --- |
| 07:45:56 | | completed |
| 07:46:56 | | completed |
| 07:47:40 | key 무효화 | |
| 07:47:56 | | failed: `security_exception: unable to authenticate with provided credentials` |
| 07:48:56 | | failed |
| 07:49:15 | Enabled 끄고 다시 켬 | |
| 07:49:18 | | completed |

두 실행이 실패한 동안에도 목록에는 Enabled로 표시됐습니다. 실행 기록 다섯 건 중 세 건은 완료됐고 두 건은 실패했습니다. 껐다 켠 뒤 다음 실행은 완료됐지만 앞선 두 회차의 결과까지 보충했는지는 알 수 없습니다. 두 실패 모두 기록이 남았습니다.

[핵심 판단](#key-takeaway)

## 어느 회차를 다시 실행할까

매분 결과 하나를 남겨야 하는 작업이라면 같은 시간대로 예정 시각을 나열하세요. 합의한 유예 시간이 지나면 회차별로 실행 주체, 실행 ID, 상태, 수신처의 처리 결과를 기록합니다. 재시도할 때도 같은 회차를 찾을 수 있게 업무 ID와 예정 시각을 함께 남기세요. 위 예제는 작업명과 기록 시각, 실행 ID만 남겨 어느 회차에 해당하는지 단독으로 판별할 수 없습니다.

스페이스 A와 B가 각각 09:02 UTC에 같은 이름의 보고서를 한 건씩 보내야 한다고 합시다. [Elasticsearch 9.6.0 Trial에서 합성 수신 기록을 두 번씩 집계했습니다](https://github.com/Munsik/engineering-notes/blob/baaa30ce954b06035dc1e0de2c60be06f0eaeab5/labs/editorial-103/receipts-and-buckets/check.py). 작업명과 예정 시각으로 묶으면 A와 B에서 한 건씩 온 경우와 A에서만 두 건이 온 경우 모두 2건입니다. 스페이스까지 구분하자 두 번째 경우에는 A의 2건만 보였습니다. 워크플로를 실행하거나 보고서를 전송한 시험은 아닙니다.

두 보고서가 별개라면 업무 ID에 스페이스를 포함하세요. A의 중복은 조사하되 B의 수신처를 조회할 수 없다면 B는 미확인으로 남기고 재전송을 보류하세요. 늦게 도착한 B의 결과를 확인하면 다시 보낼 필요가 없습니다. 두 스페이스가 보고서 한 건을 보내는 대체 경로라면 두 경로에 같은 업무 ID를 쓰세요.

수신 기록이 있어도 버전이 다를 수 있습니다. A의 09:02 UTC 보고서가 v2여야 한다고 합시다. [별도 합성 시험](https://github.com/Munsik/engineering-notes/tree/767e85f7849a8f5fa49be314fc4d180be01ae642/labs/editorial-103/encoding-and-retries)에서 자체 관리형 Elasticsearch 9.6.0 Trial의 두 index에 같은 회차 ID로 각각 v2와 v1을 미리 저장했습니다. v2를 같은 ID로 다시 [생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-create)하자 두 index 모두 HTTP 409를 반환했습니다. 두 회차의 시험에서 매번 한 곳만 요구한 v2와 일치했습니다. 충돌이 나면 저장된 내용부터 대조하세요. 시험에서는 v1을 보존하고 별도 ID로 v2를 기록했습니다. 실제로 정정본을 보낼지는 수신처의 정정 절차에 따라 결정하세요. 외부 전송은 시험하지 않았습니다.

| 유예 시간이 지난 뒤의 예시 | 판단 |
| --- | --- |
| 09시 02분 이력이 없고 09시 03분 정상 신호만 있음 | 예약 설정, 실행 주체, 이력 조회 범위를 확인합니다. 최근 신호만으로 앞선 회차의 누락을 배제할 수 없습니다. |
| 이력은 없지만 수신처에서 09시 02분 결과를 확인함 | 다시 보내지 않고 이력이 빠진 이유를 조사합니다. |
| 대기 중이거나 수신처의 처리 여부를 확인할 수 없음 | 재실행을 보류하고 늦게 기록되는 결과가 있는지 다시 확인합니다. |
| 필수 결과가 없음을 확인했고 대기 중이거나 실행 중인 작업도 없음 | 원인을 고치고 중복 방지를 확인한 뒤 해당 회차만 다시 실행합니다. 수신처에 결과가 한 건인지 확인합니다. |

위 표는 운영 점검 예시입니다. 실험에서 이력 자체가 사라지는 상황을 재현하거나 유예 시간을 측정하지는 않았습니다.

### 결과와 이력 감시

장시간 중단은 마지막 정상 신호로 감지합니다. 아래 조회는 1분 주기의 예시입니다. 조건에 맞는 문서가 없거나 마지막 기록 후 3분 이상 지났을 때 한 행을 반환합니다. 이 행이 나오면 알리도록 규칙을 설정하세요.

```sql
FROM lab-wf-heartbeat
| WHERE workflow == "lab-wf-heartbeat"
| STATS last_run = MAX(@timestamp), runs = COUNT(*)
| WHERE runs == 0 OR last_run IS NULL OR last_run <= NOW() - 3 minutes
```

미래 시각으로 기록된 신호가 있으면 중단을 놓칠 수 있습니다. [합성 신호 한 건](https://github.com/Munsik/engineering-notes/tree/9faa1b9253be9eaff6c6753a564e6001c6c63fe6/labs/editorial-103/restart-and-tools)으로 판정 시각을 00:03 UTC에 고정했습니다. 같은 문서의 기록 시각만 00:00에서 00:05로 바꾸자 결과가 한 행에서 0행으로 줄었습니다. 00:00으로 되돌리자 한 행이 나왔습니다. 자체 구축 Elasticsearch 9.6.0 Trial에서 두 번 모두 같았습니다. 예약 작업은 실행하지 않았습니다. 미래 시각이 보이면 시계와 시각 변환을 확인하고 수신처 기록으로 회차별 결과를 대조하세요.

index가 없는 경우 등 조회 자체의 오류는 별도로 감시하세요. 규칙의 작동 여부는 [알림 설계의 heartbeat](../../detection/01-trustworthy-alerting/)로 점검합니다. `workflows.failed` 처리기는 기본적으로 실패한 실행의 권한을 쓰므로 같은 권한 문제를 겪을 수 있습니다.

대상 스페이스에서 [실행 이력 API](https://www.elastic.co/docs/api/kibana/operation/operation-get-workflows-workflow-workflowid-executions)로 모든 상태와 페이지를 확인하세요. URL에서 `space_id`를 생략하면 기본 스페이스를 조회합니다. 다른 스페이스에서 실행한 작업이라면 조회한 경로부터 확인하세요. 현행 v9 API의 `startedAfter`와 `startedBefore`는 시작 시각, `finishedAfter`와 `finishedBefore`는 종료 시각을 기준으로 합니다. 예정 시각 구간만큼만 조회하면 늦게 시작한 실행을 놓칠 수 있습니다. `executedBy`는 실행을 시작한 주체를 가리킵니다. 서비스 계정은 실행 상세의 **Run as**에서 확인하세요.

[Elastic Workflows integration](https://www.elastic.co/docs/reference/integrations/elastic_workflows) dashboard는 기술 미리 보기 단계이며 Kibana 9.6.0 이상과 Enterprise 구독이 필요합니다. 기본 화면은 `production` 실행만 보여 줍니다. 시험 이력도 보려면 `test`를 추가하세요. 9.5.5 실험에서는 이 dashboard를 쓰지 않았습니다.

[수신 기록 대조 시험](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/editorial-103/arrival-and-delivery)에서 예약 A·B·C에 한 건씩 필요할 때 A·A·C 세 건을 넣었습니다. 합계는 맞아도 확인된 회차는 2/3입니다. B를 추가하면 3/3이 되지만 A의 여분 한 건은 남습니다. 자체 관리형 Elasticsearch 9.6.0 Basic에서 합성 문서로 두 번 확인했습니다. 워크플로와 외부 전송은 실행하지 않았습니다. 같은 환경에서 위 조회식의 기준 시각을 고정한 두 시험 모두 일치하는 문서가 없거나 마지막 신호가 정확히 3분 전이면 한 행이 나왔습니다. 1ms 더 최근이면 행이 없었습니다. 3분은 예시입니다.

## 동시 실행 제한

### 정해야 하는 것

경보마다 워크플로를 실행하면 경보가 몰릴 때 LLM 호출 한도를 넘기거나 같은 사건에 케이스를 여러 개 만들 수 있습니다.

### 동시 실행 전략 선택

workflow의 `settings.concurrency`로 같은 key를 가진 실행의 동시 개수를 제한합니다([Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)).

| strategy | 새 실행이 한도를 넘으면 | 쓰는 경우 |
| --- | --- | --- |
| `queue`(Stack GA 9.5) | 줄을 세웠다가 차례로 실행. `queue-size`(기본 100), `queue-ttl`(기본 24h)을 넘으면 건너뜀 | 대기 한도 안에서 순서대로 처리할 때. 누락을 허용하지 않으면 건너뛴 실행을 별도로 대조하고 재처리 |
| `drop` | 바로 건너뜀 | 진행 중인 실행이 같은 일을 하고 있을 때 |
| `cancel-in-progress` | 진행 중인 실행을 취소하고 새 실행을 시작 | 새 trigger가 더 최신 정보를 가질 때 |

key는 space 안에서 workflow가 달라도 같은 값이면 같은 그룹입니다. `{{ event.alerts[0].host.name }}`은 첫 번째 경보의 호스트 이름만 읽습니다. 여러 호스트의 경보가 섞여 있다면 호스트별로 나눠 실행한 뒤 각각에 `max: 1`을 적용하세요.

### 한 건 실행, 두 건 대기 조건에서 네 번 호출한 결과

20초 기다리는 workflow를 1초 안에 네 번 실행했습니다. 이 묶음은 한 번만 실행했고 반복하지 않았습니다.

| 실행 | 처음 상태 | 시작 | 끝 |
| --- | --- | --- | --- |
| 1 | waiting | 07:46:01 | 07:46:22 |
| 2 | queued | 07:46:25 | 07:46:47 |
| 3 | queued | 07:46:50 | |
| 4 | skipped | | |

세 번째 실행의 종료 시각은 기록에 없습니다. queue에 두 개까지 들어가고 네 번째는 바로 skipped가 됐습니다. 앞 실행이 끝나고 다음 실행이 시작되기까지 약 3초가 걸렸습니다. 처음 상태 네 건에서 `failed`만 세면 0건입니다. `skipped`가 한 건이고 세 번째 실행의 최종 결과도 모릅니다. 대기열 길이와 함께 건너뛴 실행과 결과 미확인 건을 따로 추적하세요.

## agent 사용량이 늘 때

[07](../07-context-assembly/#agent가-검색을-tool로-쓸-때)의 같은 질문에서 관리자는 도구를 한 번 호출해 12.8초, 열람 범위를 제한한 API 키는 세 번 호출해 23.4초가 걸렸습니다. [저장된 두 응답](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/search/context-assembly/results/ech-9.5.5.json)은 접근 권한과 검색 결과까지 다릅니다. 이 차이를 도구 두 번의 추가 비용으로 쓰면 안 됩니다. 용량을 정할 때는 권한별로 대화당 실제 호출 수와 토큰 수를 집계하세요.

| 병목 | 보는 곳 |
| --- | --- |
| LLM connector의 요청, token 한도 | EIS rate limit 또는 외부 LLM 제공자의 한도 |
| 검색 도구의 임베딩과 reranking | [EIS 한도](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)에서 Jina Reranker v3는 분당 600회와 600만 토큰 중 먼저 닿는 한도를 적용합니다. [계산 예](../06-retrieval-layer/#eis를-쓸-때-같이-정할-것) |
| tool 재시도 | agent instructions. 결과가 없을 때 다시 검색하는 횟수 |
| Kibana | 요청이 겹치는 시간대의 Kibana 인스턴스 수와 메모리 |

부하 시험은 실제 질문 분포로 합니다. 답을 찾을 수 있는 질문과 권한 밖의 질문에서 도구 호출 횟수가 달라질 수 있습니다.

## 정의 백업과 복구

아래는 9.5.5 실험에서 사용한 Kibana API입니다. 정의를 내보낸 것만으로 복구를 검증할 수는 없습니다.

| 대상 | 내보내기 | 넣기 |
| --- | --- | --- |
| workflow | `GET /api/workflows/workflow/<id>`의 `yaml` | `POST /api/workflows/workflow` `{ "yaml": ... }` |
| agent | `GET /api/agent_builder/agents/<id>` | `POST /api/agent_builder/agents` |
| tool | `GET /api/agent_builder/tools/<id>` | `POST /api/agent_builder/tools` |

정의를 Git에 넣기 전에 비밀 값을 제거하세요. 에이전트의 `access_control`, 도구의 `confirmation`, 커넥터 자격 증명과 서비스 계정 지정을 따로 확인하세요. 예약을 켜기 전에 격리된 스페이스에서 허용 작업과 금지 작업을 모두 시험합니다.

복구할 때 하나 걸린 것이 있습니다. workflow를 지운 뒤 같은 id로 다시 만들면 거부됐습니다.

```text
DELETE /api/workflows/workflow/lab-wf-concurrency   → 200
GET    /api/workflows/workflow/lab-wf-concurrency   → 404
POST   /api/workflows/workflow { "id": "lab-wf-concurrency", ... }
       → 409 Workflow with id 'lab-wf-concurrency' already exists
```

5초 뒤 같은 ID로 다시 요청해도 409였습니다. ID 없이 다시 만들자 `lab-wf-concurrency-1`이 됐습니다. alert rule이나 다른 workflow가 id로 이 workflow를 부르고 있었다면 그 참조를 모두 고쳐야 합니다. 9.5.5에서 한 번 확인한 동작이고, 지운 뒤 같은 id를 다시 쓸 수 있게 되는 시점은 확인하지 못했습니다.
그래서 운영 workflow는 지우지 않고 Enabled를 끕니다. 정의 변경은 같은 id에 덮어쓰고(`PUT`), 이전 버전은 Git에서 되돌립니다. 정의 변경 관리 전반은 [변경 관리 05](../../change/05-kibana-objects/)의 방식과 같습니다.

## 연결 LLM을 바꿀 때

agent가 쓰는 LLM을 바꾸면 같은 instructions와 tool에서도 tool을 고르는 방식, 재시도 횟수, 답의 형식이 달라질 수 있습니다. [06](../06-retrieval-layer/#진행-순서)의 query 세트처럼 agent용 질문 세트를 두고, LLM을 바꾸기 전에 새 LLM으로 같은 질문을 돌려 아래를 비교합니다.

- 근거 ID를 적는지, 문서에 없는 질문에 "찾지 못했다"고 하는지
- tool 호출 횟수와 응답 시간
- 권한 밖 질문에서 다른 문서로 답을 지어내지 않는지

폐쇄망에서는 EIS를 쓸 수 없으므로 내부에 둔 LLM을 OpenAI API 형식과 호환되는 inference endpoint(`openai` 서비스)로 연결합니다. 이전 버전에서 쓰던 OpenAI connector는 Stack 9.5부터 사용 중단(deprecated) 상태입니다([Agent Builder models](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/models)). 이때 그 모델이 tool 호출 형식(function calling)을 지원하는지가 먼저입니다. 같은 문서는 모델이 알맞은 tool을 고르고 올바른 인수를 만들어야 한다고 요구 사항을 적고 있습니다.

## 관리자 실행이 성공해도 run_as는 실패할 수 있습니다

2026년 12월 18일 로컬 Elasticsearch·Kibana 9.6.0 trial에서 관리자가 같은 쓰기 단계를 수동 실행했습니다. Kibana 서비스 계정에는 `ops-allowed`에만 `create_doc`을 부여했습니다. 매번 실행 상태와 refresh 후 대상 문서 수 증가분을 대조했습니다.

| 조건 | 쓰기 성공 / 실행 | 문서 증가분 1차 / 2차 |
| --- | ---: | --- |
| 계정 미지정, 관리자, ops-denied | 2/2 | +1 / +1 |
| 계정 지정, ops-allowed | 2/2 | +1 / +1 |
| 계정 지정, ops-denied | 0/2 | 0 / 0 |
| 계정 비활성화, ops-allowed | 0/2 | 0 / 0 |

권한 밖의 쓰기는 `security_exception`으로 실패했습니다. 계정을 끄자 토큰 교환 단계에서 401이 발생했고 관리자 권한으로 재시도한 흔적은 없었습니다. 허용 대상의 성공률이 낮으면 실행 오류를 확인하고, 금지 대상에 한 건이라도 기록되면 배포를 멈추고 역할과 `run_as` 바인딩을 확인하세요.

이 표에 이르기 전 실패도 두 번씩 재현했습니다. Elasticsearch에서만 계정을 만들면 Kibana에 저장된 자격 증명이 없었습니다. Kibana에서 계정을 만들어도 이 HTTP 실험 환경의 [토큰 서비스](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/security-settings)가 꺼져 있으면 교환 단계에서 400이 발생했습니다. 격리된 노드에서 서비스를 켜고 재시작한 뒤 위 결과를 얻었습니다. 운영에서는 TLS와 [공식 계정 설정 절차](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account)를 사용하세요. 예약 실행과 외부 커넥터는 이 비교에서 제외했습니다.

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks) · [identity.py](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/identity.py) · [managed.py](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/managed.py) · [retry_identity.py](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/retry_identity.py) · [es-only.json](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/results/es-only.json) · [roles.json](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/results/roles.json) · [token-off.json](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/results/token-off.json) · [token-on.json](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/results/token-on.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**관리자의 수동 시험만으로 예약 작업을 성공 처리하지 마세요.** 운영 담당자는 유예 시간이 지난 뒤 예정 시각별로 실행 계정과 이력, 수신처의 처리 결과를 대조하세요.

Hosted 9.5.5에서 활성 상태로 표시된 예약 작업의 실행 기록 다섯 건 중 두 건이 실패했습니다. 두 실패 모두 이력이 남았습니다. 이력이 없어도 수신처에서 해당 결과를 확인했다면 다시 보내지 마세요. 실행이 대기 중이거나 진행 중일 때, 또는 수신 여부가 불분명할 때는 재시도를 보류하세요.

필수 결과가 없고 대기 중이거나 진행 중인 실행도 없다고 확인되면 원인을 고치고 중복 방지를 점검하세요. 해당 회차만 다시 실행한 뒤 수신처에 결과가 한 건인지 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| agent 사용자 권한 | 사용자 권한으로 실행. index 권한과 DLS로 문서를 가림 |
| workflow 실행 계정 | 예약은 전용 운영 계정으로 저장. 9.6 이상에서는 `settings.run_as`로 서비스 계정 지정 가능 |
| 담당자 변경 | `run_as`가 없으면 새 계정으로 다시 저장하거나 Enabled를 껐다 켬 |
| 실행 누락 감지 | 예정 시각별로 skipped를 포함한 실행 이력과 수신 결과 대조 |
| 동시 실행 | 대기시킬 때는 `queue`를 쓰고 건너뛴 실행도 대조. 같은 일이면 `drop`, 최신만 필요하면 `cancel-in-progress` |
| 정의 백업 | workflow YAML, agent와 tool의 필요한 필드만 Git에 |
| 운영 workflow 삭제 | 지우지 않고 Enabled를 끔. 9.5.5 실험에서 같은 ID로 재생성 시 409 |
| LLM 교체 | agent용 질문 세트로 근거, 재시도, 권한 밖 질문을 비교 |
