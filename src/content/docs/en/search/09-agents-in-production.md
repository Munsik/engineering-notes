---
title: "Elastic Agent Builder and Workflows permissions and missed runs"
description: "Test agents and workflows with production user permissions. For scheduled workflows, monitor missing runs as well as runs that report an error."
translatedFrom: 1be6c3554f3c228876c27516e4b1619e0d2abd9c
sidebar:
  label: 09. Agents and Workflows in production
  order: 9
---

An agent completes a request under an administrator’s account. Can tomorrow’s scheduled run read the same documents and save its result? Trace the execution identity, privileges and run history together.

:::note[Scope]
- Agent Builder is Stack GA 9.3+ (preview in 9.2), Workflows is Stack GA 9.4+ (preview in 9.3). Official documentation rechecked in November 2026.
- The original measurements used the Kibana API on Elastic Cloud Hosted 9.5.5. We tested workflow `settings.run_as` (GA in 9.6) separately on local 9.6.0.
- Test definitions and results are in [`labs/search/agents-in-production/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/agents-in-production). The agent and index search tool tests are the same ones as in [07](../07-context-assembly/#when-an-agent-uses-search-as-a-tool).

Elastic Workflows, used here to test scheduling and execution identity, appears under Enterprise. Check the execution identity’s privileges separately. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
:::

[Key takeaway](#key-takeaway)

<span id="whose-privileges-does-it-run-with"></span>

## Execution identity and privileges

The first thing to settle for production is who the run executes as. Agent Builder and Workflows differ here.

| Run | Privileges used | Source |
| --- | --- | --- |
| Conversations with an agent, and its tool calls | The user or API key in the conversation | [Agent Builder permissions](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions), measured in 07 |
| Manual workflow run (UI, API) | The user who starts it | [Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization) |
| Scheduled workflow run | The user who last saved the workflow | Same page |
| Workflow called by an alert or detection rule | The user who last saved the rule | Same page |
| Event-based run | The user whose action produced the event | Same page |

Agents follow the user's privileges. In [07](../07-context-assembly/#when-an-agent-uses-search-as-a-tool), when I called the same agent as an admin and with a DLS API key, the API key could not search documents outside its access and the agent said it found nothing. Several departments can share one agent and Elasticsearch still enforces document access.

Workflows are different. Scheduled and rule-based runs store an API key with the saver's privileges and run with that key. The documentation says deactivating the user or changing their role does not update the stored key automatically. A workflow can keep running with the privileges of someone who has left.

How I design privileges:

1. On 9.6 and later, set `settings.run_as` on production workflows to a Kibana service account (`kibana/<name>`). The workflow then runs with that account's privileges no matter who saves or starts it. Give the account's roles only the indices and connectors the workflow uses. Assigning or changing the account needs the `manage_security` cluster privilege. If the account is deactivated or deleted, the next run fails instead of falling back to a user's privileges ([Run a workflow as a service account](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account)).
2. On 9.5 and earlier, or for workflows without `run_as`, save production workflows with a dedicated workflow operations account, not a personal one. When the owner changes, save the workflow again with the new owner account. Saving, or turning Enabled off and on, creates a new key.
3. Give agent users `feature_agentBuilder.read`, `read` and `view_index_metadata` on the indices they need, and cluster `monitor_inference` if EIS models are used. Grant `manage_agents` and `manage_tools` (9.4+) only to the people who build agents and tools.

API key lifecycle as a whole is covered in [Security and access control 04](../../access/04-api-keys/).

## When a scheduled workflow silently stops

I checked in the lab what happens when the key a scheduled workflow uses becomes invalid, with a workflow that writes a heartbeat document every minute.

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

Kibana created an API key named `TaskManager: workflow:scheduled - elastic` for this workflow, with no expiration. I invalidated it and watched. This is the same as the key becoming unusable when someone's account or role is deleted.

| Time | Event | Run result |
| --- | --- | --- |
| 07:45:56 | | completed |
| 07:46:56 | | completed |
| 07:47:40 | Key invalidated | |
| 07:47:56 | | failed: `security_exception: unable to authenticate with provided credentials` |
| 07:48:56 | | failed |
| 07:49:15 | Enabled turned off and on | |
| 07:49:18 | | completed |

While it was failing, the workflow list kept showing it as enabled. The documentation also says there is no list-level indicator for this state; you have to open the execution history. Turning Enabled off and on created a new key and it ran again right away.

### How to notice missed runs

Use both of these.

- Watch the output. If the workflow writes or sends something, watch when that last happened. Having each run leave one document, like the heartbeat above, is the most reliable.

```sql
FROM lab-wf-heartbeat
| WHERE workflow == "lab-wf-heartbeat"
| STATS last_run = MAX(@timestamp), runs = COUNT(*)
| EVAL minutes_since = DATE_DIFF("minute", last_run, NOW())
```

  Make this an ES|QL rule that alerts when `minutes_since` exceeds two to three times the schedule interval. To keep that rule from stopping silently too, use the heartbeat rule from [Alerting design](../../detection/01-trustworthy-alerting/).
- Watch the execution history. It is available from the workflow executions API (`GET /api/workflows/workflow/<id>/executions`). In the lab the history was in the `.workflows-executions` index with `workflowId`, `status` and `startedAt` fields, and ES|QL could count runs by status. It is a system index whose structure can change, so for production monitoring the API or the [Elastic Workflows integration](https://www.elastic.co/docs/reference/integrations/elastic_workflows) is safer.

```sql
FROM .workflows-executions
| WHERE workflowId == "lab-wf-heartbeat"
| STATS runs = COUNT(*) BY status
```

The lab result was 3 completed and 2 failed. Workflows also has a `workflows.failed` trigger that fires on failed workflows. One workflow that receives failures and sends a notification saves you from reading execution history. But when every workflow fails for the same reason, as with a key problem, that workflow can fail for the same reason, so keep watching the output as well.

## Limiting concurrent runs

### What to decide

When each alert calls a workflow, a burst of alerts means a burst of workflow runs. If each run calls an LLM or creates a case, you hit LLM limits and duplicate cases.

### In Elastic: `settings.concurrency`

`settings.concurrency` limits how many runs with the same key run at once ([Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)).

| strategy | When a new run exceeds the limit | Use when |
| --- | --- | --- |
| `queue` (Stack GA 9.5) | Waits in line and runs in turn. Skipped beyond `queue-size` (default 100) or `queue-ttl` (default 24h) | Process in order within the queue limits. Reconcile and replay skipped runs if every trigger matters |
| `drop` | Skipped immediately | The running execution is already doing the same work |
| `cancel-in-progress` | Cancels the running execution and starts the new one | The new trigger carries fresher information |

Within a space, runs whose key evaluates to the same value share a group even across workflows. Grouping by host, with `{{ event.alerts[0].host.name }}`, runs one at a time per host.

### Measured: queue, max 1, queue-size 2

I ran a workflow that waits 20 seconds four times within one second.

| Run | Initial status | Started | Finished |
| --- | --- | --- | --- |
| 1 | waiting | 07:46:01 | 07:46:22 |
| 2 | queued | 07:46:25 | 07:46:47 |
| 3 | queued | 07:46:50 | |
| 4 | skipped | | |

Two runs fit in the queue and the fourth was skipped immediately. About 3 seconds passed between one run finishing and the next starting. Skipped is recorded as its own terminal state, not as failed, so if skipped runs matter for a workflow, watch the skipped count as well.

## When agent usage grows

In [07](../07-context-assembly/#when-an-agent-uses-search-as-a-tool), the same question took 12.8 seconds with one tool call for the admin and 23.4 seconds with three for the restricted API key. [The two recorded responses](https://github.com/Munsik/engineering-notes/blob/main/labs/search/context-assembly/results/ech-9.5.5.json) differ in access and search results too. Their latency difference cannot price two extra calls. For sizing, count actual calls and tokens per conversation by permission level.

| Bottleneck | Where to look |
| --- | --- |
| Requests and tokens of the LLM connector | EIS rate limits or the external LLM provider's limits |
| Embeddings and reranking in search tools | [EIS limits](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits) for Jina Reranker v3 apply at 600 requests or six million tokens per minute per organization, whichever comes first. [Worked example](../06-retrieval-layer/#what-else-to-settle-with-eis) |
| Tool retries | Agent instructions. How many times it searches again when nothing is found |
| Kibana | Agents run in Kibana, and one conversation takes tens of seconds. Kibana instance count and memory |

Load test with the real distribution of questions, because questions that find an answer and questions outside the user's access make different numbers of tool calls.

## Backing up and restoring definitions

I could not find a backup procedure for agent, tool and workflow definitions in the official documentation. This is how I export and import them with the Kibana API.

| Target | Export | Import |
| --- | --- | --- |
| Workflow | `yaml` from `GET /api/workflows/workflow/<id>` | `POST /api/workflows/workflow` `{ "yaml": ... }` |
| Agent | `GET /api/agent_builder/agents/<id>` | `POST /api/agent_builder/agents` |
| Tool | `GET /api/agent_builder/tools/<id>` | `POST /api/agent_builder/tools` |

A workflow's YAML is the whole definition, so it goes into Git as is. The agent response includes fields such as `created_by` and `permissions` that you do not need on import, so keep only `id`, `name`, `description`, `labels` and `configuration`. For tools, drop `schema` and `readonly` and keep `id`, `type`, `description`, `tags` and `configuration`.

One thing got in the way on restore. After deleting a workflow, creating it again with the same id was rejected.

```text
DELETE /api/workflows/workflow/lab-wf-concurrency   → 200
GET    /api/workflows/workflow/lab-wf-concurrency   → 404
POST   /api/workflows/workflow { "id": "lab-wf-concurrency", ... }
       → 409 Workflow with id 'lab-wf-concurrency' already exists
```

Created again without an id, it became `lab-wf-concurrency-1`. Any alert rule or workflow calling it by id would need every reference updated. This is the behavior on 9.5.5; I did not find out when the deleted id becomes usable again.
So I do not delete production workflows; I turn Enabled off. Definition changes overwrite the same id (`PUT`), and earlier versions are restored from Git. Change management for definitions in general follows the same approach as [Change management 05](../../change/05-kibana-objects/).

## Switching the connected LLM

Changing the LLM behind an agent changes how it picks tools, how often it retries and the shape of its answers, even with the same instructions and tools. Keep a question set for the agent, like the query set in [06](../06-retrieval-layer/#how-to-proceed), and before switching run the same questions on the new LLM and compare:

- Whether it cites evidence IDs, and says "not found" for questions that are not in the documents
- Tool call counts and response time
- That it does not make up answers from other documents for questions outside the user's access

In an air-gapped network you cannot use EIS, so you connect an internal LLM through an OpenAI-compatible connector or an inference endpoint. The first thing to check is whether that model supports the tool calling format (function calling) the agent uses. A model without it cannot pick tools.

## A successful admin run can hide a failing run_as

On December 18, 2026 an administrator manually triggered the same write step on local Elasticsearch and Kibana 9.6.0 trial. The Kibana service account had `create_doc` only on `ops-allowed`. We compared execution status with the change in document count after refresh.

| Condition | Successful writes / runs | Count change, runs 1 / 2 |
| --- | ---: | --- |
| Unassigned, admin, ops-denied | 2/2 | +1 / +1 |
| Assigned, ops-allowed | 2/2 | +1 / +1 |
| Assigned, ops-denied | 0/2 | 0 / 0 |
| Disabled, ops-allowed | 0/2 | 0 / 0 |

The forbidden write failed with `security_exception`. Disabling the account produced 401 during token exchange with no observed admin fallback. Inspect execution errors when allowed writes fail. Stop deployment and check roles and the `run_as` binding if even one forbidden write succeeds.

We also repeated two setup failures twice. Creating the account only in Elasticsearch left Kibana without a stored credential. A Kibana-managed account still failed exchange with 400 while the [token service](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/security-settings) was off in our HTTP lab. The table follows enabling that service and restarting the isolated node. Use TLS and the [documented account setup](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account) in production. This comparison excludes schedules and external connectors.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [identity.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/identity.py) · [managed.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/managed.py) · [retry_identity.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/retry_identity.py) · [es-only.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/es-only.json) · [roles.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/roles.json) · [token-off.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/token-off.json) · [token-on.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/token-on.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Test scheduled work under its production identity and match due times to run history.**

An administrator’s success may hide a privilege mismatch. If no run exists, inspect the schedule and identity before waiting for an error log.

</aside>

| Decision | Guide |
| --- | --- |
| Agent user privileges | Run as the user. Hide documents with index privileges and DLS |
| Account that runs workflows | On 9.6+, a service account set with `settings.run_as`; before that, a dedicated workflow operations account |
| Owner changes | Without `run_as`, save again with the new account, or turn Enabled off and on |
| Detecting missed runs | The last output time as an ES\|QL rule, plus failed and skipped counts from the execution history |
| Concurrency | `queue` when everything must be handled, `drop` when it is the same work, `cancel-in-progress` when only the latest matters |
| Backing up definitions | Workflow YAML, and only the needed fields of agents and tools, in Git |
| Deleting production workflows | Do not delete; turn Enabled off. The same id could not be reused after deletion |
| Switching LLMs | Compare evidence, retries and out-of-access questions with an agent question set |
