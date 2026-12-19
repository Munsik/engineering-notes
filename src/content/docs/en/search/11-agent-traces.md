---
title: "Detecting Agent Builder failures with tool and chat spans"
description: "In the 9.6.0 tests, tool execution errors appeared on tool spans and malformed arguments only on chat spans. Check caller logs for rejected requests with no trace."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 11. Agent traces and alerts
  order: 11
---

Agents fail quietly. When a tool returns an error, the agent reads it, answers "I couldn't find it", and the response code is 200. When the model builds bad tool arguments, it retries on its own a few times and ends after spending tokens.
The evaluation in [10](../10-rag-evaluation/) measures quality with a fixed question set, but the failures and cost from real user questions only show up in the run records.
Agent Builder writes an OpenTelemetry trace for every run. Below I used the traces from the evaluation runs in 10, plus traces from runs I made fail on purpose, to check alert rules and the dashboard.

:::note[Scope]
- According to the official documentation, trace settings apply per space from 9.5.5, and the privacy settings that record conversation titles and user details were added in 9.6. Official documentation rechecked in December 2026 ([Collect traces](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces), [Create alerts](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts), [Traces overview dashboard](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard)).
- Measured on Elastic Cloud Hosted 9.6.0. I left the trace settings of a new space at their defaults.
- Test definitions and results are in [`labs/search/agent-traces/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/agent-traces). The normal runs are the evaluation runs in [`labs/search/rag-eval/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/rag-eval).
:::

[Key takeaway](#key-takeaway)

## Takeaways

Here is what the results mean for monitoring agents in production. The evidence is in the sections below.

1. **The response code does not tell you that an agent failed.** When a tool failed reading a missing index, the API returned 200, the agent span was Ok, and the agent answered "the index does not exist". To know about failures, look at span status in the traces, not at responses. ([Failing on purpose](#failing-on-purpose))
2. **A tool span alert alone is not enough. Add an alert on chat spans.** Each kind of failure landed in a different place. A runtime tool error showed on the tool span, an error from bad tool arguments showed only on chat spans, and a rejected request left no trace at all. The official tool failure example caught the runtime error but missed both argument errors. A tool span alert plus alerts on chat span errors and tokens per conversation covers both failures that reach the traces. Look for rejected requests in the caller's logs. ([Running the official example alerts on these traces](#running-the-official-example-alerts-on-these-traces))
3. **Tokens are both a cost and a failure signal.** The conversation that failed on bad arguments called the model 13 times and used close to six times the median of all 150 conversations (20,218). One tokens-per-conversation alert catches both runaway cost and repeated failure. Traces were also enough to count cost: the chat span token totals matched the agent usage in the workflow records exactly. ([Seeing run cost](#seeing-run-cost))
4. **Do not use the official example thresholds as they are.** The 256,000 tokens per conversation and 20 runs conditions never fired in this lab. Measure the token distribution of normal conversations in your own environment first and set the threshold at a few times that.
5. **How often you get notified depends on the time window and action frequency, not on the query.** The same row continued the same alert instead of creating a new one, and the alert recovered only after the 1-hour time window passed. If you notify only on status change, a repeat of the same failure within that hour goes unnoticed. If you need to hear about every failure, put the failure count in the message and notify on every run, or shorten the time window. ([How the rules actually fire](#how-the-rules-actually-fire))
6. **Default traces are good for cost and latency, and stop there.** With the default settings, prompts are not recorded, agents and tools you created show as `custom` instead of their names, and IDs are hashes. The prebuilt dashboard has no panel for model call errors either. To go from an alert to the actual conversation and find the cause, you have to turn on name and ID recording. If you also turn on content recording, read access to the data stream becomes read access to conversations, so decide privileges first. ([What the traces record](#what-the-traces-record), [The prebuilt dashboard](#the-prebuilt-dashboard))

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

Calls from the Workflows `ai.prompt` step did not appear in this data stream. In 10 I called Sonnet 5 hundreds of times as a judge, and there was not a single Sonnet 5 chat span. Agent runs called through the `ai.agent` step do appear. Count judge cost from the workflow step execution records, not from traces (see [Cost](../10-rag-evaluation/#cost) in 10).

## Seeing run cost

Three days of evaluation traces had 146 agent runs (`invoke_agent`, AGENT), 352 Claude Haiku 4.5 chat spans, 110 Gemini 3.1 Flash-Lite chat spans and 184 tool spans, with no error spans.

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

That came to 3,051,226 input and 65,256 output tokens, exactly the same as summing the `ai.agent` usage in the workflow step execution records for the same runs. Traces alone are enough to count agent cost.

Across 150 conversations, the median was 20,218 tokens and the maximum 117,721. One conversation called the model up to 13 times. The maximum is a failure I made on purpose, described below. A normal conversation calls the model a little over three times on average and ends. The failed conversation repeated the same step more than ten times and used six times the tokens. That is why a cost alert also works as a failure alert.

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

The official documentation gives four example ES\|QL rules for traces and says they are "a starting point, not validated rules". I ran three of them as written against the traces above.

| Example | Condition | On these traces |
| --- | --- | --- |
| Tokens per conversation | One conversation above 256,000 tokens | Does not apply. The maximum was 117,721 |
| Agent error rate | `executions >= 20 AND error_rate > 0.1` | The failing agent had 1 Error in 4 runs (0.25). Below the 20-run condition, so it did not fire |
| Tool failures | More than 5 `execute_tool` spans with Error | Catches only the 2 missing-index failures. Misses both argument errors because they have no tool span |

The documentation states some limits itself. The agent error rate does not count errors the agent handled and returned as a normal response, and 256,000 is an example value. Agent Builder compacts long conversations, so going past it is not a failure.

The documentation's description of the tool failure example did not match what I measured on 9.6.0. It says, as of 9.5, that "Error on an `execute_tool` span is set only for argument and schema validation errors, not for errors the tool catches and returns as its result". On 9.6.0 I saw the opposite. A runtime error (the missing index) was recorded as Error, and an argument error produced no tool span at all. Whether the behavior changed in 9.6, or whether the documentation's validation errors refer to a different case, is unverified. Either way, an alert that only looks at tool spans misses argument errors.

So I add an alert on chat spans to the tool span alert. The tool span alert catches runtime errors, and chat spans catch argument errors. Both argument-error conversations left chat span Errors (4 and 12), and the abnormally high token counts came from the same conversations.

```esql
FROM traces-agent_builder.otel-notes-96
| WHERE `span.name` LIKE "chat *"
| STATS total_tokens = SUM(TO_LONG(attributes.gen_ai.usage.input_tokens) + TO_LONG(attributes.gen_ai.usage.output_tokens)),
        llm_errors = SUM(CASE(status.code == "Error", 1, 0))
    BY attributes.gen_ai.conversation.id
| WHERE total_tokens > 100000
```

100,000 is a lab value. Look at the token distribution of normal conversations first (here the median was 20,000) and set the threshold at a few times that. Change the `WHERE` condition to `llm_errors > 0` to catch any conversation that had a failed model call, whatever its token count.

## How the rules actually fire

I made Elasticsearch query rules from the tool failure and tokens-per-conversation queries: a 1-hour time window, a 1-minute check interval, one alert group per row (`groupBy: row`) and no actions.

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
- The same row did not create a new alert. The same alert stayed active. How many notifications go out depends on the action frequency. Sending only on status change sends one. Sending on every run sends 60 in an hour.
- The alert reason text counts matching rows. The 2 tool failures were grouped into one row, so the reason said 1. To see the failure count, put the `failures` value from the query result into the action message.

I also checked recovery. The last tool error span was at 00:39:57. The tool failure alert started at 00:47, logged `active-instance` 53 times, and recovered at 01:40:05, on the first run after the error left the 1-hour time window. The tokens-per-conversation alert recovered a minute later. The time window is how long an alert stays open. If you notify only on status change, one failure keeps the alert open for an hour and then closes it, and if the same failure happens again in that hour, the same alert continues without a new notification. If you need to know about every new failure, status changes are not enough. Put the failure count in the message and notify on every run, or use a shorter time window. As the official documentation explains, a time window shorter than the check interval leaves gaps between runs, so do not set the two too close.

## The prebuilt dashboard

In GenAI Settings, under Agent Builder Traces, you can install the `[Elastic] Agent Builder Overview` dashboard per space. I looked at the same period on the dashboard.

![Top of the Agent Builder Overview dashboard. It shows 3,255,634 input tokens, 66,821 output tokens, 487 LLM requests, and token trends by model.](../../../../assets/search/agent-traces-dashboard-tokens.jpg)

Tokens and request counts are a little higher than the query above because they include the Sonnet 5 calls from the failure tests (462 chat spans plus 21 Claude Sonnet 5 and 4 Gemini 3.5 Flash-Lite during the failure tests). Across the 150 conversations, processing time averaged 6.40 seconds, with a p95 of 8.05 seconds and a maximum of 49.40 seconds.

![The Agent Execution and Tool areas of the same dashboard. Agents appear as hashes starting with custom-, and the tool panel shows 2 errors out of 186 tool spans, a 98.9% success rate.](../../../../assets/search/agent-traces-dashboard-agent-tool.jpg)

Tokens, latency and tool errors are easy to see at a glance. Some things are not.

- **There are no panels for model call errors or agent errors.** The two argument errors and the run that ended in a 500 did not show as errors on the dashboard. You can only guess from the 48.57-second maximum agent duration and the spikes in the token chart.
- **Agents appear as `custom-<hash>` instead of their names.** This comes from the default privacy settings. With several agents, keep a table that maps hashes to agents, or decide whether to turn on name recording.
- **The 98.9% tool success rate does not know about argument errors.** A failure that never produced a tool span is in neither the numerator nor the denominator.

Use the dashboard for cost and latency, and catch failures separately with the tool span and chat span rules above.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Monitor chat spans alongside tool failures.**

In the 9.6.0 test, invalid arguments left no tool span. Reconcile calls with traces and check the caller’s rejection logs if the trace is absent.

</aside>

| Decision | Guide |
| --- | --- |
| What to record | Structure only by default (tokens, latency, model, status). Turn on content recording per space, and decide who can read the data stream first |
| Cost | Sum `gen_ai.usage` on chat spans. `ai.agent` runs matched workflow usage. `ai.prompt` calls are not in traces, so count them from workflow step records |
| Failure alerts | Tool span Error alone misses argument errors. Look at chat span Error and tokens per conversation together |
| Thresholds | Measure the token distribution of normal conversations first and use a few times that. Do not use the official example values (256,000, 20 runs) as they are |
| Rule settings | ES\|QL rules have no exclusion of previous matches. The same row continues the same alert, so set the number of notifications with the action frequency |
| Failures with no trace | Rejected requests (404 and similar) produce no trace. Look in the caller's logs |
| Dashboard | For cost and latency. Catch model call errors and agent errors with separate rules |
