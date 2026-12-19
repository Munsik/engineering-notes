---
title: "Five Elasticsearch upgrade checks from 9.5.7 to 9.6.0"
description: "The 9.5.7 lab returned no deprecation warnings. Check TSDS lifecycle settings, lookup indices, pipeline size and dense_vector retrieval before moving to 9.6.0."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 11. 9.6 upgrade
  order: 11
---

9.6 is a minor upgrade, so it is easy to treat lightly. On 9.5.7, `GET _migration/deprecations` comes back empty. The 9.6.0 release notes still list five breaking changes, and most of them change behavior right after the upgrade or at the first rollover without any setting being touched.
The symptoms are things like deletion quietly stopping and disks filling up, or a deployment pipeline failing because of one ingest pipeline. I created objects that the changes would affect on a 9.5.7 node, started 9.6.0 on the same data path, and recorded what changed and when.

:::note[Scope]
- Tested on December 14, 2026 on a local self-managed single node. I started Elasticsearch 9.5.7, created test objects, stopped the node and started 9.6.0 on the same data path. Security and ML were disabled. The `cluster_uuid` stayed the same and the cluster was green about 15 seconds after the 9.6.0 start.
- I did not reproduce a rolling upgrade, multiple nodes, or a cluster with Kibana and integrations. What I checked on Elastic Cloud Hosted (ECH) 9.6.0 is in [03](../03-managed-assets/#when-upgrades-change-definitions) and [04](../04-data-definitions/#pipeline-size-and-count-limits).
- The scope of each breaking change comes from [Breaking changes 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes), the changelog entries at the Elasticsearch v9.6.0 tag, and the source code.
- The scripts that create the test objects, the pre-upgrade check and the raw results are in [`labs/change/upgrade-95-96/`](https://github.com/Munsik/engineering-notes/tree/main/labs/change/upgrade-95-96).
:::

[Key takeaway](#key-takeaway)

## Five changes and when they show up

| Change | When it shows up | What I measured | How to turn it off |
| --- | --- | --- | --- |
| Minimum lifecycle for TSDS without a lifecycle | Right after the upgrade | Data stream lifecycle took over the existing backing index immediately | Cluster setting `data_streams.lifecycle.minimum.enabled: false` |
| TSDS on the unmodified `metrics` policy move to data stream lifecycle | First rollover | The new backing index got `prefer_ilm: false` and data stream lifecycle | `data_streams.lifecycle.prefer_by_default.metrics_enabled: false`, or `index.lifecycle.prefer_ilm: true` in the template |
| ILM and data stream lifecycle skip lookup indices | Right after the upgrade | ILM stopped, and the retry and move APIs returned 400 | None |
| Count and size limits on ingest pipelines | Next pipeline create or update | An existing pipeline over 1mb kept working, but sending the same definition again returned 400 | Raise the `ingest.pipeline.*` settings |
| `dense_vector` fields API defaults to a number array | Search responses right after the upgrade | A vector indexed as a string came back as a number array | `format: binary` in the request |

None of the five showed up in `_migration/deprecations` on 9.5.7 or on 9.6.0. No warning in Upgrade Assistant does not mean no impact ([08](../08-major-upgrade/#upgrade-assistant-and-deprecations)). These cluster settings are new in 9.6.0, with the defaults I saw in `GET _cluster/settings?include_defaults=true`.

| Setting | 9.6.0 default |
| --- | --- |
| `data_streams.lifecycle.minimum.enabled` | `true` |
| `data_streams.lifecycle.prefer_by_default.metrics_enabled` | `true` |
| `data_streams.lifecycle.target.merge.policy.time_series_floor_segment` | `512mb` |
| `data_streams.lifecycle.target.merge.policy.time_series_merge_factor` | `8` |
| `ingest.pipeline.max_pipeline_size` | `1mb` |
| `ingest.pipeline.max_pipelines` | `10000` |
| `ingest.pipeline.max_total_metadata_size` | `25mb` |

9.5.7 rejects these settings with `persistent setting [data_streams.lifecycle.minimum.enabled], not recognized`. You cannot switch them off before the upgrade, so prepare on the template side where needed.

## Finding affected objects before the upgrade

You can find the affected objects on 9.5.x ahead of time. [`precheck-96.py`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/upgrade-95-96/precheck-96.py) only sends GET requests and uses only the Python standard library. This is its output on 9.5.7 with the test objects in place.

```text
version 9.5.7

[1] time series data streams
  built-in metrics policy: version=1 unmodified=True
  notes-tsds-ilmpinned: metrics policy, template sets prefer_ilm=true: no change
  notes-tsds-metrics: unmodified metrics policy, prefer_ilm not set: data stream lifecycle from the next rollover
  notes-tsds-preferfalse: ILM policy [notes-keep-policy] with prefer_ilm false: 9.6 moves it to the minimum lifecycle, ILM delete and downsample stop
  notes-tsds-unmanaged: NO lifecycle: 9.6 minimum lifecycle starts rollover and tail merge right after the upgrade

[2] lookup indices with a lifecycle policy
  notes-lookup: policy=notes-lookup-policy  -> 9.6 stops ILM on this index

[3] ingest pipelines
  count=23 (limit 10000)  total~1.07mb (limit 25mb)
  notes-big: ~1074kb  -> over 1mb: cannot be PUT again on 9.6

[4] dense_vector fields
  notes-vec: exclude_source_vectors=false  -> fields API output may change for string-encoded vectors
```

What the script looks at:

| Item | API | Check |
| --- | --- | --- |
| TSDS | `index_mode`, `ilm_policy` and `lifecycle` from `GET _data_stream`, and `prefer_ilm` of the write index. For the `metrics` policy, also `POST _index_template/_simulate/<template>` | The four cases in the TSDS section below |
| `metrics` policy | `GET _ilm/policy/metrics` | Unmodified if it is version 1 and the hot phase has only rollover |
| Lookup indices | `GET _all/_settings/index.mode,index.lifecycle.name` | `index.mode: lookup` with a policy attached |
| Pipelines | `GET _ingest/pipeline` | Compact JSON size and count |
| `dense_vector` | `GET _field_caps?types=dense_vector&include_unmapped=true` and the index setting `index.mapping.exclude_source_vectors` | Indices where the value is `false` |

The pipeline size the script prints is not exactly the serialized size Elasticsearch stores. For pipelines close to 1mb, PUT them on a test environment running 9.6.0.

## TSDS lifecycle

Three of the changes overlap on time series data streams (TSDS). I created four TSDS with the same mapping and one regular data stream on 9.5.7, then upgraded. `notes-tsds-preferfalse` was not part of the in-place upgrade, so I created the same definition on a fresh 9.5.7 node and on the 9.6.0 node and compared them.

| Data stream | Definition | 9.5.7 | Right after the 9.6.0 upgrade | 9.6.0 after rollover |
| --- | --- | --- | --- | --- |
| `notes-tsds-metrics` | `metrics` policy, `prefer_ilm` not set | ILM | `000001` stays on ILM. `next_generation_managed_by` is data stream lifecycle | Data stream lifecycle manages `000002` |
| `notes-tsds-ilmpinned` | `metrics` policy, `prefer_ilm: true` | ILM | ILM | ILM |
| `notes-tsds-unmanaged` | No policy and no lifecycle | Unmanaged | Data stream lifecycle manages `000001` immediately | Not checked |
| `notes-tsds-preferfalse` | Own policy with a delete phase, `prefer_ilm: false` | ILM | Data stream lifecycle. `_ilm/explain` shows `managed: false` | Not checked |
| `notes-ds-standard` | Regular data stream, no lifecycle | Unmanaged | Unmanaged | Not checked |

The minimum lifecycle is what manages `notes-tsds-unmanaged` and `notes-tsds-preferfalse`. `_lifecycle/explain` and `GET _data_stream/<name>/_lifecycle` show `minimum_lifecycle_enabled: true`. The changelog says the minimum lifecycle only does what keeps the data stream healthy, such as rollover and tail merging, and does not apply retention or downsampling.

That makes the `notes-tsds-preferfalse` case the dangerous one. It is a TSDS where someone put `prefer_ilm: false` in the template to move to data stream lifecycle someday, but never defined a lifecycle. Up to 9.5.x, ILM still managed it because there was no data stream lifecycle. On 9.6.0 the minimum lifecycle takes over and ILM delete and downsample stop. Nothing fails. It shows up as indices that are not deleted after the retention period and disks that keep filling.

TSDS that had no lifecycle at all, like `notes-tsds-unmanaged`, start being rolled over by data stream lifecycle after the upgrade. If an external script rolls them over, you may see more backing indices than expected (per the changelog). I only checked that the managing component changed. I did not observe when the actual rollover happens.

`notes-tsds-metrics` behaved exactly as described in [03](../03-managed-assets/#when-upgrades-change-definitions). The `000002` created by rollover had the index setting `index.lifecycle.prefer_ilm: "false"` written explicitly, and `_lifecycle/explain` for `000001` showed the `unmanaged_reason` "managed by Index Lifecycle Management (ILM) policy [metrics], you can switch to data stream lifecycle by setting prefer_ilm to false".

### Turning the changes back off

Both cluster settings are dynamic and take effect immediately. I applied them one at a time.

| Step | Setting | Result |
| --- | --- | --- |
| 1 | `prefer_by_default.metrics_enabled: false`, then rollover | The new `000003` has `prefer_ilm: true` and ILM |
| 2 | `minimum.enabled: false` | `notes-tsds-unmanaged` is Unmanaged again. `000002`, which has `prefer_ilm: false`, shows ILM |
| 3 | Both settings set to `null` | `notes-tsds-unmanaged` is back on data stream lifecycle |

`notes-tsds-preferfalse` also went back to ILM with `minimum.enabled: false` and back to data stream lifecycle with `null`. I did not check what happens to `000002` with only step 1 applied. The changelog says backing indices already created with `prefer_ilm: false` stay on data stream lifecycle until you change them with `PUT _data_stream/<name>/_settings`. My ECH 9.6.0 results for that method are in [03](../03-managed-assets/#when-upgrades-change-definitions).

I keep the cluster-wide settings as an emergency switch and decide per data stream. You can prepare before the upgrade with settings that 9.5.x already accepts.

| Goal | What to do before the upgrade |
| --- | --- |
| Stay on ILM | `index.lifecycle.prefer_ilm: true` in a `@custom` component template or the index template. `notes-tsds-ilmpinned`, created on 9.5.7, stayed on ILM after the upgrade and a rollover |
| Move to data stream lifecycle | Define a `lifecycle` with `data_retention` in the template. The minimum lifecycle has no retention |
| TSDS with `prefer_ilm: false` and no lifecycle | Pick one of the two above. Left as is, deletion stops |

## Lookup indices and ILM

An `index.mode: lookup` index is the small index on the right side of an ES\|QL `LOOKUP JOIN` ([Search 03](../../search/03-esql/#adding-the-owning-team)). On 9.5.7, ILM manages a lookup index like any other index if you attach a policy. I attached a policy with a delete phase to a lookup index and sent `POST _ilm/move/notes-lookup` to the delete phase. It returned 200. After I lowered `indices.lifecycle.poll_interval` to `10s` and checked 25 seconds later, the index was gone. One configuration mistake can delete an index that `LOOKUP JOIN` depends on.

In 9.6.0, both lifecycle features skip lookup indices. On 9.5.7 I created `notes-lookup2` with a policy that deletes at `min_age: 12m`, and a regular index `notes-plain-ttl` with the same policy, then upgraded and watched them.

- `_ilm/explain` showed `managed: false` with the `unmanaged_reason` "Index [notes-lookup2] is a lookup index, which is not compatible with lifecycle management."
- `POST notes-lookup2/_ilm/retry` and `POST _ilm/move/notes-lookup2` both returned 400 "index [notes-lookup2] is a lookup index and cannot be managed by ILM".
- At 07:31:31 UTC, `notes-plain-ttl` had been deleted and `notes-lookup2` was still there.
- The `index.lifecycle.name` setting stays on the index.

There is no setting to turn this off. If you used ILM to delete or clean up lookup indices, that stops in 9.6, so build the deletion yourself. If you remove the policy before the upgrade (`POST <index>/_ilm/remove`), the leftover setting will not confuse anyone later.

## Pipeline size and count

The limits and when they are checked are in [04](../04-data-definitions/#pipeline-size-and-count-limits). From the upgrade side, what I checked was existing pipelines.

On 9.5.7 I created `notes-big`, a pipeline with 1,100,000 characters in a `set` processor value (a request body of about 1.1MB). After the upgrade to 9.6.0, `_simulate` still worked. Sending the same definition again returned 400.

```text
pipeline request body of size [1mb] exceeds the maximum allowed size of [1mb]; this limit is controlled by the [ingest.pipeline.max_pipeline_size] setting
```

The changelog says an existing pipeline can still be replaced by a definition no larger than the one it supersedes, even when the cluster is over a limit. In the source code that exception exists only for the total size (`max_total_metadata_size`). The REST layer (`RestPutPipelineAction`) checks the request body length first, and the per-pipeline size check (`IngestService`) has no exception for existing pipelines. If your CI sends every pipeline again on each deployment, one pipeline over 1mb fails the whole deployment. Replacing the pipeline with a small definition under the same name returned 200.

The count includes built-in pipelines. A 9.6.0 node without Kibana or integrations had 23 pipelines a few minutes after the upgrade, including the 2 I created. Counted within tens of seconds of the node starting, the result was lower (18) because built-in pipelines were still being installed. With `max_pipelines` lowered to 23, creating a new pipeline was rejected as below, while a PUT that changed an existing pipeline returned 200. I reset the setting to `null` afterwards.

```text
could not create pipeline [notes-new] because the maximum number of pipelines [23] would be exceeded; this limit is controlled by the [ingest.pipeline.max_pipelines] setting
```

Large pipelines usually carry a script or a mapping dictionary inside a processor. Moving the dictionary to an enrich policy or a lookup index makes the pipeline smaller. If you cannot shrink it right away, raise `ingest.pipeline.max_pipeline_size` right after the upgrade and record the value in your change log.

## dense_vector in the fields API

I indexed the same vector two ways into an index with `index.mapping.exclude_source_vectors: false`. Document 1 is a base64 string (`"P4AAAEAAAABAQAAA"`) and document 2 is a number array (`[1.0, 2.0, 3.0]`). These are the results of a search with `"fields": ["v"]`.

| | Document 1 | Document 2 |
| --- | --- | --- |
| 9.5.7 | `["P4AAAEAAAABAQAAA"]` | `[1.0, 2.0, 3.0]` |
| 9.6.0 | `[1.0, 2.0, 3.0]` | `[1.0, 2.0, 3.0]` |
| 9.6.0, `{"field": "v", "format": "binary"}` | `["P4AAAEAAAABAQAAA"]` | `["P4AAAEAAAABAQAAA"]` |

`_source` was unchanged on both versions. The 9.6.0 default is a number array regardless of how the vector was indexed, and `format: binary` is always a base64 string. No format returns the value in the form it was indexed, as 9.5.x did. If an application reads a string from the fields API and decodes it, add `format: binary` or change it to accept number arrays. Indices with `exclude_source_vectors: true`, the default since 9.2.0, are not affected (per the changelog).

## Known issues to check as well

9.6.0 also has known issues apart from the breaking changes. My test of the `simple_pattern` tokenizer is in [08](../08-major-upgrade/#known-issues-in-9x). For the rest, look up 9.6.0 in [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues). I did not test them here.

## Upgrade checklist

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Keep a separate readiness check for 9.6.0.**

The 9.5.7 test returned no deprecations yet left compatibility questions open. Exercise rollover with your templates, pipeline registration and vector retrieval. Postpone cutover if existing clients cannot handle the results.

</aside>

1. Run `precheck-96.py` on 9.5.x to find what is affected.
2. For each TSDS, decide between staying on ILM and moving to data stream lifecycle, and put it in the template. Look first at TSDS with `prefer_ilm: false` and no lifecycle.
3. Remove ILM policies from lookup indices, and build a separate deletion job if you need one.
4. Shrink pipelines close to 1mb, or decide the `max_pipeline_size` value you will set after the upgrade.
5. Find code that reads `dense_vector` through the fields API.
6. Upgrade a test environment to 9.6.0 and try rollovers and PUTs with your real templates and pipelines.
7. After the upgrade, compare `managed_by` and `next_generation_managed_by` from `GET _data_stream`, and `_ilm/explain`, with the results from before.
