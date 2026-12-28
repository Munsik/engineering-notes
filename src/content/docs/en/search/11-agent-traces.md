---
title: "Detecting Agent Builder failures with tool and chat spans"
description: "Two requests with a string argument in 9.6.0 produced chat span errors and no tool spans. Check the caller’s records when a trace is missing."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 11. Agent traces and alerts
  order: 11
tags: [agents, alerts]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-24'
---

The agent shows `Ok`, but the answer omits the manual section you requested. No tool alert fired. Should you change the search criteria on the assumption that the search found nothing? First check whether the tool ran for that question. The same check applies when an answer changes in the [fixed evaluation set](../10-rag-evaluation/).

:::note[Correction · December 21, 2026]
The earlier table listed HTTP 200 for three requests. The archive shows `Ok` on the agent spans but contains no HTTP status for those requests. I marked the three statuses as unverified and corrected the dashboard count of 150 to refer to conversation rounds.
:::

:::note[Correction · December 19, 2026]
The earlier text described 60 deliveries per hour. No notification action was attached. The [run records](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/results/ech-9.6.0.json) establish when an alert opened, remained active and recovered. They cannot establish a delivery count. I also separated token counts from billed cost and removed the attribution of a difference between two time windows to particular models.
:::

:::note[Scope]
- I checked the documentation for [trace settings](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces), [alert rules](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts) and the [overview dashboard](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard) on December 24, 2026. These features are documented for Stack 9.5 and later. Some privacy controls require 9.6. I did not test Serverless.
- Measured on Elastic Cloud Hosted 9.6.0. I left the trace settings of a new space at their defaults. The [Kibana API reference](https://www.elastic.co/docs/api/kibana/group/endpoint-agent-builder) lists an Enterprise subscription as a requirement for Agent Builder. [Hosted billing](https://www.elastic.co/docs/deploy-manage/cloud-organization/billing/cloud-hosted-deployment-billing-dimensions) distinguishes agent executions from model usage. The test records do not establish the contract terms or the amount billed.
- Test definitions and results are in [`labs/search/agent-traces/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/agent-traces). The normal runs are the evaluation runs in [`labs/search/rag-eval/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/rag-eval).
:::

[Key takeaway](#key-takeaway)

<span id="takeaways"></span>

## Which failures left traces and triggered alerts

1. **A tool call can fail even when the agent span shows Ok.** Both attempts to read a missing index showed Ok on the agent span and Error on the tool span. ([Failing on purpose](#failing-on-purpose))
2. **Distinguish a recorded error from a matching alert query.** Two failed lookups left tool spans. The example requires more than five errors under the same name. Neither request that supplied a string instead of an integer left a tool span. Lowering the threshold would still miss both. ([Running the official example alerts on these traces](#running-the-official-example-alerts-on-these-traces))
3. **When token usage spikes, check for repeated calls.** The second request with a string argument triggered 13 model calls and used 117,721 tokens. Long successful conversations can cross a threshold too. Check the errors on chat spans. ([Reconcile token totals](#reconcile-token-totals))
4. **Check successful and failed conversations before choosing a threshold.** The two requests with a string argument used 48,859 and 117,721 tokens. If each were the only request in its conversation, only the second would exceed 100,000 tokens.
5. **Check alert state and message delivery separately.** Repeated matches within the one-hour lookback kept one alert active per rule. The test had no notification action. ([How the rules actually fire](#how-the-rules-actually-fire))
6. **Start with the default traces for tokens and latency.** The default hash lets you group spans by conversation. If you need the actual conversation ID, review access first. You can record that ID without also collecting names or message content. ([What the traces record](#what-the-traces-record), [The prebuilt dashboard](#the-prebuilt-dashboard))

## What the traces record

By default, [Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces) records a trace for each conversation round. Each span in that trace describes one operation, such as an agent run, model call or tool call, including its duration and status. I queried `traces-agent_builder.otel-notes-96` for the test space.

| Span | `span.name` | What to look at |
| --- | --- | --- |
| Conversation round, agent run | `invoke_agent ...` | Check `attributes.elastic.inference.span.kind`. A value of `CHAIN` marks a round and `AGENT` marks an agent execution |
| Model call | `chat <model>` | `attributes.gen_ai.usage.input_tokens`, `output_tokens`, model, `status.code` |
| Tool call | `execute_tool ...` | `status.code`, `status.message`, duration |

To [select a conversation round](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard), combine `span.name LIKE "invoke_agent *"` with `attributes.elastic.inference.span.kind == "CHAIN"`. The name alone also matches agent executions. The kind alone also matches operations such as title generation.

What can you tell from a new space with the defaults in place? The [trace settings](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces) let you control these details separately.

- **Message content** is off by default. We kept no record of the `attributes.gen_ai.input.messages` value from this test. Separate switches control user prompts, model responses, system instructions and tool call details.
- **Tool names** remain visible for built-in tools. All custom tools share the name `execute_tool custom` by default. Enabling `agentBuilder:tracing:includeRealNames` separates them by name. It can also expose tool definitions and descriptions, agent and workflow names, and conversation titles.
- **Conversation IDs** appear as stable 16-character hashes by default. To record the actual UUID, use `agentBuilder:tracing:includeRealIds`. This also affects agent and workflow IDs. A separate setting, `agentBuilder:tracing:includeUserData`, controls user IDs and usernames.

[Starting in 9.5.5](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces), each space has its own settings. Changes apply from the next conversation round and leave previously recorded hashes in place. Anyone with read access to the data stream can see what you collect. Before changing these settings, review which roles have `read` and `view_index_metadata` on the data stream.

In this test, the trace stream included calls from `ai.agent` but not the judge calls from `ai.prompt`. Start with the [workflow step records](../10-rag-evaluation/#cost) when reconciling usage across steps. Avoid counting the same call twice.

<span id="seeing-run-cost"></span>

## Reconcile token totals

The saved query with a three-day lookback counted 146 agent runs (`invoke_agent`, AGENT), 352 Claude Haiku 4.5 chat spans, 110 Gemini 3.1 Flash-Lite chat spans and 184 tool spans. It counted no error spans.

[Model input can include previous turns and tool results](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/monitor-usage). A single question can trigger several model calls. The query sums input and output tokens by conversation for chat spans in the selected window. For conversations already in progress when the window opened, the total excludes earlier calls.

```esql
FROM traces-agent_builder.otel-notes-96
| WHERE @timestamp > NOW() - 3 days
| WHERE `span.name` LIKE "chat *"
| STATS input_tokens = SUM(TO_LONG(attributes.gen_ai.usage.input_tokens)),
        output_tokens = SUM(TO_LONG(attributes.gen_ai.usage.output_tokens)),
        chats = COUNT(*)
    BY attributes.gen_ai.conversation.id
| EVAL total_tokens = input_tokens + output_tokens
| STATS convs = COUNT(*), max_total = MAX(total_tokens), p50 = PERCENTILE(total_tokens, 50), max_chats = MAX(chats)
```

The final `convs` count is the number of groups by conversation ID. [Rows without an ID form a single NULL group](https://www.elastic.co/docs/reference/query-languages/esql/esql-null-values). Count the chat spans missing an ID separately and exclude that group from the conversation count.

A [separate total](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/search/agent-traces/queries.console) across 462 chat spans gave 3,051,226 input and 65,256 output tokens, or 3,116,482 in all. The total matched the workflow records for 146 `ai.agent` runs. Without the individual call IDs, we cannot verify that both sources counted each call exactly once.

The [archived summary](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/results/ech-9.6.0.json) lists 146 agent executions and 150 rows in the token totals grouped by conversation ID. Its maximum of 117,721 tokens also appears in the second request with a string argument. The original trace stream was unavailable on December 19. We could not match the conversation IDs or establish that the median of 20,217.5 tokens describes successful conversations. Exclude that figure when setting a threshold. Group new measurements by outcome over one fixed window.

## Failing on purpose

The earlier count showed no spans marked as errors. The [failure test](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/error-tests.console) used two ES\|QL tools, an agent restricted to those tools and five requests through the converse API. The instructions told the agent to call the specified tool once and leave its arguments unchanged.

The two requests with a string argument had identical inputs. Neither supplied the [`conversation_id` used to continue an existing conversation](https://www.elastic.co/docs/api/kibana/operation/operation-post-agent-builder-converse). The archived summary does not show which conversation ID each request received.

```json
POST kbn:/s/notes-96/api/agent_builder/tools
{"id": "notes96.err_missing_index", "type": "esql",
 "description": "A check tool. Call it when the user asks for a check.",
 "configuration": {"query": "FROM notes-96-missing | LIMIT 3", "params": {}}}

POST kbn:/s/notes-96/api/agent_builder/tools
{"id": "notes96.err_typed", "type": "esql",
 "description": "Returns n manual section IDs. n is an integer.",
 "configuration": {"query": "FROM notes-96-sec | LIMIT ?n | KEEP sid",
   "params": {"n": {"type": "integer", "description": "Number to return (integer)"}}}}
```

| Failure | API response | Agent span | Tool span | Chat spans | Tokens |
| --- | --- | --- | --- | --- | --- |
| Tool reads a missing index (twice) | Unverified | Ok | Error, `status.message: tool_error` | All 3 Ok | About 19,700 each |
| String `"다섯"` ("five") for an integer (first run) | Unverified | Ok | None | 4 of 6 Error | 48,859 |
| String `"다섯"` ("five") for an integer (second run) | 500 | Error | None | 12 of 13 Error | 117,721 |
| A connector that does not exist | 404 | No trace | | | |

The [run summary](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/results/ech-9.6.0.json) shows where to look for each failure.

1. **Both missing-index lookups** produced a tool span with status Error and `status.message` set to `tool_error`. The agent span was Ok in both cases.
2. **The two requests with a string argument** had identical inputs and different outcomes. The first recorded `Failed parsing arguments for notes96_err_typed` on a chat span while the agent span showed Ok. The second recorded errors on 12 of 13 model calls and ended with HTTP 500. The summary omits the individual error messages for that request, so we cannot confirm that the cause was the same. Neither request left a tool span. The model call counts cannot tell us how many times the tool retried.
3. **The request for an unknown connector** returned HTTP 404. No trace was found for this request. The caller’s response establishes the HTTP failure. How far execution got inside the agent remains unverified.

### Match an error to one request

Suppose the first question in a conversation produces one argument error and the second succeeds. Both rounds share a conversation ID. The conversation total still includes the earlier error. If only the second question fails, the total is still one. Leave the second request unclassified until you can identify which round produced the error.

1. Open **View Trace** for the response in [Agent Chat](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces). If you use raw data, select the chat and tool spans with that round’s [`trace_id`](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard). Exclude errors from other rounds.
2. If an argument failed to parse in that round, compare the input recorded by the caller with the type the tool expects. If the tool returned the section you needed, [check whether it reached the model input](../12-context-metrics/). The defaults omit tool results, so `Ok` alone cannot tell you what the tool returned.
3. If you find no trace, start with the caller’s request and response. Then check the data stream for the space where the agent ran, your read privileges and the [collection settings](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces). Starting in 9.5.5, if Agent Builder cannot read the settings, it skips tracing that round and logs an error on the Kibana server. Whether this happened in the 404 case is unverified.

The two requests with a string argument account for 16 chat span errors, four in the first request and 12 in the second. That count cannot tell you how many users were affected.

## Running the official example alerts on these traces

The table compares three example filters with the [original diagnostic queries](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/search/agent-traces/queries.console). I previously wrote that I ran the examples unchanged and caught two tool errors. The diagnostic queries reported counts before filtering. Both installed rules used different thresholds from the examples. The token rule also combined input and output differently.

| Example | Condition | On these traces |
| --- | --- | --- |
| Tokens per conversation | One conversation above 256,000 tokens | Does not apply. The maximum was 117,721 |
| Agent error rate | `executions >= 20 AND error_rate > 0.1` | One error in four runs gives 0.25 but fails the minimum of 20 runs |
| Tool failures | `failures > 5` for the same `span.name` | Two failed lookups fall below the threshold. Neither request with a string argument left a tool span to count |

The documentation also explains what these filters miss. The agent error rate does not count errors the agent handled and returned as a normal response, and 256,000 is an example value. Agent Builder compacts long conversations, so going past it is not a failure.

The [caveat in the official example](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts) limits Error on `execute_tool` to parameter and schema validation failures, but the documentation marks that caveat as applying to Stack 9.5. The 9.6.0 summary records `tool_error` for the two missing-index lookups and no tool span for either malformed argument. I found no documentation of which errors set Error in 9.6, and the original spans are unavailable. Check which stage records the error in your deployment.

The query counts errors per conversation, but its final filter tests **only the token total**. [Outside a rule](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts), match the rule’s time window with the Kibana time picker or an `@timestamp` filter.

```esql
FROM traces-agent_builder.otel-notes-96
| WHERE `span.name` LIKE "chat *"
| STATS total_tokens = SUM(TO_LONG(attributes.gen_ai.usage.input_tokens) + TO_LONG(attributes.gen_ai.usage.output_tokens)),
        llm_errors = SUM(CASE(status.code == "Error", 1, 0))
    BY attributes.gen_ai.conversation.id
| WHERE total_tokens > 100000
```

Replacing the last line with `WHERE llm_errors > 0` returns one row per conversation ID with a chat span error. For example, if two questions in the same conversation both produce errors, the query returns one row for that conversation. Other model errors would qualify too. Check the message for the affected round before classifying an argument error. We did not install this variant as a rule.

### When a token count is missing

Before lowering the threshold, check how many chat spans have both token counts. The rule above adds input and output for each call, then sums the results. If the output is [`NULL`](https://www.elastic.co/docs/reference/query-languages/esql/esql-null-values), the rule drops that call’s input from the total too. The earlier diagnostic query sums each field separately.

[We tested both formulas twice on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/blob/5d2d67519cfddb1da47e4d76d30069eb37827629/labs/editorial-103/policies-and-tokens/tokens.py) with two synthetic calls in one conversation. The first had 60,000 input tokens and 10,000 output tokens. The second had 40,000 input tokens. With its output missing, the rule’s formula gave us 70,000 tokens. Summing each field first gave us 110,000, enough to exceed 100,000 even without the missing value. With the second output recorded as zero, both totals were 110,000. With one output token, both were 110,001.

**The actual total is unknown.** Only the field-by-field sum of 110,000 exceeds the threshold in the missing-output case. The missing output could add more. For example, if the second call produced 5,000 tokens, the total would be 115,000. Don’t substitute zero for a missing count. If an entire call is missing, both formulas can agree and still undercount. We tested the arithmetic only. The archived summary cannot tell us whether any of the original calls lacked a token count.

## How the rules actually fire

The [rules installed on ECH](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/search/agent-traces/rules.console) used `failures > 0` per `span.name` and `total_tokens > 100000` per conversation. Custom tools share a name by default. Suppose each of two tools fails three times. Grouping them under one name yields six errors and crosses the example threshold of five. Counting each separately leaves both below it. This is a hypothetical example. Both rules checked the previous hour every minute and grouped alerts by row (`groupBy: row`). Neither had a notification action.

We [tested the filters twice on fresh local 9.6.0 Basic nodes](https://github.com/Munsik/engineering-notes/tree/8a13c5dca4f4746a3d72ebc6ebce3940782968dc/labs/editorial-103/trace-thresholds) using synthetic inputs. With 0, 2, 5 and 6 errors under one tool name, `> 5` returned one row only for 6. The `> 0` filter returned one row each for 2, 5 and 6. Two errors in 20 executions equaled 10% and failed the strict rate test. Three passed. This ran only the ES|QL filters. It did not reproduce historical conversations or Kibana alerts.

```json
POST kbn:/s/notes-96/api/alerting/rule/notes-96-tool-fail
{"rule_type_id": ".es-query", "consumer": "stackAlerts", "name": "notes-96 tool failures per tool",
 "schedule": {"interval": "1m"}, "actions": [],
 "params": {"searchType": "esqlQuery",
   "esqlQuery": {"esql": "FROM traces-agent_builder.otel-notes-96 | WHERE `span.name` LIKE \"execute_tool *\" AND status.code == \"Error\" | STATS failures = COUNT(*) BY `span.name` | WHERE failures > 0"},
   "timeField": "@timestamp", "timeWindowSize": 1, "timeWindowUnit": "h",
   "size": 0, "threshold": [0], "thresholdComparator": ">", "groupBy": "row"}}
```

[ES\|QL rules](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts) have no option to exclude matches from a previous run. With overlapping windows, I compared the event log with the alert documents to see how often a row matched and how many alerts opened.

- In the first five runs, each rule logged `new-instance` once and `active-instance` five times.
- There was one alert document per instance, and `kibana.alert.consecutive_matches` rose to 5. The tool failure rule's instance ID was `execute_tool custom`, and the tokens-per-conversation rule's was the conversation hash.
- Each rule opened one alert. If it matched every minute and scheduled an action on every run, each rule would have 60 opportunities to act in an hour. Only delivery records could show how many messages arrived.
- The alert reason text counts matching rows. The 2 tool failures were grouped into one row, so the reason said 1. Read the failure count from `failures` in the query result. We did not test whether an action message would display that value.

On December 19 we [recounted the retained events](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/search/agent-traces/results/recheck-9.6.0.json) by rule ID in ECH 9.6.0. From 00:46 up to but excluding 01:43 UTC on December 15, the tool rule recorded 53 active events and the token rule recorded 54. Each opened once and recovered once. The alert documents matched the [original record](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/results/ech-9.6.0.json) to the millisecond.

For the tool rule, the last error occurred at 00:39:57 UTC. The alert opened at 00:47 and ended at 01:40:05.921. The recovery event was logged at 01:40:06.908. Use the alert start and end fields to measure how long the alert stayed open. The 987 ms difference between the two timestamps cannot tell you how long a notification took to arrive. We configured no notification action.

If each failure needs a response, reconcile source event IDs with delivery receipts. Sending only on status changes can hide errors folded into an open alert. Sending on every run can repeat the same error. A lookback shorter than the check interval leaves gaps.

## The prebuilt dashboard

Install the [overview dashboard](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard) in each space under GenAI Settings → Agent Builder Traces. I used `[Elastic] Agent Builder Overview` to examine the period from December 14, 2026 at 12:00 UTC to December 15 at 01:00 UTC.

![Top of the Agent Builder Overview dashboard. It shows 3,255,634 input tokens, 66,821 output tokens, 487 LLM requests, and token trends by model.](../../../../assets/search/agent-traces-dashboard-tokens.jpg)

The [dashboard summary](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/results/ech-9.6.0.json) counted 487 model requests. Across 150 conversation rounds, it showed a mean latency of 6.40 seconds, p95 of 8.05 seconds and a maximum of 49.40 seconds. A single conversation can contribute multiple rounds. We lack the individual durations needed to recompute p95. Collect per-round durations for the same window before setting a production threshold. In a [synthetic counterexample](https://github.com/Munsik/engineering-notes/blob/0746ab75ba92f75aa474564830df88f046c0ea04/labs/editorial-103/observations/README.md), counting each conversation once gave a p95 of 9.5 seconds. Counting all 119 rows, including 20 copies of the slowest conversation’s duration, gave 10 seconds. Confirm the unit before interpreting a change in p95.

The 462 chat spans above cover a different window. Only 20 log records remain, in four groups by trace ID. Subtracting the totals cannot measure missing calls.

A [separate ES\|QL test](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation) checked the counting method on seven synthetic records. Over the first three minutes both streams counted three events, yet A contained x, y, z and B contained x, x, z. Extending the window by one minute included B’s y at the earlier boundary, bringing B to four. Reversing the order gave the same result. These are synthetic events. For actual calls, align the start-inclusive, end-exclusive interval and compare the frequency of each corresponding call ID.

![The Agent Execution and Tool areas of the same dashboard. Agents appear as hashes starting with custom-, and the tool panel shows 2 errors out of 186 tool spans, a 98.9% success rate.](../../../../assets/search/agent-traces-dashboard-agent-tool.jpg)

Tokens, latency and tool errors are easy to see at a glance. Some things are not.

- **This view did not show model or agent error counts.** Neither the maximum agent duration of 48.57 seconds nor a spike in token usage would explain why the second request with a string argument returned HTTP 500.
- **`custom-<hash>` is an anonymized custom agent ID.** It lets you group runs by agent. Enabling name collection leaves existing IDs unchanged.
- **The 98.9% tool success rate covers 186 tool spans.** The dashboard counted 184 successes and two errors. Both requests with a string argument fell outside the denominator because neither left a tool span.

In a [separate aggregation test](https://github.com/Munsik/engineering-notes/tree/92c332d5ee3831033e163d797d6347004583e1fa/labs/editorial-103/windows-and-turns), we indexed three synthetic turns in Elasticsearch 9.6.0. Grouping by conversation ID yielded two groups when the second turn continued the first conversation and three when every turn started a new one. Omitting the second ID left two groups and one unclassified turn. Both runs agreed. Record how many turns lack IDs alongside the total number of turns. This test cannot recover the number of distinct conversations in the earlier dashboard.

If you see no tool errors on the dashboard, see the [key takeaway](#key-takeaway) for the next records to check.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If no tool alert fired, open the trace for that question and look for errors before the tool call.**

Two tool errors fell below the example cutoff of more than five. Both requests with a string argument had chat errors and no tool span. Lowering the tool threshold would miss both. Use the round’s `trace_id` to collect its chat and tool spans. Exclude errors from other rounds in the same conversation. If the trace is missing, compare the caller’s request and response first. If you cannot identify the round, leave the cause open. If the tool returned the requested section, check whether it reached the model.

</aside>

| Decision | Guide |
| --- | --- |
| What to record | Start with tokens, latency, model and status. If you need content, check read access first and collect only the fields you need in that space |
| Token usage | Sum `gen_ai.usage` on chat spans. `ai.agent` runs matched workflow usage. This test found `ai.prompt` calls only in workflow step records |
| Failure alerts | A token cutoff can miss failures with lower usage. After changing a rule, replay successful and failing requests to check for false positives and missed failures |
| Thresholds | Check false alarms and missed failures against labeled conversations. Do not use the official example values (256,000, 20 runs) as they are |
| Rule settings | Repeated matches for the same row kept one alert active in this test. Check action settings and delivery records separately |
| Missing trace | Check the caller’s logs for the 404 response to the unknown connector |
| Dashboard | For usage and latency. Catch model call errors and agent errors with separate rules |
