---
title: "Detecting Agent Builder failures with tool and chat spans"
description: "In the 9.6.0 tests, tool execution errors appeared on tool spans and malformed arguments only on chat spans. Check caller logs for rejected requests with no trace."
translatedFrom: dc1315a60b6ccb554ac97d5e5a2aeec546ab94f7
sidebar:
  label: 11. Agent traces and alerts
  order: 11
---

An agent says it found nothing and returns HTTP 200. Was the result empty, or did argument validation fail before the tool ran? Complement the [fixed evaluation set](../10-rag-evaluation/) by tracing one live request.

:::note[Correction · December 19, 2026]
The earlier text described 60 deliveries per hour. No notification action was attached. The [run records](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json) establish when an alert opened, remained active and recovered. They cannot establish a delivery count. I also separated token counts from billed cost and removed the attribution of a difference between two time windows to particular models.
:::

:::note[Scope]
- According to the official documentation, trace settings apply per space from 9.5.5, and the privacy settings that record conversation titles and user details were added in 9.6. Official documentation rechecked in December 2026 ([Collect traces](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces), [Create alerts](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts), [Traces overview dashboard](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard)).
- Measured on Elastic Cloud Hosted 9.6.0. I left the trace settings of a new space at their defaults.
- Test definitions and results are in [`labs/search/agent-traces/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/agent-traces). The normal runs are the evaluation runs in [`labs/search/rag-eval/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/rag-eval).
:::

[Key takeaway](#key-takeaway)

<span id="takeaways"></span>

## Which failures left traces and triggered alerts

1. **The response code does not tell you that an agent failed.** When a tool failed reading a missing index, the API returned 200, the agent span was Ok, and the agent answered "the index does not exist". To know about failures, look at span status in the traces, not at responses. ([Failing on purpose](#failing-on-purpose))
2. **Distinguish a recorded error from a matching alert query.** Two failed lookups left tool spans. The example requires more than five errors under the same name. Neither argument error left a tool span, so lowering the threshold cannot recover them. ([Running the official example alerts on these traces](#running-the-official-example-alerts-on-these-traces))
3. **When token usage spikes, check for repeated calls.** One conversation with invalid arguments made 13 model calls and used 117,721 tokens. Long successful conversations can cross a threshold too. Check the chat span errors. ([Reconcile token totals](#reconcile-token-totals))
4. **Check successful and failed conversations before choosing a threshold.** The two argument errors used 48,859 and 117,721 tokens. A cutoff above 100,000 would miss one of them.
5. **Check alert state and message delivery separately.** Repeated matches within the one-hour lookback kept one alert active. The test had no notification action. ([How the rules actually fire](#how-the-rules-actually-fire))
6. **Use default traces to inspect tokens and latency.** With the default settings, prompts are not recorded, agents and tools you created show as `custom` instead of their names, and IDs are hashes. The prebuilt dashboard has no panel for model call errors either. To go from an alert to the actual conversation and find the cause, you have to turn on name and ID recording. If you also turn on content recording, read access to the data stream becomes read access to conversations, so decide privileges first. ([What the traces record](#what-the-traces-record), [The prebuilt dashboard](#the-prebuilt-dashboard))

## What the traces record

Traces go to the `traces-agent_builder.otel-<space id>` data stream, one per space. Collection is on by default. One conversation round is one trace, and the agent run, model calls and tool calls inside it are spans.

| Span | `span.name` | What to look at |
| --- | --- | --- |
| Conversation round, agent run | `invoke_agent ...` | `status.code`, duration, agent ID |
| Model call | `chat <model>` | `attributes.gen_ai.usage.input_tokens`, `output_tokens`, model, `status.code` |
| Tool call | `execute_tool ...` | `status.code`, `status.message`, duration |

You can also split span types with `attributes.elastic.inference.span.kind` (`AGENT`, `LLM`, `TOOL`, `CHAIN`).

With the default settings, only the structure is recorded. This is what I saw in a new space.

- Prompts and responses: `attributes.gen_ai.input.messages` was an empty `"[]"`. User questions, model responses, the system prompt, and tool arguments and results are recorded only after you turn on Advanced privacy settings in GenAI Settings.
- Names: agents and tools I created were recorded as `invoke_agent custom` and `execute_tool custom`. To split errors by tool, you have to turn on `agentBuilder:tracing:includeRealNames`.
- IDs: conversation IDs and agent IDs are recorded as hashes (`custom-46e8...`). That is enough to group spans from the same conversation, but to get from an alert to the actual conversation you need `agentBuilder:tracing:includeRealIds`.

These defaults match the setting defaults in the Kibana source code (`agent_builder/server/ui_settings.ts`, 9.6.0). The settings apply per space. Turning on content recording in one space leaves other spaces off, and some space may already have it on, so check each space. Once content recording is on, anyone who can read the data stream can read prompts and responses, so decide index privileges before you turn it on.

In this test, the trace stream included calls from `ai.agent` but not the judge calls from `ai.prompt`. Start with the [workflow step records](../10-rag-evaluation/#cost) when reconciling usage across steps. Avoid counting the same call twice.

<span id="seeing-run-cost"></span>

## Reconcile token totals

The saved query with a three-day lookback counted 146 agent runs (`invoke_agent`, AGENT), 352 Claude Haiku 4.5 chat spans, 110 Gemini 3.1 Flash-Lite chat spans and 184 tool spans. It counted no error spans.

For tokens, sum `gen_ai.usage` on the chat spans.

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

The query above computes conversation statistics. A [separate total](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/queries.console) across 462 chat spans gave 3,051,226 input and 65,256 output tokens, or 3,116,482 in all. This matched the recorded `ai.agent` usage. We did not check a bill.

The [archived summary](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json) lists 146 agent executions but 150 conversations. Its maximum of 117,721 tokens also appears in an invalid-argument test. The original trace stream was unavailable on December 19. We could not match the conversation IDs or establish that the median of 20,217.5 tokens describes successful conversations. Exclude that figure when setting a threshold. Group new measurements by outcome over one fixed window.

## Failing on purpose

The normal runs had no errors, so I made three kinds of failure. I created two ES\|QL tools and one agent that uses only those tools, and called it five times through the converse API.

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
| Tool reads a missing index (twice) | 200 | Ok | Error, `status.message: tool_error` | All 3 Ok | About 19,700 each |
| String `"다섯"` ("five") for an integer (first run) | 200 | Ok | None | 4 of 6 Error | 48,859 |
| String `"다섯"` ("five") for an integer (second run) | 500 | Error | None | 12 of 13 Error | 117,721 |
| A connector that does not exist | 404 | No trace | | | |

The three failures show up in the traces in completely different ways.

1. **When a tool fails while running, the tool span is Error.** The agent received the error, answered "the index does not exist", and its agent span is Ok. In the Kibana source code (`agent_builder/server/services/execution/runner/run_tool.ts`, 9.6.0), the tool span is marked Error not only when the tool throws, but also when every result the tool returns is an error result.
2. **When the model builds bad tool arguments, there is no tool span at all.** The error was recorded on the chat span as `Failed parsing arguments for notes96_err_typed`. The call was stopped while parsing arguments, before the tool ran. With the same request, one run had the model retry a few times and then answer (agent Ok), and the other ended in a 500 after 13 attempts.
3. **When the request itself is rejected, there is no trace.** The request naming a connector that does not exist returned 404 and produced no spans at all. Look for this kind of failure in the caller's logs, not in traces.

## Running the official example alerts on these traces

The table compares three example filters with the [original diagnostic queries](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/queries.console). I previously wrote that I ran the examples unchanged and caught two tool errors. The diagnostic queries reported counts before filtering. The two rules I installed used different thresholds.

| Example | Condition | On these traces |
| --- | --- | --- |
| Tokens per conversation | One conversation above 256,000 tokens | Does not apply. The maximum was 117,721 |
| Agent error rate | `executions >= 20 AND error_rate > 0.1` | One error in four runs gives 0.25 but fails the minimum of 20 runs |
| Tool failures | `failures > 5` for the same `span.name` | Two failed lookups fall below the threshold. Argument errors never enter this count because there is no tool span |

The documentation states some limits itself. The agent error rate does not count errors the agent handled and returned as a normal response, and 256,000 is an example value. Agent Builder compacts long conversations, so going past it is not a failure.

The example distinguishes validation failures from errors handled by the tool itself. In our 9.6.0 test, the missing index produced an Error on `execute_tool`. Both argument errors occurred before the tool ran, leaving no tool span. The failures occurred at different stages, so this test cannot establish a change between versions.

The two conversations had 4 and 12 chat span errors. The query below displays those counts but its final filter tests **only the token total**.

```esql
FROM traces-agent_builder.otel-notes-96
| WHERE `span.name` LIKE "chat *"
| STATS total_tokens = SUM(TO_LONG(attributes.gen_ai.usage.input_tokens) + TO_LONG(attributes.gen_ai.usage.output_tokens)),
        llm_errors = SUM(CASE(status.code == "Error", 1, 0))
    BY attributes.gen_ai.conversation.id
| WHERE total_tokens > 100000
```

Changing the last line to `WHERE llm_errors > 0` would keep both conversations. It would also include other model errors. Check the error message before classifying them. We did not install this variant as a rule.

## How the rules actually fire

The [rules installed on ECH](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/rules.console) used `failures > 0` per tool name and `total_tokens > 100000` per conversation. Both checked the previous hour every minute and grouped alerts by row (`groupBy: row`). Neither had a notification action.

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

The official documentation says ES\|QL rules have no option to exclude matches from previous runs, so the same row can be alerted on more than once when the check interval is shorter than the time window. I checked the actual behavior in the event log and the alert documents.

- In the first five runs, each rule logged `new-instance` once and `active-instance` five times.
- There was one alert document per instance, and `kibana.alert.consecutive_matches` rose to 5. The tool failure rule's instance ID was `execute_tool custom`, and the tokens-per-conversation rule's was the conversation hash.
- The first 5 runs created one alert. A match every minute with actions scheduled on every run would give 60 opportunities in an hour. Only delivery records can establish how many messages arrived.
- The alert reason text counts matching rows. The 2 tool failures were grouped into one row, so the reason said 1. To see the failure count, put the `failures` value from the query result into the action message.

On December 19 we [recounted the retained events](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/search/agent-traces/results/recheck-9.6.0.json) by rule ID in ECH 9.6.0. Between 00:46 and 01:43 UTC on December 15, the tool rule recorded 53 active events and the token rule recorded 54. Each opened once and recovered once. The alert documents matched the [original record](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json) to the millisecond.

For the tool rule, the last error occurred at 00:39:57 UTC. The alert opened at 00:47 and ended at 01:40:05.921. The recovery event was logged at 01:40:06.908. Use the alert start and end fields to measure how long the alert stayed open. The 987 ms difference between the two timestamps cannot tell you how long a notification took to arrive. We configured no notification action.

If each failure needs a response, reconcile source event IDs with delivery receipts. Sending only on status changes can hide errors folded into an open alert. Sending on every run can repeat the same error. A lookback shorter than the check interval leaves gaps.

## The prebuilt dashboard

In GenAI Settings, under Agent Builder Traces, you can install the `[Elastic] Agent Builder Overview` dashboard per space. The dashboard covered December 14, 2026 at 12:00 UTC through December 15 at 01:00 UTC.

![Top of the Agent Builder Overview dashboard. It shows 3,255,634 input tokens, 66,821 output tokens, 487 LLM requests, and token trends by model.](../../../../assets/search/agent-traces-dashboard-tokens.jpg)

The [dashboard summary](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json) counted 487 model requests. For 150 conversations it showed a mean latency of 6.40 seconds, p95 of 8.05 seconds and a maximum of 49.40 seconds. The individual durations needed to recompute p95 are missing. Collect durations for the same window before using that value to set a production threshold. In a [synthetic counterexample](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/trials.md), counting each conversation once gave a p95 of 9.5 seconds. Counting all 119 rows, including 20 copies of the slowest conversation’s duration, gave 10 seconds. Confirm the unit before interpreting a change in p95.

The 462 chat spans above cover a different window. Only 20 log records across four trace IDs remain. Subtracting the totals cannot measure missing calls.

A [separate ES\|QL test](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation) checked the counting method on seven synthetic records. Over the first three minutes both streams counted three events, yet A contained x, y, z and B contained x, x, z. Extending the window by one minute included B’s y at the earlier boundary, bringing B to four. Reversing the order gave the same result. These are synthetic events. For actual calls, align the start-inclusive, end-exclusive interval and compare the frequency of each corresponding call ID.

![The Agent Execution and Tool areas of the same dashboard. Agents appear as hashes starting with custom-, and the tool panel shows 2 errors out of 186 tool spans, a 98.9% success rate.](../../../../assets/search/agent-traces-dashboard-agent-tool.jpg)

Tokens, latency and tool errors are easy to see at a glance. Some things are not.

- **There are no panels for model call errors or agent errors.** The two argument errors and the run that ended in a 500 did not show as errors on the dashboard. You can only guess from the 48.57-second maximum agent duration and the spikes in the token chart.
- **Agents appear as `custom-<hash>` instead of their names.** This comes from the default privacy settings. With several agents, keep a table that maps hashes to agents, or decide whether to turn on name recording.
- **The 98.9% tool success rate does not know about argument errors.** A failure that never produced a tool span is in neither the numerator nor the denominator.

Use the dashboard for usage and latency, and catch failures separately with the tool span and chat span rules above.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Monitor chat spans alongside tool failures.**

Two tool errors fell below the example cutoff of more than five. Neither argument error had a tool span, so lowering that cutoff would miss both. Count errors before filtering. If the tool span is missing, inspect chat spans. If there is no trace, check the caller’s rejection logs.

</aside>

| Decision | Guide |
| --- | --- |
| What to record | Structure only by default (tokens, latency, model, status). Turn on content recording per space, and decide who can read the data stream first |
| Token usage | Sum `gen_ai.usage` on chat spans. `ai.agent` runs matched workflow usage. `ai.prompt` calls are not in traces, so count them from workflow step records |
| Failure alerts | Tool span Error alone misses argument errors. Look at chat span Error and tokens per conversation together |
| Thresholds | Check false alarms and missed failures against labeled conversations. Do not use the official example values (256,000, 20 runs) as they are |
| Rule settings | ES\|QL rules have no exclusion of previous matches. The same row continues the same alert, so set the number of notifications with the action frequency |
| Failures with no trace | Rejected requests (404 and similar) produce no trace. Look in the caller's logs |
| Dashboard | For usage and latency. Catch model call errors and agent errors with separate rules |
