---
title: "Elastic Agent Builder and Workflows permissions and missed runs"
description: "Test agents and workflows with production user permissions. For scheduled workflows, monitor missing runs as well as runs that report an error."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 09. Agents and Workflows in production
  order: 9
tags: [agents, automation]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

The latest heartbeat arrived at 09:03. Did the job due at 09:02 run? Before you replay it, match the schedule to the execution history and the destination record. An administrator’s manual test can use different privileges from the scheduled run.

:::note[Scope]
- On Elastic Stack, [Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/elastic-agent-builder) is generally available from 9.3 and [Workflows](https://www.elastic.co/docs/explore-analyze/workflows) from 9.4. Documentation checked December 25, 2026.
- The original measurements used the Kibana API on Elastic Cloud Hosted 9.5.5. We tested workflow `settings.run_as` (available since 9.6) separately on local 9.6.0.
- Test definitions and results are in [`labs/search/agents-in-production/`](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/search/agents-in-production). The agent and index search tool tests are the same ones as in [07](../07-context-assembly/#when-an-agent-uses-search-as-a-tool).

Both subscription tables list Elastic Workflows and Elastic Inference Service (EIS) under Enterprise and document-level security (DLS) under Platinum and Enterprise. Self-managed Platinum is available only to existing customers. Check the execution identity’s privileges separately. The Basic tests below cover only queries on synthetic documents. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 25, 2026)
:::

[Key takeaway](#key-takeaway)

<span id="whose-privileges-does-it-run-with"></span>

## Execution identity and privileges

Check for `settings.run_as` first. The workflow rows below give the defaults when no service account is assigned.

| Run | Privileges used | Source |
| --- | --- | --- |
| Conversations with an agent, and its tool calls | The user or API key in the conversation | [Agent Builder permissions](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions), measured in 07 |
| Manual workflow run (UI, API) | The user who starts it | [Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization) |
| Scheduled workflow run | The user who last saved the workflow | Same page |
| Workflow called by an alert or detection rule | The user who last saved the rule | Same page |
| Event-based run | The user whose action produced the event | Same page |

In [07](../07-context-assembly/#when-an-agent-uses-search-as-a-tool), the same index search tool returned evidence for the administrator. With an API key restricted by DLS, the agent could not find that document. For this search, grant `feature_agentBuilder.read` in the intended space and `read` on the target indices. If the tool inspects index mappings, it also needs `view_index_metadata`. Calls to the Elasticsearch Inference API need `monitor_inference`. Agents that use Kibana connectors need `feature_actions.read`.

**If no service account is assigned**, save a scheduled workflow under a dedicated operations account. The **Created By** filter on the Workflows page identifies the last person to save it. The original author may be someone else. Disabling the user or changing a role does not automatically refresh the stored API key. To refresh the key for future runs, use the new account to save the workflow again or turn Enabled off and back on. For a rule trigger, check who last saved the rule itself.

**With a [service account](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/run-workflow-as-service-account)** on Stack 9.6+, assign `settings.run_as` to a principal such as `kibana/incident-response`. Use HTTPS for Elasticsearch and keep its token service enabled. Assignment requires Workflows Update and the `manage_security` cluster privilege. Editing or deleting a workflow with a service account assigned also requires `manage_security` in addition to the corresponding Workflows privilege. With `run_as`, you can test only the complete saved workflow. After the test, compare **Triggered by** with **Run as** in the execution details. A disabled account causes failure without fallback to the caller.

Elasticsearch and Kibana steps use the assigned identity, as do searches by `ai.agent` by default. External connectors authenticate with their own stored credentials. A child workflow does not automatically inherit the parent's service account. If only the parent has an assignment, the child uses the identity associated with the parent’s trigger.

API key lifecycle as a whole is covered in [Security and access control 04](../../access/04-api-keys/).

## When a scheduled workflow silently stops

We scheduled a workflow to write one heartbeat document per minute, then invalidated its API key.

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

The run times below are start times. The record gives no time zone or finish times. Kibana created an API key named `TaskManager: workflow:scheduled - elastic` for this workflow, with no expiration. We ran this invalidation once and did not test deleting a user or changing a role.

| Time | Event | Run result |
| --- | --- | --- |
| 07:45:56 | | completed |
| 07:46:56 | | completed |
| 07:47:40 | Key invalidated | |
| 07:47:56 | | failed: `security_exception: unable to authenticate with provided credentials` |
| 07:48:56 | | failed |
| 07:49:15 | Enabled turned off and on | |
| 07:49:18 | | completed |

The list showed Enabled during both failures. Of five recorded runs, three completed and two failed. The next run completed after the toggle. Both failures left records. The test did not establish whether either missed output was later delivered.

[Key takeaway](#key-takeaway)

## Which runs should you replay?

For a job that must deliver one result per minute, list the due times in a single time zone. After the agreed grace period, record the identity, execution ID, status and destination receipt for each slot. Record a stable ID for the required output and its due time so you can match retries to the same slot. The sample records the workflow name, write time and execution ID. It cannot identify the intended slot on its own.

Suppose spaces A and B each need to send a report with the same name at 09:02 UTC. [We grouped synthetic receipts twice per case on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/blob/baaa30ce954b06035dc1e0de2c60be06f0eaeab5/labs/editorial-103/receipts-and-buckets/check.py). Grouping by name and due time gave us two receipts whether each space sent one or A sent both. When we also grouped by space, the second case showed two receipts from A and no row for B. We ran no workflows and sent no reports in this test.

If the reports are independent, include the space in the output ID. Investigate the duplicate from A. If you cannot check B’s destination, mark delivery as unconfirmed and hold the replay. If a late receipt confirms delivery, do not resend B. If the spaces are alternate routes for one report, use the same output ID on both routes.

An existing receipt can refer to the wrong version. Suppose space A needs v2 of the 09:02 UTC report. In a [separate synthetic test](https://github.com/Munsik/engineering-notes/tree/767e85f7849a8f5fa49be314fc4d180be01ae642/labs/editorial-103/encoding-and-retries) on self-managed Elasticsearch 9.6.0 Trial, we stored v2 in one index and v1 in another under the same slot ID. Retrying the [create request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-create) for v2 returned HTTP 409 in both indices. In each of two runs, only one record matched the required version. When you see a conflict, compare the stored content first. We kept v1 and recorded v2 under a separate ID. Follow the destination’s correction policy before sending a replacement. We did not test external delivery.

| Example after the grace period | Decision |
| --- | --- |
| No 09:02 history entry, but a 09:03 heartbeat | Check the schedule, identity and history coverage. A fresh heartbeat cannot rule out an earlier gap. |
| The destination confirms the 09:02 result, even if history is missing | Do not resend it. Investigate the missing history. |
| A run is queued or the destination cannot confirm receipt | Hold the replay. Check again for a late write. |
| A required result is confirmed absent and no run is pending or active | Fix the cause, verify duplicate protection, replay only that slot and confirm one result at the destination. |

These examples are proposed checks. The lab did not reproduce an absent history entry or measure how long to wait.

### Monitoring output and history

Use the latest heartbeat to detect long gaps. For this one-minute schedule, configure the rule to alert when the query below returns a row. It returns one row if no documents match or if the last heartbeat is at least three minutes old.

```sql
FROM lab-wf-heartbeat
| WHERE workflow == "lab-wf-heartbeat"
| STATS last_run = MAX(@timestamp), runs = COUNT(*)
| WHERE runs == 0 OR last_run IS NULL OR last_run <= NOW() - 3 minutes
```

A timestamp in the future can hide a stalled workflow. We fixed the evaluation time at 00:03 UTC and changed only the timestamp on [one synthetic heartbeat](https://github.com/Munsik/engineering-notes/tree/9faa1b9253be9eaff6c6753a564e6001c6c63fe6/labs/editorial-103/restart-and-tools) from 00:00 to 00:05. The query went from one row to zero. Restoring 00:00 brought the row back. Both runs on self-managed Elasticsearch 9.6.0 Trial gave the same results. No workflow ran. If you see a future timestamp, check the clocks and timestamp conversions, then match each scheduled run to a receipt.

Check query errors separately, including a missing index. Monitor the rule itself with the [alerting heartbeat](../../detection/01-trustworthy-alerting/). By default, a `workflows.failed` handler uses the failed run’s privileges. It may encounter the same authorization issue.

Use [Get workflow executions](https://www.elastic.co/docs/api/kibana/operation/operation-get-workflows-workflow-workflowid-executions) in the correct space. Review all statuses and pages. Omitting `space_id` from the URL queries the default space. Check the path first if the workflow ran elsewhere. In the current v9 API, `startedAfter` and `startedBefore` filter by start time. `finishedAfter` and `finishedBefore` filter by finish time. A window limited to scheduled times can miss late starts. The `executedBy` filter identifies who triggered the run. Check **Run as** in the execution details for the assigned service account.

The [Elastic Workflows integration](https://www.elastic.co/docs/reference/integrations/elastic_workflows) dashboard is in technical preview and requires Kibana 9.6.0 or later and Enterprise. It shows `production` runs by default. Select `test` as well to include test runs. The 9.5.5 lab did not use this dashboard.

In a [receipt reconciliation test](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/editorial-103/arrival-and-delivery), slots A, B and C each required one result. With receipts A, A and C, the total matched but only 2/3 slots had receipts. Adding B brought coverage to 3/3 and left one extra A. Both runs used synthetic documents on self-managed Elasticsearch 9.6.0 Basic. We did not run a workflow or send anything externally. In both tests with the query clock fixed, the query returned one row when no document matched or the last heartbeat was exactly three minutes old. A heartbeat 1 ms more recent returned no rows. Three minutes is an example threshold.

## Limiting concurrent runs

### What to decide

If each alert starts a workflow, a burst of alerts can exhaust LLM quotas or create duplicate cases.

### Choosing a concurrency strategy

`settings.concurrency` limits how many runs with the same key run at once ([Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)).

| strategy | When a new run exceeds the limit | Use when |
| --- | --- | --- |
| `queue` (Stack GA 9.5) | Waits in line and runs in turn. Skipped beyond `queue-size` (default 100) or `queue-ttl` (default 24h) | Process in order within the queue limits. Reconcile and replay skipped runs if every trigger matters |
| `drop` | Skipped immediately | The running execution is already doing the same work |
| `cancel-in-progress` | Cancels the running execution and starts the new one | The new trigger carries fresher information |

Within a space, runs whose key evaluates to the same value share a group even across workflows. The key `{{ event.alerts[0].host.name }}` uses only the first alert’s host name. For a batch covering several hosts, split the work into separate runs by host before applying `max: 1` to each group.

### Four runs with one active slot and two queue slots

We ran a workflow that waits 20 seconds four times within one second. This batch ran once and was not repeated.

| Run | Initial status | Started | Finished |
| --- | --- | --- | --- |
| 1 | waiting | 07:46:01 | 07:46:22 |
| 2 | queued | 07:46:25 | 07:46:47 |
| 3 | queued | 07:46:50 | |
| 4 | skipped | | |

The third run has no recorded finish time. Two runs fit in the queue and the fourth was skipped immediately. About 3 seconds passed between one run finishing and the next starting. Filtering the four initial statuses for `failed` gives zero matches. One run was `skipped`, and the third run’s outcome remains unknown. Track skipped runs and unresolved outcomes separately from queue depth.

## When agent usage grows

In [07](../07-context-assembly/#when-an-agent-uses-search-as-a-tool), the same question took 12.8 seconds with one tool call for the admin and 23.4 seconds with three for the restricted API key. [The two recorded responses](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/search/context-assembly/results/ech-9.5.5.json) differ in access and search results too. Their latency difference cannot price two extra calls. For sizing, count actual calls and tokens per conversation by permission level.

| Bottleneck | Where to look |
| --- | --- |
| Requests and tokens of the LLM connector | EIS rate limits or the external LLM provider's limits |
| Embeddings and reranking in search tools | [EIS limits](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits) for Jina Reranker v3 apply at 600 requests or six million tokens per minute, whichever comes first. [Worked example](../06-retrieval-layer/#what-else-to-settle-with-eis) |
| Tool retries | Agent instructions. How many times it searches again when nothing is found |
| Kibana | Track instance count and memory during concurrent requests |

Match your load test to the mix of questions you expect. Tool call counts can vary depending on whether the user can access the answer.

## Backing up and restoring definitions

These Kibana API calls describe the 9.5.5 lab procedure. A definition export alone cannot verify recovery.

| Target | Export | Import |
| --- | --- | --- |
| Workflow | `yaml` from `GET /api/workflows/workflow/<id>` | `POST /api/workflows/workflow` `{ "yaml": ... }` |
| Agent | `GET /api/agent_builder/agents/<id>` | `POST /api/agent_builder/agents` |
| Tool | `GET /api/agent_builder/tools/<id>` | `POST /api/agent_builder/tools` |

Remove secrets before committing definitions. Check agent `access_control`, tool `confirmation`, connector credentials and service account assignments separately. Verify allowed and forbidden operations in an isolated space before enabling the schedule.

One thing got in the way on restore. After deleting a workflow, creating it again with the same id was rejected.

```text
DELETE /api/workflows/workflow/lab-wf-concurrency   → 200
GET    /api/workflows/workflow/lab-wf-concurrency   → 404
POST   /api/workflows/workflow { "id": "lab-wf-concurrency", ... }
       → 409 Workflow with id 'lab-wf-concurrency' already exists
```

A retry with the same ID five seconds later also returned 409. Creating the workflow without an ID produced `lab-wf-concurrency-1`. Any alert rule or workflow calling it by id would need every reference updated. We observed this once on 9.5.5. The test did not establish when the deleted id becomes usable again.
To pause a production workflow, turn Enabled off instead of deleting it. Definition changes overwrite the same id (`PUT`), and earlier versions are restored from Git. Change management for definitions in general follows the same approach as [Change management 05](../../change/05-kibana-objects/).

## Switching the connected LLM

Changing the LLM behind an agent can change how it picks tools, how often it retries and the shape of its answers, even with the same instructions and tools. Keep a question set for the agent, like the query set in [06](../06-retrieval-layer/#how-to-proceed), and before switching run the same questions on the new LLM and compare:

- Whether it cites evidence IDs, and says "not found" for questions that are not in the documents
- Tool call counts and response time
- That it does not make up answers from other documents for questions outside the user's access

In an air-gapped network you cannot use EIS, so you connect an internal LLM through an inference endpoint that uses the `openai` service and an OpenAI-compatible API. The OpenAI connector used in earlier versions is deprecated since Stack 9.5 ([Agent Builder models](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/models)). The first thing to check is whether that model supports tool calling (function calling). The same page lists, as a requirement, that models select appropriate tools and construct valid parameters.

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

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks) · [identity.py](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/identity.py) · [managed.py](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/managed.py) · [retry_identity.py](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/retry_identity.py) · [es-only.json](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/results/es-only.json) · [roles.json](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/results/roles.json) · [token-off.json](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/results/token-off.json) · [token-on.json](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/ops-checks/results/token-on.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Do not mark a scheduled run successful on the strength of an administrator’s manual test.** After the grace period, the operator should match each due time to the execution identity, history and destination record.

On Hosted 9.5.5, two of five recorded runs failed while the workflow showed Enabled. Both failures left a history entry. Even when history is missing, do not resend a result the destination has confirmed. Hold the retry if a run is queued or active, or if receipt is uncertain.

Once you confirm the required output is missing and no run is queued or active, fix the cause and check duplicate protection. Replay only that slot and verify that the destination has exactly one result.

</aside>

| Decision | Guide |
| --- | --- |
| Agent user privileges | Run as the user. Hide documents with index privileges and DLS |
| Account that runs workflows | Save schedules under a dedicated operations account. On 9.6+, you can assign a service account with `settings.run_as` |
| Owner changes | Without `run_as`, save again with the new account, or turn Enabled off and on |
| Detecting missed runs | Match due times to history and receipts, including skipped runs |
| Concurrency | Use `queue` to defer work and reconcile skipped runs. Use `drop` for redundant work and `cancel-in-progress` when only the latest matters |
| Backing up definitions | Workflow YAML, and only the needed fields of agents and tools, in Git |
| Deleting production workflows | Turn Enabled off to pause the workflow. The same ID returned 409 in the 9.5.5 test |
| Switching LLMs | Compare evidence, retries and out-of-access questions with an agent question set |
