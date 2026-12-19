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
---

관리자 계정으로는 에이전트가 요청을 처리했습니다. 내일 새벽 예약 실행에서도 같은 자료를 읽고 결과를 저장할 수 있을까요? 실행 주체와 권한, 작업 이력을 연결해 확인해야 합니다.

:::note[기준]
- Agent Builder는 Stack GA 9.3+(9.2 preview), Workflows는 Stack GA 9.4+(9.3 preview)입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 기존 실험은 Elastic Cloud Hosted 9.5.5에서 Kibana API로 진행했습니다. 9.6에서 GA된 workflow `settings.run_as`는 로컬 9.6.0에서 별도로 검증했습니다.
- 실험 정의와 결과는 [`labs/search/agents-in-production/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/agents-in-production)에 있습니다. agent와 index search tool 실험은 [07](../07-context-assembly/#agent가-검색을-tool로-쓸-때)과 같은 것을 씁니다.

이 글에서 예약과 실행 주체를 시험한 Elastic Workflows는 Enterprise 항목입니다. 구독을 확인한 뒤 실행 계정의 권한을 따로 검사하세요. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-19)
:::

[핵심 판단](#key-takeaway)

<span id="누구의-권한으로-실행되는가"></span>

## 실행 주체와 적용 권한

운영에서 가장 먼저 정할 것은 실행 주체입니다. Agent Builder와 Workflows는 이 부분이 다르게 동작합니다.

| 실행 | 권한 주체 | 근거 |
| --- | --- | --- |
| agent와의 대화, agent의 tool 호출 | 대화하는 사용자나 API key | [Agent Builder permissions](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions), 07 실측 |
| workflow 수동 실행(UI, API) | 실행한 사용자 | [Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization) |
| workflow scheduled 실행 | 마지막으로 workflow를 저장한 사용자 | 같은 문서 |
| alert, detection rule이 부르는 workflow | 마지막으로 rule을 저장한 사용자 | 같은 문서 |
| event 기반 실행 | 그 event를 만든 사용자 | 같은 문서 |

agent는 사용자 권한을 따릅니다. [07](../07-context-assembly/#agent가-검색을-tool로-쓸-때)에서 같은 agent를 관리자와 DLS가 걸린 API key로 불렀을 때, API key 쪽은 권한 밖 문서를 검색하지 못하고 "찾지 못했다"고 답했습니다. agent를 여러 부서가 같이 써도 문서 권한은 Elasticsearch가 지킵니다.

workflow는 다릅니다. scheduled와 rule 기반 실행은 저장한 사람의 권한을 API key로 만들어 두고 그 key로 실행합니다. 공식 문서는 사용자를 비활성화하거나 role을 바꿔도 저장된 key가 자동으로 바뀌지 않는다고 적고 있습니다. 퇴사자의 권한으로 workflow가 계속 돌 수 있습니다.

권한 설계는 이렇게 합니다.

1. 9.6 이상이면 운영 workflow에 `settings.run_as`로 Kibana service account(`kibana/<이름>`)를 지정합니다. 그러면 누가 저장하거나 실행하든 그 account의 권한으로 돕니다. account의 role은 workflow가 쓰는 index와 connector만 갖게 합니다. 지정과 변경에는 `manage_security` cluster 권한이 필요합니다. account를 비활성화하거나 지우면 다음 실행은 사용자 권한으로 넘어가지 않고 실패합니다([Run a workflow as a service account](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account)).
2. 9.5 이하이거나 `run_as`를 쓰지 않는 workflow는 개인 계정이 아니라 workflow 전용 운영 계정으로 저장합니다. 담당자가 바뀌면 새 담당 계정으로 다시 저장합니다. 저장하거나 Enabled를 껐다 켜면 key가 새로 만들어집니다.
3. agent를 쓰는 사용자에게는 `feature_agentBuilder.read`와 필요한 index의 `read`, `view_index_metadata`, EIS 모델을 쓰면 cluster `monitor_inference`를 줍니다. agent와 tool을 만드는 사람에게만 `manage_agents`, `manage_tools`(9.4+)를 따로 줍니다.

API key 수명 관리 전체는 [보안과 접근 통제 04](../../access/04-api-keys/)에서 다룹니다.

## scheduled workflow가 조용히 멈추는 경우

scheduled workflow가 쓰는 key가 무효가 되면 어떻게 되는지 lab에서 확인했습니다. 1분마다 heartbeat 문서를 쓰는 workflow를 만들었습니다.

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

Kibana는 이 workflow를 위해 `TaskManager: workflow:scheduled - elastic`이라는 API key를 만들었습니다. 만료가 없는 key입니다. 이 key를 무효화하고 지켜봤습니다. 퇴사자 계정 삭제나 role 삭제로 key가 쓸 수 없게 되는 경우와 같습니다.

| 시각 | 일 | 실행 결과 |
| --- | --- | --- |
| 07:45:56 | | completed |
| 07:46:56 | | completed |
| 07:47:40 | key 무효화 | |
| 07:47:56 | | failed: `security_exception: unable to authenticate with provided credentials` |
| 07:48:56 | | failed |
| 07:49:15 | Enabled 끄고 다시 켬 | |
| 07:49:18 | | completed |

실패하는 동안 workflow 목록에는 계속 활성 상태로 나왔습니다. 공식 문서도 이 상태를 보여 주는 목록 단위 표시가 없다고 적고 있습니다. 실행 기록을 열어 봐야 알 수 있습니다. Enabled를 껐다 켜자 새 key가 만들어지고 바로 다시 돌았습니다.

### 누락을 알아채는 방법

두 가지를 같이 씁니다.

- 결과물을 감시합니다. workflow가 무언가를 쓰거나 보내는 일이라면, 그 결과가 마지막으로 생긴 시각을 봅니다. 위 heartbeat처럼 실행마다 문서를 하나 남기게 하면 가장 확실합니다.

```sql
FROM lab-wf-heartbeat
| WHERE workflow == "lab-wf-heartbeat"
| STATS last_run = MAX(@timestamp), runs = COUNT(*)
| EVAL minutes_since = DATE_DIFF("minute", last_run, NOW())
```

  이 query를 ES|QL rule로 만들어 `minutes_since`가 실행 주기의 두세 배를 넘으면 알리게 합니다. 이 rule 자체가 멈추는 경우는 [탐지와 알림의 Alerting 설계](../../detection/01-trustworthy-alerting/)에서 다룬 heartbeat rule로 막습니다.
- 실행 기록을 감시합니다. 실행 기록은 workflow 실행 API(`GET /api/workflows/workflow/<id>/executions`)로 볼 수 있습니다. lab에서는 실행 기록이 `.workflows-executions` index에 `workflowId`, `status`, `startedAt` 필드로 들어 있었고, ES|QL로 상태별 건수를 볼 수 있었습니다. 다만 system index라 구조가 바뀔 수 있으므로, 운영 감시는 API나 [Elastic Workflows integration](https://www.elastic.co/docs/reference/integrations/elastic_workflows)을 쓰는 편이 안전합니다.

```sql
FROM .workflows-executions
| WHERE workflowId == "lab-wf-heartbeat"
| STATS runs = COUNT(*) BY status
```

lab 결과는 completed 3건, failed 2건이었습니다. Workflows에는 실패한 workflow를 trigger로 받는 `workflows.failed` trigger도 있습니다. 실패를 받아 알림을 보내는 workflow를 하나 두면 실행 기록을 직접 보지 않아도 됩니다. 다만 key 문제처럼 모든 workflow가 같은 원인으로 실패할 때는 그 workflow도 같은 이유로 실패할 수 있으므로, 결과물 감시를 함께 둡니다.

## 동시 실행 제한

### 정해야 하는 것

alert 하나가 workflow 하나를 부르는 구성은 alert가 한꺼번에 쏟아지면 workflow도 한꺼번에 돕니다. 각 workflow가 LLM을 부르거나 case를 만들면 LLM 한도와 중복 case가 문제가 됩니다.

### Elastic에서는: `settings.concurrency`

workflow의 `settings.concurrency`로 같은 key를 가진 실행의 동시 개수를 제한합니다([Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)).

| strategy | 새 실행이 한도를 넘으면 | 쓰는 경우 |
| --- | --- | --- |
| `queue`(Stack GA 9.5) | 줄을 세웠다가 차례로 실행. `queue-size`(기본 100), `queue-ttl`(기본 24h)을 넘으면 건너뜀 | 대기 한도 안에서 순서대로 처리할 때. 누락을 허용하지 않으면 건너뛴 실행을 별도로 대조하고 재처리 |
| `drop` | 바로 건너뜀 | 진행 중인 실행이 같은 일을 하고 있을 때 |
| `cancel-in-progress` | 진행 중인 실행을 취소하고 새 실행 | 새 trigger가 더 최신 정보를 가질 때 |

key는 space 안에서 workflow가 달라도 같은 값이면 같은 그룹입니다. `{{ event.alerts[0].host.name }}`처럼 host별로 묶으면 host마다 하나씩만 돕니다.

### 실측: queue, max 1, queue-size 2

20초 기다리는 workflow를 1초 안에 네 번 실행했습니다.

| 실행 | 처음 상태 | 시작 | 끝 |
| --- | --- | --- | --- |
| 1 | waiting | 07:46:01 | 07:46:22 |
| 2 | queued | 07:46:25 | 07:46:47 |
| 3 | queued | 07:46:50 | |
| 4 | skipped | | |

queue에 두 개까지 들어가고 네 번째는 바로 skipped가 됐습니다. 앞 실행이 끝나고 다음 실행이 시작되기까지 약 3초가 걸렸습니다. skipped는 failed가 아닌 별도의 종료 상태로 기록되므로, 건너뛴 실행이 문제가 되는 workflow라면 skipped 건수도 감시합니다.

## agent 사용량이 늘 때

[07](../07-context-assembly/#agent가-검색을-tool로-쓸-때)의 같은 질문에서 관리자는 도구를 한 번 호출해 12.8초, 열람 범위를 제한한 API 키는 세 번 호출해 23.4초가 걸렸습니다. [저장된 두 응답](https://github.com/Munsik/engineering-notes/blob/main/labs/search/context-assembly/results/ech-9.5.5.json)은 접근 권한과 검색 결과까지 다릅니다. 이 차이를 도구 두 번의 추가 비용으로 쓰면 안 됩니다. 용량을 정할 때는 권한별로 대화당 실제 호출 수와 토큰 수를 집계하세요.

| 병목 | 보는 곳 |
| --- | --- |
| LLM connector의 요청, token 한도 | EIS rate limit 또는 외부 LLM 제공자의 한도 |
| 검색 도구의 임베딩과 재정렬 | [EIS 한도](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)에서 Jina Reranker v3는 조직별 분당 600회와 600만 토큰 중 먼저 닿는 한도를 적용합니다. [계산 예](../06-retrieval-layer/#eis를-쓸-때-같이-정할-것) |
| tool 재시도 | agent instructions. 결과가 없을 때 다시 검색하는 횟수 |
| Kibana | agent 실행은 Kibana에서 돌고, 대화 하나가 수십 초 걸립니다. Kibana 인스턴스 수와 메모리 |

부하 시험은 실제 질문 분포로 합니다. 답을 찾는 질문과 권한 밖이라 못 찾는 질문은 tool 호출 횟수가 다르기 때문입니다.

## 정의 백업과 복구

공식 문서에서 agent, tool, workflow 정의의 백업 절차는 찾지 못했습니다. 아래는 Kibana API로 정의를 내보내고 다시 넣는 제 방법입니다.

| 대상 | 내보내기 | 넣기 |
| --- | --- | --- |
| workflow | `GET /api/workflows/workflow/<id>`의 `yaml` | `POST /api/workflows/workflow` `{ "yaml": ... }` |
| agent | `GET /api/agent_builder/agents/<id>` | `POST /api/agent_builder/agents` |
| tool | `GET /api/agent_builder/tools/<id>` | `POST /api/agent_builder/tools` |

workflow는 YAML이 정의 전체라 Git에 그대로 넣기 좋습니다. agent 응답에는 `created_by`, `permissions`처럼 다시 넣을 때 필요 없는 필드가 섞여 있어, `id`, `name`, `description`, `labels`, `configuration`만 골라 저장합니다. tool은 `schema`, `readonly`를 빼고 `id`, `type`, `description`, `tags`, `configuration`을 저장합니다.

복구할 때 하나 걸린 것이 있습니다. workflow를 지운 뒤 같은 id로 다시 만들면 거부됐습니다.

```text
DELETE /api/workflows/workflow/lab-wf-concurrency   → 200
GET    /api/workflows/workflow/lab-wf-concurrency   → 404
POST   /api/workflows/workflow { "id": "lab-wf-concurrency", ... }
       → 409 Workflow with id 'lab-wf-concurrency' already exists
```

id 없이 다시 만들자 `lab-wf-concurrency-1`이 됐습니다. alert rule이나 다른 workflow가 id로 이 workflow를 부르고 있었다면 그 참조를 모두 고쳐야 합니다. 9.5.5에서 확인한 동작이고, 지운 뒤 같은 id를 다시 쓸 수 있게 되는 시점은 확인하지 못했습니다.
그래서 운영 workflow는 지우지 않고 Enabled를 끕니다. 정의 변경은 같은 id에 덮어쓰고(`PUT`), 이전 버전은 Git에서 되돌립니다. 정의 변경 관리 전반은 [변경 관리 05](../../change/05-kibana-objects/)의 방식과 같습니다.

## 연결 LLM을 바꿀 때

agent가 쓰는 LLM을 바꾸면 같은 instructions와 tool에서도 tool을 고르는 방식, 재시도 횟수, 답의 형식이 달라집니다. [06](../06-retrieval-layer/#진행-순서)의 질의 세트처럼 agent용 질문 세트를 두고, LLM을 바꾸기 전에 새 LLM으로 같은 질문을 돌려 아래를 비교합니다.

- 근거 ID를 적는지, 문서에 없는 질문에 "찾지 못했다"고 하는지
- tool 호출 횟수와 응답 시간
- 권한 밖 질문에서 다른 문서로 답을 지어내지 않는지

폐쇄망에서는 EIS를 쓸 수 없으므로 내부에 둔 LLM을 OpenAI 호환 connector나 inference endpoint로 연결합니다. 이때 agent가 쓰는 tool 호출 형식(function calling)을 그 모델이 지원하는지가 먼저입니다. 지원하지 않는 모델은 tool을 고르지 못합니다.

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

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [identity.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/identity.py) · [managed.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/managed.py) · [retry_identity.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/retry_identity.py) · [es-only.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/es-only.json) · [roles.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/roles.json) · [token-off.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/token-off.json) · [token-on.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/token-on.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**예약 작업은 운영 계정으로 실행해 보고 예정 시각과 실행 이력을 대조하세요.**

관리자 시험이 성공해도 실제 실행 권한은 다를 수 있습니다. 이력 자체가 없으면 실패 로그를 기다리지 말고 스케줄과 실행 주체부터 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| agent 사용자 권한 | 사용자 권한으로 실행. index 권한과 DLS로 문서를 가림 |
| workflow 실행 계정 | 9.6+는 `settings.run_as`로 service account 지정, 그 전에는 workflow 전용 운영 계정으로 저장 |
| 담당자 변경 | `run_as`가 없으면 새 계정으로 다시 저장하거나 Enabled를 껐다 켬 |
| 실행 누락 감지 | 결과물의 마지막 시각을 ES\|QL rule로, 실행 기록의 failed와 skipped 건수 |
| 동시 실행 | 모두 처리해야 하면 `queue`, 같은 일이면 `drop`, 최신만 필요하면 `cancel-in-progress` |
| 정의 백업 | workflow YAML, agent와 tool의 필요한 필드만 Git에 |
| 운영 workflow 삭제 | 지우지 않고 Enabled를 끔. 지우면 같은 id를 다시 쓸 수 없었음 |
| LLM 교체 | agent용 질문 세트로 근거, 재시도, 권한 밖 질문을 비교 |
