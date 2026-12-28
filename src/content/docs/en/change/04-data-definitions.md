---
title: "When Elasticsearch template, mapping and pipeline changes apply"
description: "Templates apply when an index is created. A pipeline change affects the next document that uses it. Test index creation and ingestion separately."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 04. Data definitions
  order: 4
tags: [changes, modeling]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

You want order logs to show a duration of `35ms` instead of the number `35`. You’ve chosen [where to put the change](../03-managed-assets/), and the template preview shows a field that accepts strings. If you change the pipeline now, will the next order make it into the index?

:::note[Scope]
We checked the documentation on December 28, 2026. On December 21, the [isolated lab](https://github.com/Munsik/engineering-notes/tree/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation) wrote synthetic orders to a standard data stream on self-managed Elasticsearch 9.6.0 Basic. We did not test time series data streams or failure stores. The Elasticsearch 9.x API reference lists [pipeline simulation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate) as generally available and [ingest simulation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest) as experimental.
:::

[Key takeaway](#key-takeaway)

## When changes take effect

If `elapsed` is still a `long` in the [current write index](https://www.elastic.co/docs/manage-data/data-store/data-streams), the order with `35ms` can be rejected. Check the mapping on that index first. A [rollover](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover) hands new writes to a new backing index.

| Change | When and where it applies | Where to check |
| --- | --- | --- |
| Edit an [index template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template) or [component template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-component-template) | The change applies to new indices created with that configuration. Existing mappings stay in place. | [Template preview](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template) and [actual mappings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping) |
| Edit processors in an [existing pipeline](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-put-pipeline) | The change takes effect immediately. Check that the next document uses this pipeline. | [Pipeline selection](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines) and output fields |
| Add a field with [`_mapping`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-mapping) on a stream | Applies to all existing backing indices by default. With `write_index_only=true` it applies only to the current write index. | Update the [template for future indices](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream) separately |

In Elasticsearch 9.6, `PUT _data_stream/{name}/_mappings` sets a [stream-specific override](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-data-stream-mappings). It takes precedence over the template and applies only to new write indices created by subsequent rollovers. Existing indices stay unchanged.

[`_data_stream/{name}/_settings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-data-stream-settings) also overrides the template for a limited set of settings. It updates all backing indices when possible. Other changes take effect at the next rollover.

### Pipeline size and count limits

Check the [limits introduced in 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes). The [cluster settings request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) was filtered to `defaults.ingest.pipeline`. [Run one](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl) showed the same defaults. The [enforcement conditions](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings) below come from the documentation. We did not measure production settings or test what happens above the limits.

| Setting under `ingest.pipeline` | Observed default | When checked |
| --- | --- | --- |
| `max_pipelines` | `10000` | Creation. Existing pipelines keep working above the limit. |
| `max_pipeline_size` | `1mb` | On creation or update, this caps the serialized size of one pipeline. A separate check before parsing counts raw request bytes, including whitespace. |
| `max_total_metadata_size` | `25mb` | Checked when total serialized size grows. Even above the limit, this check allows a replacement of equal or smaller size. |

All three [settings are dynamic](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings). Serverless does not expose them for direct configuration. Contact support if you need an increase.

## APIs to check before applying

- [`_index_template/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template) previews a proposed template. [`_simulate_index`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template) resolves the configuration for an index name. Both require the `manage_index_templates` cluster privilege.
- [`_ingest/pipeline/{id}/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate) runs the named pipeline. It requires the `read_pipeline` cluster privilege. Use `verbose=true` for per-processor results.
- [`_ingest/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest) runs the default and final pipelines, follows any reroute and checks the transformed document against the destination mapping. It requires the `index` privilege on the target. It stores no documents. Inspect each document for errors and test actual writes separately.

### Sending the same order before and after rollover

The [runner](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/run.py) used a [`set` processor](https://www.elastic.co/docs/reference/enrich-processor/set-processor) in the default pipeline for `orders-test` to give the first order, `seed`, a numeric `elapsed` of `35`. Its mapping was `long`. The processor assigned a constant without parsing a duration. We then changed the template to `keyword` and set the default pipeline to emit the string `35ms`.

With both changes in place, we tried to [create](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index) the same synthetic order with ID `retry` once before rollover and once after it. Only the rollover separated the two sets of checks. [Run one](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl) each recorded 21 request and response pairs on a fresh node. Both gave the results below.

| Observation | Before rollover | After rollover |
| --- | --- | --- |
| Type in the write index | `long` | `keyword` |
| Pipeline output | `35ms` | `35ms` |
| Ingest simulation | HTTP 200, document parsing error | HTTP 200, no document error |
| Actual write | HTTP 400, rejected | HTTP 201, created |
| Search results across the stream | 1 document, `seed` | 2 documents, `seed` and `retry` |

The template preview already showed `keyword` before rollover. Yet both the ingest simulation and the write reported that `35ms` could not be parsed as a `long` in `elapsed`. The pipeline output stayed the same across rollover. In this case, start with the mapping on the index that handled the failed write.

The runner required HTTP 400 for the write before rollover and a 2xx response afterward. The [offline checker](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/check.py) tests for the observed 201 and checks where each document landed. Matching the index names in each rollover response to the search hits puts `seed` in the old index and `retry` in the new one. Both runs returned the same number of hits at each stage. We saved only the hits, so we cannot check for a timeout or shard failure in these search responses. We did not measure write performance.

[Key takeaway](#key-takeaway)

## Breaking and non-breaking changes

A numeric field can accept a string like `"35"` when [coercion](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/coerce) is enabled. The rejected value included a unit. With [`ignore_malformed`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-malformed) enabled on a numeric field, a document can be saved while a malformed value goes unindexed. We did not vary either setting. If fewer orders have an indexed duration than the total order count, look for that field in `_ignored`.

### When you need to change a type

The last response in [run two](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl) shows `elapsed` as `long` in the old index and `keyword` in the new one. Use [`_field_caps`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps) across the entire read target. We did not calculate an average in this test. If you need mean duration, store a number and add the unit for display.

To standardize an existing field type across generations, [prepare a new stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream) and migrate with [`_reindex`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex). First verify that values like `35ms` convert to the intended type and unit. A data stream destination requires `op_type: create`. Check for conflicts and failures because the operation cannot overwrite existing documents there.

Before retrying, search the entire read target by business key. In both [earlier alias trials](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness), retrying an ID in the third index after a rejection in the second left one copy in the first and one in the third. In the order test, `seed` and `retry` were different document IDs, but both carried `order: demo`. Two hits do not establish that two distinct orders were processed. The first write of `retry` failed. It cannot establish whether replaying a successful write is safe. The alias records in rows 40–49 of the [earlier pipeline test](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103) are separate from the order trials too.

### When a new field has no historical values

Adding a [multi-field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/multi-fields) to index an existing field another way leaves older documents without values in the new field. An [earlier Hosted 9.6.0 experiment](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96) added `labels.run.raw` in two indices containing synthetic documents unrelated to the orders above.

Using the [procedure](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/console.py) and [raw responses](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/ech-mapping.json), we divided the number of documents matching an `exists` query on the new field by the document count in each index. Both went from **0/41** immediately after the mapping change to **41/41** after [`_update_by_query?refresh=true`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update-by-query) ran across the whole index. Each update touched 41 documents with zero version conflicts and zero failures.

The reported `took` values were 30ms and 16ms, a difference of 14ms. Two observations cannot predict production runtime. If values are missing, inspect the update scope and failures. Even with full coverage, sample the actual values for correctness.

## Reading errors in ingest simulation

The [earlier Hosted 9.5.5 summary](https://github.com/Munsik/engineering-notes/blob/3fe29c562495ea792b0279f8cc2e7916ede86f0a/labs/change/README.md) reports HTTP 200 for 13 requests. That summary does not tell us whether each document passed mapping validation.

In both [separate 9.6.0 Trial runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts), we supplied the number `35` in `price` and substituted the parent pipeline. When we omitted the ID, the output contained `marker: new` alongside a document error about `_id`. Adding the ID to the same input cleared that error. This example does not establish that every simulation requires an ID.

With the ID present, substituting only the child yielded `original` in `marker`. Substituting the parent yielded `new`. Both lists of executed pipelines named only the parent. If child processing matters, send a distinctive test value and compare the output fields too.

## ILM policy changes

[Index lifecycle management (ILM)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management) caches a phase definition when an index enters that phase. After a [policy change](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/policy-updates), ILM updates the cached definition only when safe. Changes to `min_age` do not affect a phase already in progress. When the index enters the next phase, it uses that phase’s definition from the updated policy.

Use [`_ilm/explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle) to compare the policy name (`policy`), phase (`phase`) and cached definition version (`phase_execution.version`) for each index. If two indices are both in `hot`, check the versions separately.

For rollover progress, read `action` and `step` in the response. A `rollover` action at `check-rollover-ready` is still checking conditions. The order test did not exercise ILM policy changes.

Data streams and ILM are included in [self-managed Basic](https://www.elastic.co/subscriptions) and [Hosted Standard](https://www.elastic.co/subscriptions/cloud). [Serverless does not support ILM](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover). Check data stream lifecycle settings there.

## Should the rollout continue?

Pause the rollout if the current index rejects the new value. Save the input, transformed value, write index mapping and document error together. Compare the two generations in isolation with the same input and pipeline. If the outputs differ, the mapping alone cannot explain the failure. Before resuming, check the expected business keys, counts and duration aggregates across both generations.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If writes fail only on the older generation, check its mapping first.** This symptom alone is no reason to roll back the new pipeline. If the same input produces `35ms` in both generations, check whether the old field expects a number. If both reject it, start with the input format and processor errors.

Pause the rollout while writes fail. If writes succeed but the combined average is missing, use `_field_caps` to compare the type of `elapsed` across both generations. To calculate average duration, store a number and display the unit separately.

Resume the rollout only when all three checks pass. The same input must write successfully. A check by business key must show no missing or duplicate orders. The average duration across both generations must match the expected value.

</aside>
