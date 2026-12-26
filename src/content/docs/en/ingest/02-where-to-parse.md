---
title: "Where to parse logs with Logstash and Elasticsearch ingest pipelines"
description: "Check what the integration already parses. Trace failures at the stage where they occur, distinguishing a failure store, a dead letter queue and ignored fields."
translatedFrom: d86dc3d379262faac8146840bbe41aeb072f9a0a
sidebar:
  label: 02. Where to parse
  order: 2
---

One log from a device is searchable with a missing field. Another from the same device is missing altogether. Replay each original record in an isolated test stream and follow it through parsing and indexing to locate the first difference.

:::note[Scope]
- Elasticsearch, Fleet and Logstash 9.x. We checked Logstash retries and Fleet upgrade conditions on December 22, 2026.
- The failure store is GA from Stack 9.1. From 9.2, it is on by default for new `logs-*-*` data streams using the built-in `logs` template ([Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)).
- The Streams UI is generally available from Stack 9.2. This example checks data quality on existing classic streams. [Ingesting new logs into wired streams](https://www.elastic.co/docs/solutions/observability/streams/get-data-in) is marked preview from 9.2.
- We did not benchmark the parsers on identical inputs and hardware, so we cannot rank them by throughput. How to measure it yourself is in [07](../07-collector-sizing/).
- Two local runs on Elasticsearch 9.6.0 each reprocessed 60 failed documents.

[Two pipeline boundary tests](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries)
:::

[Key takeaway](#key-takeaway)

## Three places to parse

| Where | Good at | Cost and constraints |
| --- | --- | --- |
| The Agent integration's ingest pipeline | Install it and parsing, ECS mapping and dashboards come with it. Upgrading also updates the parsing | Uses CPU on Elasticsearch ingest nodes. Editing the integration directly gets overwritten on upgrade |
| `@custom` ingest pipeline | Extends the integration's parsing in a way that survives upgrades | Uses Elasticsearch CPU, as above |
| Logstash | Enrichment through external lookups, multiple outputs by condition, heavy transformations outside Elasticsearch | Separate nodes to run. You build redundancy yourself ([03](../03-no-gap-ingest/)) |

There is also the `elastic_integration` filter, which runs an integration's ingest pipeline inside Logstash ([Using Logstash with Elastic integrations](https://www.elastic.co/docs/reference/logstash/using-logstash-with-elastic-integrations)). It looks at the event's data stream, fetches the pipeline definition from Elasticsearch and runs it in Logstash. Events it processes successfully are marked so that Elasticsearch does not run their default pipeline again. Check these conditions before using it ([Elastic Integration filter plugin](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-elastic_integration)).

- It requires an active Enterprise subscription.
- Logstash 9.x requires Java 21 or later.
- The connecting account needs the `monitor`, `read_pipeline` and `manage_index_templates` privileges.
- Elasticsearch 9.2 added `created_date_millis` and `modified_date_millis` to pipeline definitions. A plugin built for an earlier Elasticsearch version may fail to build a pipeline that includes these fields. Upgrade Logstash or the plugin before Kibana.
- Only some processors are supported. Pipelines with processors not on the list, such as `inference`, cannot run. `geoip` needs a GeoIP database on the Logstash side.
- Put it as the first filter. The more you change the event before it, the higher the risk that the result differs from what Elasticsearch would have produced.

## Filling gaps with a `@custom` pipeline

Distinguish the request pipeline from the index’s [default and final pipelines](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules). In [two 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries), each stage appended its name to an empty document. Omitting the parameter gave `base → last`. Setting `pipeline=override` gave `override → last`, and `pipeline=_none` left only `last`. Check the final stage even when the default was bypassed.

Since 8.4, the default ingest pipelines that Fleet installs call a `@custom` pipeline that does not exist yet. If you never create it, nothing happens. If you create it, its processors run. Since 8.12 there are several levels by scope ([Elastic Agent data streams](https://www.elastic.co/docs/reference/fleet/data-streams)).

| Name | Applies to |
| --- | --- |
| `global@custom` | All events |
| `logs@custom` | All events of the logs type |
| `logs-nginx.integration@custom` | All logs events of one integration |
| `logs-nginx.access@custom` | One dataset |

```console
PUT _ingest/pipeline/logs-nginx.access@custom
{
  "processors": [
    {
      "set": {
        "field": "labels.site",
        "value": "dc1",
        "ignore_failure": true
      }
    }
  ]
}
```

Upgrading the integration overwrites direct edits to its managed pipeline. Use the example above only if `labels.site` is optional. If you count incidents by site, you need that field. With `ignore_failure: true`, processing continues even if `set` fails, so the report can miss incidents.

### Should processing continue after a parse error?

Suppose you extract a username with `dissect` and then classify a login event. In [Elastic’s error handling example](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/error-handling), [where you put `on_failure`](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines) determines whether classification runs after a parse error.

- If you can identify a login independently from the original message, set `event.kind` to `pipeline_error` in the `dissect` processor’s `on_failure`. Once the handler succeeds, the classification step still runs.
- If classification depends on the parsed result, leave the exception unhandled at the processor and mark the event in the pipeline’s `on_failure`. Elasticsearch skips the remaining steps in that pipeline.

In either case, if the handler succeeds and the document indexes successfully, the failure store has no record of that error. A field the parser never created also leaves no trace in [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field), which lists fields skipped during indexing. Ingest handlers cannot catch mapping conflicts that occur during indexing.

In a [separate simulation](https://github.com/Munsik/engineering-notes/tree/4cf6815698da8f344f784ed2fb2b49beec938d00/labs/editorial-103/lines-and-handlers) on an Elasticsearch 9.6.0 trial, we used the `_simulate` API to test a step that sets `continued` after `grok`. Valid input produced both a username and the marker on either path. Malformed input gave these results in both runs.

| Error handler | Continuation marker (`continued`) | Username recovered |
| --- | --- | --- |
| `grok` processor | Yes | No |
| Pipeline | No | No |

For malformed input, the marker means the `grok` processor handled the error and the next step ran. The username was still missing. Simulation cannot establish whether indexing succeeded.

Send a matching and a nonmatching message to a test stream. Start with `event.category` absent from both. For the ID that failed to parse, check that `event.kind` is `pipeline_error`. Whether the classification step added `authentication` to `event.category` tells you which path the event took.

## Where failed documents go

| Where it fails | Default behavior | How to keep it |
| --- | --- | --- |
| Unhandled ingest pipeline error | With the failure store off, Elasticsearch rejects the document. Check the item status to determine how the collector handles it. | On a data stream with the failure store enabled, check the item response for `"failure_store": "used"`. |
| String supplied for an object field | Document rejected. `ignore_malformed` cannot handle this structural error | Check the source and field type in the failure store |
| Value skipped during indexing (`ignore_above`, `ignore_malformed`) | The document is stored but the skipped value is not searchable | Recorded in the `_ignored` field. Shows as a degraded document in Data Set Quality (beta) |
| Item status 400 or 404 in the Logstash Elasticsearch output | DLQ if enabled, otherwise dropped with only a warning log | Logstash DLQ |
| Item status 409 in the Logstash Elasticsearch output | Dropped with a warning log | Intended behavior when the goal is deduplication ([05](../05-count-reconciliation/)) |

The basis for this table:

- With the failure store on, documents that would fail because of a pipeline exception or a mapping conflict are stored in a separate index, and the client gets a success response with a redirect marker ([Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)). Query failed documents with `FROM <data stream>::failures`.
- The failure store does not hold documents that failed because of backpressure (429 and so on), security errors or version conflicts (409). The client has to deal with those, so they are returned in the response as is (same page).
- For bulk items the Agent (Beats) Elasticsearch output counts 409 as a duplicate (`events.duplicates`) and retries 429. For other 4xx item responses it applies `non_indexable_policy`, which defaults to dropping (`drop`). `dead_letter_index`, which used to keep rejected documents in another index, was beta from 9.0 to 9.4 and deprecated in 9.5. The official documentation says to use the failure store instead. The output counts 429 responses in `events.toomany` ([Elasticsearch output](https://www.elastic.co/docs/reference/beats/filebeat/elasticsearch-output)). This means that on a data stream without a failure store, a mapping conflict makes Agent drop the document. Dropped documents are counted in the output metric `output.events.dropped`, and documents sent to the failure store in `output.events.failure_store` (per the beats source, `libbeat/outputs/metrics.go`).
- The Logstash Elasticsearch output sends 400s and 404s to the DLQ, and without a DLQ only logs and drops them. 409s are logged as warnings and dropped. Those rules apply to individual items. By default, Logstash retries the entire bulk request indefinitely for any HTTP response other than 200. For repeated 413 responses to oversized requests, enable the DLQ and set `dlq_custom_codes => [413]` in the [output configuration](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch) to route them there instead.
- The Data Set Quality page counts documents with `_ignored` as degraded documents and shows quality per data set. It is beta on both Stack and Serverless ([Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)).

### What to know before turning on the failure store

Based on the [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) documentation.

| Item | Details | What to do |
| --- | --- | --- |
| The original is kept as is | A document that failed in an ingest pipeline is stored as it was before the pipeline. If the pipeline masked personal data, the failure store keeps the unmasked values | Manage read access to the failure store separately. Reading requires the `read_failure_store` index privilege |
| Retention | 30 days by default (`data_streams.lifecycle.retention.failures_default`). If the cluster's maximum retention is shorter than 30 days, that value applies | Diagnose and replay before the effective retention period expires. It can be changed per data stream in `data_stream_options` |
| Existing data streams | `data_stream_options` in an index template applies only to newly created data streams. Check the effective settings of existing streams after an upgrade | Turn it on directly with `PUT _data_stream/<name>/_options` |
| Even storing fails | If writing to the failure store also fails (for example, the shard cannot be written), the response shows `failure_store` as `failed` and the original error comes back | Watch for it through client-side retries and error logs |

### Reprocessing failed documents

Once you fix the cause, retrieve the stored version of each failed document and put it back into the original data stream. I followed the procedure in the official documentation on a local Elasticsearch 9.5.5 ([Using failure stores to address ingestion issues](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store-recipes)).

1. **Roll over the failure store.** `POST <data stream>::failures/_rollover`. New failures during reprocessing then go to a different index and do not get mixed in.
2. **Separate the kinds of failures.** If `error.pipeline` is present, the document failed in an ingest pipeline, and the original from before the pipeline is kept. If it is absent, the document failed at indexing (mapping), and what is kept is the document after the pipeline. The documentation recommends running the pipeline again for the first kind and skipping it for the second.
3. **Create a reprocessing pipeline.** Move `document.source` to the root, remove `error` and `document`, and correct the values. Use `reroute` to send the document back through the original stream’s default pipeline only if it needs to run again. For documents already processed, skip the default pipeline and check whether the final pipeline could append a value twice.
4. **Check with `_ingest/_simulate` first.** Look at the shape of the result, and make sure it does not fail again in the default pipeline that runs after it (`executed_pipelines`).
5. **Put the documents back with `_reindex`.** The source is `<data stream>::failures` with a time range query, and the destination is the original data stream with `op_type: create` and `pipeline`.

| Stage | Result |
| --- | --- |
| Documents sent | 300 (240 valid, 30 mapping failures with a string where an object belongs, 30 pipeline failures where the dissect pattern did not match) |
| Right after indexing | 240 expected in the data stream (no initial count recorded). 60 in the failure store (30 `document_parsing_exception`, 30 `find_match`). 30 had no `error.pipeline` |
| Replay settings | Added `ignore_failure` to the dissect in the default pipeline, and renamed the string `response` to `labels.response_raw` in the reprocessing pipeline |
| Reindex | All 60 `created`, 0 failures |
| After reprocessing | 300 in the data stream |

What the test showed:

- The test index used `logsdb`. With `ignore_malformed` enabled on a numeric field, a value such as `"12kb"` is skipped and the field name appears in `_ignored`. The mapping failures in this test came from strings supplied in place of objects.
- This run processed both groups together. The saved simulation shows `lab-remedy-restore` followed by `lab-remedy-default` for one example. The results don’t show whether every previously processed value stayed the same. Test each group separately if a processor such as `append` could add the same value again.
- After reprocessing, the 60 documents are still in the failure store. If you count loss by failure store volume, as in [05](../05-count-reconciliation/#counting-documents-that-were-not-stored), you will count them twice unless you subtract the documents you restored. The rollover in step 1 separates the restored range by index, which makes it easier to split when counting.

The procedure is in [`labs/ingest/failure-remediation/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/failure-remediation).

The Data quality tab in Streams (GA in 9.2) shows the count, error types and examples of failed documents in the failure store, and the Processing tab lets you try fixing processing rules against those documents ([Manage data quality with Streams](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality)).

![The Data quality tab in Streams. 120 failed documents and 35 documents with partly discarded fields are counted separately, and the Issues table below lists "Documents indexing failed" and "Field ignored" separately.](../../../../assets/ingest/ingest-streams-data-quality.jpg)

Over the 24 hours shown for `logs-lab.syslog-default`, 120 documents failed to index and 35 had `labels.seq` ignored. The screenshot doesn’t show the write response for each document.

In the bulk example in the Failure store documentation above, both a normal write and a write redirected to the failure store return `201` for the individual item. If `failure_store` is `used`, inspect `document.index`, `error.type` and `error.message` in the failure store. For a document with an ignored field, check `_ignored` in the original stream.

```sql
FROM logs-*::failures
| WHERE @timestamp >= NOW() - 1 day
| STATS failed = COUNT(*) BY document.index, error.type
| SORT failed DESC
```

[In two runs](https://github.com/Munsik/engineering-notes/tree/8a613d0c803ce6225110dd9a980a1715031deb5e/labs/editorial-103/field-visibility), we set `ignore_above` to 4 on a `keyword` field. Document a had `ABCD`, b had `ABCDE`, c had both values, and d omitted the field. An `exists` query missed b and d. The field appeared in `_ignored` for b and c. Only the shorter value was searchable in c. With the same input in a new index and the limit raised to 5, `ABCDE` matched both b and c. A replay list based only on missing fields would skip c.

Once you have the IDs to replay, use the [Key takeaway](#key-takeaway) to check recovery.

## Common breaking points

| Symptom | Cause | Fix |
| --- | --- | --- |
| syslog time is off by a year | RFC 3164 timestamps have no year. Adding the year from the receive time goes wrong around New Year | Compare with the receive time and subtract a year if the result is in the future. Move devices to RFC 5424 if possible |
| Time is off by 9 hours | For example, Seoul local time was interpreted as UTC | Check the device clock and time zone, then check the integration’s time zone or the `date` processor’s `timezone` setting. |
| A multiline stack trace is split into several documents | Lines were not joined at collection | The multiline setting in Agent filestream. It cannot be undone at the parsing stage |
| A numeric field is empty | Some values are not numbers and were dropped by `ignore_malformed` | Find them with `_ignored` and check the source format |
| A long value is missing from search | The [default for an explicit keyword in logsdb](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword) is 8,191 characters. In [two 9.6.0 trial runs](https://github.com/Munsik/engineering-notes/tree/acd6b036fee784d923cd377ab7210b1ece3028dd/labs/editorial-103/defaults), a keyword of 8,191 ASCII characters was searchable. At 8,192 the document was stored but the field was ignored. | Check the field mapping and `_ignored`. |

The Filebeat syslog input was deprecated in 8.14, and the documentation says to use the syslog processor instead ([Filebeat syslog input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-syslog)).

## Operations

- Before upgrading an integration, use `_simulate` to check that the changed pipeline produces the same fields from your data.
- Integration upgrades can change mappings. If a field's type changes in the new version, the new type applies from the backing index created right after the upgrade, and backing indices in the same data stream end up with different types. Values that don't fit the new type go to the failure store if it's enabled. Queries across several backing indices can see different types for the same field. For the first day after an upgrade, watch failure store counts and the `_ignored` rate per data stream. On data streams close to the field limit (`index.mapping.total_fields.limit`), fields added by the new version can exceed it and return a `Limit of total fields` error ([Data design 06](../../data/06-mappings-and-fields/)).
- Where supported, Fleet enables **Keep integration policies up to date automatically** by default. Conflicts require a manual upgrade. You cannot disable automatic policy upgrades for Cloud Asset Inventory, Cloud Security Posture Management, or Elastic APM ([upgrade conditions](https://www.elastic.co/docs/reference/fleet/upgrade-integration)).
- [Integration rollback](https://www.elastic.co/docs/reference/fleet/roll-back-integration) restores the package and its policies and settings to the version installed just before the upgrade. Rolling back the Elastic Agent binary is a separate operation. In Kibana 9.6.0, the Fleet code checks for [an active license at the Enterprise level or higher](https://github.com/elastic/kibana/blob/7cd2c77d4e30b20bab895da66b523614d1df4931/x-pack/platform/plugins/shared/fleet/common/services/license.ts#L50-L58) for both [single](https://github.com/elastic/kibana/blob/7cd2c77d4e30b20bab895da66b523614d1df4931/x-pack/platform/plugins/shared/fleet/server/routes/epm/handlers.ts#L927-L945) and [bulk](https://github.com/elastic/kibana/blob/7cd2c77d4e30b20bab895da66b523614d1df4931/x-pack/platform/plugins/shared/fleet/server/routes/epm/bulk_handler.ts#L242-L258) rollbacks. Check whether your deployment’s subscription includes this feature. You also need access to all affected integration policies across all spaces. The default rollback window is 7 days after the upgrade. On Hosted and self-managed deployments, you can change it with `xpack.fleet.integrationRollbackTTL`.
- Check failure store counts and the `_ignored` rate per data stream every day. Add them as panels to the dashboard in [06](../06-flow-dashboard/).
- With Logstash, turn on the DLQ and monitor its size and growth. By default, the DLQ holds at most 1024mb per pipeline, and once full it drops newly rejected events (`dead_letter_queue.storage_policy: drop_newer`) ([Dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)). How to put events back is in [05](../05-count-reconciliation/#replaying-the-logstash-dlq).

## Why 60 failure records remained after recovery

On local 9.6.0 we induced 30 pipeline and 30 mapping failures among 300 events. In both runs, after remediation, reindex `created ÷ total` was 60/60 with zero conflicts or failures. The final stream held 300 documents, 30 with `labels.response_raw` and 270 with `user.name`.

An [`exists` query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-exists-query) matched `user.name` in 270/300 documents (90%). The [input generator](https://github.com/Munsik/engineering-notes/blob/ac83bfa770d747e9d510d3cc81a7216d834e983d/labs/ingest/failure-remediation/run.py) produced 30 messages like `broken line 7` with no username in the original. Setting `ignore_failure` let those lines through. Parsing them again cannot supply a name.

If usernames are required, hold the report. When the original contains a name, fix the extraction rule and verify that searching for the expected name returns the right ID. When the original lacks a name, obtain corrected records from the sender or report how many records you excluded. The two runs measured counts. They cannot establish that each ID had the correct name or that replaying again would avoid duplicates.

All 60 historical failures remained in each run. To count new failures after recovery, check the failure timestamp and distinguish the indices written before and after rollover.

In a [separate test with four synthetic log entries in a regular index](https://github.com/Munsik/engineering-notes/tree/7d1aadec8d643ef0941cca76a15b4ff3a19f7264/labs/editorial-103/partial-results), the [bulk request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk) returned HTTP 200 in both runs on Elasticsearch 9.6.0 Trial. The item statuses were 201, 400, 201 and 201. Only ID 1 had `pending` in an integer field. We corrected that value, retried just that item and checked all four IDs and values. This test used no failure store.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [failure1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/failure1.json) · [failure2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/failure2.json)

## Decision guide

A pipeline writing `pending` into a numeric field caused the whole document to fail. In a separate test, ignoring fields beyond the mapping limit preserved the source but left the extra field unsearchable. The two failures call for different replay sets. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If a required value cannot be found, ingestion fails the check even when the document is stored.**

Compare the original event, parsed output and stored values for the same document ID. A single short value can make an array field pass an existence check. Fix the first step that dropped a value, replay the input and require a search for that value to return the expected ID.

</aside>

| Situation | Recommendation |
| --- | --- |
| A source with an integration | Use the integration as is, with additions in `@custom` |
| No integration, simple transformation | Ingest pipeline (dissect first, grok only when needed) |
| Enrichment through external lookups, multiple outputs | Logstash |
| Preserve failed documents | Look for the marker set by `on_failure` in the destination stream. For unhandled exceptions and mapping errors, check the failure store if enabled. For Logstash item errors 400 and 404, check the DLQ if enabled. Inspect the write response for 409 and 429. |

## References

- [Ingest pipelines](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines)
- [Elastic Agent data streams: @custom pipelines](https://www.elastic.co/docs/reference/fleet/data-streams)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
- [Manage data quality with Streams](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)
- [Logstash dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)
- [Using Logstash with Elastic integrations](https://www.elastic.co/docs/reference/logstash/using-logstash-with-elastic-integrations)
