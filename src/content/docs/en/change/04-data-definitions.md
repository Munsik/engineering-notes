---
title: "When Elasticsearch template, mapping and pipeline changes apply"
description: "Templates apply when an index is created. A pipeline change affects the next document that uses it. Test index creation and ingestion separately."
translatedFrom: 6e0dce1e330d020678fc1bd7172ac28ac486b66e
sidebar:
  label: 04. Data definitions
  order: 4
---

You want order logs to show a duration of `35ms` instead of the number `35`. You’ve chosen [where to put the change](../03-managed-assets/), and the template preview shows a field that accepts strings. If you change the pipeline now, will the next order make it into the index?

:::note[Scope]
Reviewed on December 21, 2026. The [isolated lab](https://github.com/Munsik/engineering-notes/tree/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation) used a standard data stream on self-managed Elasticsearch 9.6.0 Basic. We did not test time series data streams or failure stores. [Pipeline simulation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate) is generally available. [Ingest simulation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest) is experimental.
:::

[Key takeaway](#key-takeaway)

## When changes take effect

First identify the [current write index](https://www.elastic.co/docs/manage-data/data-store/data-streams). This is the backing index that receives new documents in the stream. A [rollover](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover) hands that job to a new index. Some changes reach incoming documents before the handoff.

| Change | When and where it applies | Where to check |
| --- | --- | --- |
| Edit an [index template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template) or [component template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-component-template) | Applies when the next index is created. Existing mappings stay in place. | [Template preview](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template) and [actual mappings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping) |
| Edit processors in an [existing pipeline](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-put-pipeline) | Takes effect immediately. Check the next document that runs through it. | [Pipeline selection](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines) and output fields |
| Add a field with [`_mapping`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-mapping) on a stream | Applies to all existing backing indices by default. With `write_index_only=true` it applies only to the current write index. | Update the [template for future indices](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream) separately |

The similarly named `PUT _data_stream/{name}/_mappings` sets a [stream-specific override](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-data-stream-mappings). It takes precedence over the template but affects only new write indices starting with the next rollover. [`_data_stream/{name}/_settings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-data-stream-settings) accepts a limited set of settings. It updates all backing indices when possible and otherwise applies the change at the next rollover.

### Pipeline size and count limits

Check the [limits introduced in 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes). [Reading the defaults](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) returned the same values in [run one](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl). The [enforcement conditions](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings) come from the documentation. We did not stress test the limits.

| Setting under `ingest.pipeline` | Observed default | When checked |
| --- | --- | --- |
| `max_pipelines` | `10000` | Creation. Existing pipelines keep working above the limit. |
| `max_pipeline_size` | `1mb` | Creation and updates. The raw request, including whitespace, is also checked before parsing. |
| `max_total_metadata_size` | `25mb` | Changes that increase total serialized size. At or above the limit, a replacement of equal or smaller size is still possible. |

All three [settings are dynamic](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings). Serverless does not expose them for direct configuration. Contact support if you need an increase.

## APIs to check before applying

- [`_index_template/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template) previews a proposed template. [`_simulate_index`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template) resolves the configuration for an index name. The latter requires the `manage_index_templates` cluster privilege.
- [`_ingest/pipeline/{id}/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate) runs the named pipeline. It requires the `read_pipeline` cluster privilege. Use `verbose=true` for per-processor results.
- [`_ingest/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest) checks the output of the target’s default and final pipelines against the mapping. It requires the `index` index privilege. It stores no documents, so inspect per-document errors and test actual writes separately.

### Sending the same order before and after rollover

The [runner](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/run.py) mapped `elapsed` as `long` and used a [`set` processor](https://www.elastic.co/docs/reference/enrich-processor/set-processor) to add the number `35` when saving the first order in `orders-test`. We changed the template for the next index to `keyword` and the default pipeline output to `35ms`. Only rollover separated the two sets of probes that followed.

At each stage we attempted to [create](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index) the same synthetic order with the same ID, `retry`. [Run one](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl) produced identical results below.

| Observation | Before rollover | After rollover |
| --- | --- | --- |
| Type in the write index | `long` | `keyword` |
| Pipeline output | `35ms` | `35ms` |
| Ingest simulation | HTTP 200, document parsing error | HTTP 200, no document error |
| Actual write | HTTP 400, rejected | HTTP 201, created |
| Documents found in the stream | Only the first order, 1 document | The first order and `retry`, 2 documents |

Both template previews already showed `keyword` before rollover. The [checker](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/check.py) compares the old and new index names from the rollover response with the actual document locations. The stored counts differed by zero between runs at each stage. The records do not establish which stage was faster.

[What the results mean](#key-takeaway)

## Breaking and non-breaking changes

A numeric field can accept a string like `"35"` when [coercion](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/coerce) is enabled. Our test value included a unit. With [`ignore_malformed`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-malformed) enabled on the numeric field, a document can be saved while the malformed field goes unindexed. Compare the order count with the count of orders that have an indexed duration.

### When you need to change a type

The final response in [run two](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl) still lists both `long` and `keyword` for `elapsed` after the write succeeds. Use [`_field_caps`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps) across the entire read target. If you need mean duration, keep the value numeric and add the unit for display. To standardize the existing field type across generations, [prepare a new stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream) and migrate with [`_reindex`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex). A data stream destination requires `op_type: create`.

Check the business key across the entire read target before retrying. In both [earlier alias trials](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness), retrying an ID in the third index after a rejection in the second left one copy in the first and one in the third. Our order test used different IDs for the seed and retry. The alias records in rows 40–49 of the [earlier pipeline test](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103) are also separate from these new runs.

### When a new field has no historical values

Adding a [multi-field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/multi-fields) to index an existing field another way leaves older documents without values in the new field. An [earlier Hosted 9.6.0 experiment](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96) added `labels.run.raw` in two indices containing synthetic documents unrelated to the orders above.

From the [procedure](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/console.py) and [raw responses](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-mapping.json), we divided the number of documents matching an existence check on the new field by all target documents. Both indices went from **0/41** immediately after the mapping update to **41/41** after [`_update_by_query?refresh=true`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update-by-query). Both updates had zero conflicts and failures. The reported `took` values were 30ms and 16ms, a difference of 14ms for the same number of updates. Two observations cannot predict production runtime. For low coverage, inspect the update scope and failures. At full coverage, sample the values for correctness.

## Reading errors in ingest simulation

The [earlier 9.5.5 summary](https://github.com/Munsik/engineering-notes/blob/3fe29c562495ea792b0279f8cc2e7916ede86f0a/labs/change/README.md) records HTTP 200 for 13 requests. The screenshot shows a transformed value alongside an `_id` error. The HTTP status alone cannot establish that mapping validation completed.

![Earlier simulation showing a transformed duration of 35 and a document ID error](../../../../assets/change/ingest-simulate-result.jpg)

In both [separate 9.6.0 trials](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts) the example without an ID also returned an error. Substituting the parent pipeline yielded `new` in `marker`. Substituting only its child yielded `original`. Both execution lists named only the parent. If child processing matters, send a distinctive test value and compare the output too.

## ILM policy changes

[Index lifecycle management (ILM)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management) caches a phase definition when an index enters that phase. After a [policy change](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/policy-updates), ILM updates that definition only when safe. Changes to `min_age` do not affect a phase already in progress. Use [`_ilm/explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle) to compare the policy, current phase and version under `phase_execution` for each index.

![Earlier Kibana view showing the hot phase and cached phase definition version](../../../../assets/change/ilm-explain-backing-index.jpg)

Data streams and ILM are included in [self-managed Basic](https://www.elastic.co/subscriptions) and [Hosted Standard](https://www.elastic.co/subscriptions/cloud). [Serverless does not support ILM](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover). Check data stream lifecycle settings there.

## Should the rollout continue?

If the current index rejects the new value, pause the rollout and save the original input, transformed value and mapping. If both generations reject the same event, check input format and processor errors first. Once writes succeed, verify searches and aggregations across old and new generations before resuming.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If only pre-rollover writes fail, check the old mapping before rolling back the pipeline.**

Replay the same input against both mappings in a test environment. If only the old generation rejects a field, compare its type there with the transformed value.

</aside>
