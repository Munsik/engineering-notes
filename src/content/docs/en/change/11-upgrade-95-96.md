---
title: "Five Elasticsearch upgrade checks from 9.5.7 to 9.6.0"
description: "The six deprecation categories checked on 9.5.7 had no warnings. Check TSDS lifecycle settings, lookup indices, pipeline size and dense_vector retrieval before moving to 9.6.0."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 11. 9.6 upgrade
  order: 11
tags: [changes, audit]
measuredVersions: ["9.5.7", "9.6.0"]
lastReviewed: '2026-12-27'
---

Can you upgrade Elasticsearch to 9.6.0 and redeploy your ingest pipeline in the next maintenance window? In our 9.5.7 test, none of the six categories we checked in `GET _migration/deprecations` showed warnings. You still need to check whether the deployment request succeeds and whether the existing policy deletes data after the first rollover.

:::note[Scope]
- Tested on December 14, 2026 on a local self-managed single node. I started Elasticsearch 9.5.7, created test objects, stopped the node and started 9.6.0 on the same data path. In the first run I sent the requests by hand. The rerun bundled the same requests into scripts and started over on a new data path. According to the lab README, security and ML were disabled. The result files don’t include responses for these settings. The data was synthetic. Run the lab shell scripts only in isolation because they can delete indices.
- On December 27, we created the same test objects on two fresh 9.6.0 nodes without an upgrade ([`rerun-local`](https://github.com/Munsik/engineering-notes/tree/b554be86a65bf68947fc5f0498af72d71897d0c4/labs/change/upgrade-95-96/rerun-local)).
- That day we also [ran two full upgrades](https://github.com/Munsik/engineering-notes/tree/61fa8afa2262ed0c8e54002b5fb1f0486da039c0/labs/change/upgrade-95-96/confirm144) from 9.5.7 to 9.6.0. Each run started with an empty volume. The cluster ID stayed the same across each restart and differed between runs. Both versions reported an active Basic license, one CPU, a 1 GiB heap and security and ML disabled. Below, “first run” and “rerun” refer to December 14.
- I did not reproduce a rolling upgrade, multiple nodes, or a cluster with Kibana and integrations. The requests and summarized results from a separate check of new TSDS on the `metrics` policy on Elastic Cloud Hosted (ECH) 9.6.0 are in [`metrics-lifecycle-96.console`](https://github.com/Munsik/engineering-notes/blob/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/change/metrics-lifecycle-96.console). The results survive only as comments above each request. The raw responses were not saved.
- On December 25, 2026, we compared the [9.6.0 breaking changes](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes) with the two archived runs. We tested 9.6.0. Check the known issues for the exact patch you plan to deploy.
- The December 14 records do not identify the subscription tier. We verified Basic for the separate vector test below. Check your [self-managed](https://www.elastic.co/subscriptions) or [Hosted](https://www.elastic.co/subscriptions/cloud) subscription and verify the deployment account’s API privileges separately.
- Use the ILM steps below only on the versioned Elastic Stack. Elasticsearch Serverless does not support [index lifecycle management (ILM)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management). [Ingest pipeline limits](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings) also apply on Serverless, where increases require a support request.
- The scripts that create the test objects, the pre-upgrade check and the raw results are in [`labs/change/upgrade-95-96/`](https://github.com/Munsik/engineering-notes/tree/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/change/upgrade-95-96).
:::

[Key takeaway](#key-takeaway)

## Five changes and when they show up

| Change | When it shows up | What I measured | Response |
| --- | --- | --- | --- |
| Minimum lifecycle for a TSDS with neither an explicit data stream lifecycle nor an ILM policy | Right after the upgrade | Data stream lifecycle took over the existing backing index immediately | Cluster setting `data_streams.lifecycle.minimum.enabled: false` |
| Data stream lifecycle manages new TSDS generations on the unmodified `metrics` policy when `prefer_ilm` is unset | First rollover | The new backing index got `prefer_ilm: false` and data stream lifecycle | `data_streams.lifecycle.prefer_by_default.metrics_enabled: false`, or `index.lifecycle.prefer_ilm: true` in the template |
| ILM and data stream lifecycle skip lookup indices | Right after the upgrade | ILM stopped, and the retry and move APIs returned 400 | Arrange separate cleanup if required |
| Count and size limits on ingest pipelines | Next pipeline create or update | An existing pipeline over 1mb returned a simulation result, but sending the same definition again returned 400 | Shrink the body and retest the PUT |
| `dense_vector` fields API defaults to a number array | Search responses right after the upgrade | A vector indexed as a string came back as a number array | `format: binary` in the request |

In both runs, the six categories selected by `filter_path` were empty before and after the upgrade (cluster, node and index settings, templates, ILM policies and data streams). I did not run Kibana Upgrade Assistant ([08](../08-major-upgrade/#upgrade-assistant-and-deprecations)). Check these defaults against the [lifecycle settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings) and [ingest settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings) for your deployment.

| Setting | 9.6.0 default |
| --- | --- |
| `data_streams.lifecycle.minimum.enabled` | `true` |
| `data_streams.lifecycle.prefer_by_default.metrics_enabled` | `true` |
| `data_streams.lifecycle.target.merge.policy.time_series_floor_segment` | `512mb` |
| `data_streams.lifecycle.target.merge.policy.time_series_merge_factor` | `8` |
| `ingest.pipeline.max_pipeline_size` | `1mb` |
| `ingest.pipeline.max_pipelines` | `10000` |
| `ingest.pipeline.max_total_metadata_size` | `25mb` |

On 2026-12-27, `include_defaults` on two fresh 9.6.0 nodes returned the same values as the table above.

In the first run, setting `data_streams.lifecycle.minimum.enabled` to false on 9.5.7 returned HTTP 400 with `not recognized`. The rerun did not send this request.

In [both December 27 upgrades](https://github.com/Munsik/engineering-notes/tree/61fa8afa2262ed0c8e54002b5fb1f0486da039c0/labs/change/upgrade-95-96/confirm144), all six categories were empty again, and 9.5.7 rejected the setting both times. We kept the same `notes-tsds-preferfalse` backing index through each upgrade. Its manager changed from ILM to data stream lifecycle. On 9.6.0, disabling the minimum lifecycle restored ILM. Clearing the override switched it back. For the default metrics stream, generation 1 stayed on ILM and generation 2 used data stream lifecycle after rollover.

## Finding affected objects before the upgrade

Identify candidates for testing while still on 9.5.x. [`precheck-96.py`](https://github.com/Munsik/engineering-notes/blob/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/change/upgrade-95-96/precheck-96.py) uses the Python standard library to inspect settings. For some streams using the unmodified `metrics` policy it also sends `POST _index_template/_simulate/<template>`. [Template simulation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template) leaves the template unchanged but requires the `manage_index_templates` cluster privilege when security is enabled. If a rejected request stops the script, mark all subsequent checks as unknown. This excerpt is from the first 9.5.7 run.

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

Treat the output as a list of candidates. For streams on the `metrics` policy, check who manages each generation even if the script prints `no change`. Its template check can print that message for either explicit value of `prefer_ilm`, `true` or `false`.

| Item | API | Check |
| --- | --- | --- |
| TSDS | `index_mode`, `ilm_policy` and `lifecycle` from `GET _data_stream`, and `prefer_ilm` of the write index. For the `metrics` policy, also `POST _index_template/_simulate/<template>` | The four cases in the TSDS section below |
| `metrics` policy | `GET _ilm/policy/metrics` | Unmodified if it is version 1 with only a hot phase and only a rollover action |
| Lookup indices | `GET _all/_settings/index.mode,index.lifecycle.name` | `index.mode: lookup` with a policy attached |
| Pipelines | `GET _ingest/pipeline` | Compact JSON size and count |
| `dense_vector` | `GET _field_caps?fields=*&types=dense_vector&include_unmapped=true&expand_wildcards=all` and the index setting `index.mapping.exclude_source_vectors` | Indices where the value is `false` |

The script prints only the five largest pipelines. If six or more definitions exceed the limit, some names are left out. Match every name on your deployment list against an unfiltered `GET _ingest/pipeline` response.

The script can underestimate or overestimate the size of a deployment request. Indentation adds bytes to the request. In the other direction, the script uses [Python’s default JSON encoding](https://docs.python.org/3/library/json.html), which escapes Korean characters. A deployment tool that sends those characters directly can produce a smaller request.

For example, we encoded a synthetic JSON object with 180,000 copies of the Korean character `가` in `description` and an empty `processors` array. We used UTF-8 with no extra spaces or newlines. The default encoding produced 1,080,034 bytes. With `ensure_ascii=False`, the same content took 540,034 bytes. Only the first crossed the script’s threshold of 1,048,576 bytes. This calculation cannot tell us the stored size or whether Elasticsearch would accept the PUT.

We [sent both forms to two fresh self-managed 9.6.0 Trial nodes](https://github.com/Munsik/engineering-notes/tree/767e85f7849a8f5fa49be314fc4d180be01ae642/labs/editorial-103/encoding-and-retries). On each node we sent the Korean text directly, then escaped it, then sent it directly again. Both sequences returned HTTP 200 → 400 → 200. The escaped request exceeded the body size limit. A GET after the rejection still showed the previously saved definition. Record the bytes your deployment tool sent and the response to that PUT. This example has no processors, so test processing separately.

## TSDS lifecycle

On December 14, I upgraded three time series data streams (TSDS) and one regular stream in place. For `notes-tsds-preferfalse` alone, I compared separate creations on the two versions. I created it on 9.5.7 once, in the first run. Its 9.6.0 column comes from streams newly created on 9.6.0 in both runs.

| Data stream | Definition | 9.5.7 | First check on 9.6.0 | 9.6.0 after rollover |
| --- | --- | --- | --- | --- |
| `notes-tsds-metrics` | `metrics` policy, `prefer_ilm` not set | ILM | `000001` stays on ILM. `next_generation_managed_by` is data stream lifecycle | Data stream lifecycle manages `000002` |
| `notes-tsds-ilmpinned` | `metrics` policy, `prefer_ilm: true` | ILM | ILM | ILM |
| `notes-tsds-unmanaged` | No policy and no lifecycle | Unmanaged | Data stream lifecycle manages `000001` immediately | Not checked |
| `notes-tsds-preferfalse` | Own policy with a delete phase, `prefer_ilm: false` | ILM | Data stream lifecycle. `_ilm/explain` shows `managed: false` | Not checked |
| `notes-ds-standard` | Regular data stream, no lifecycle | Unmanaged | Unmanaged | Not checked |

The [minimum lifecycle](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings) handles rollover and tail merging. It neither deletes nor downsamples data, even with cluster-wide retention. For `notes-tsds-unmanaged`, `GET _data_stream/notes-tsds-unmanaged/_lifecycle` returned `minimum_lifecycle_enabled: true`. I did not measure when automatic rollover occurred.

The delete phase for `notes-tsds-preferfalse` had a minimum age of `3650d`. With ILM no longer managing the index on 9.6.0, you cannot rely on that policy for deletion. I did not wait 3,650 days or measure disk growth.

`notes-tsds-metrics` behaved exactly as described in [03](../03-managed-assets/#when-upgrades-change-definitions). The `000002` created by rollover had the index setting `index.lifecycle.prefer_ilm: "false"` written explicitly. For `000001`, `_lifecycle/explain` identified the existing `metrics` ILM policy as the manager.

Creating the stream from the same template on 9.6.0 gave a different result. On both fresh nodes on 2026-12-27, data stream lifecycle managed `notes-tsds-metrics` from `000001`, and the rolled-over `000002` was also data stream lifecycle with `prefer_ilm: false`. `notes-tsds-ilmpinned` stayed on ILM for both generations, the TSDS with no policy or lifecycle was data stream lifecycle, and the regular stream was Unmanaged. Existing generations of an upgraded stream and the first generation of a newly created stream can have different managers.

### Turning the changes back off

I changed two dynamic cluster settings in sequence. The first applies only to new generations.

| Step | Setting | Result |
| --- | --- | --- |
| 1 | `prefer_by_default.metrics_enabled: false`, then rollover | Created `000003`. Checked its manager after step 2 |
| 2 | `minimum.enabled: false` | `notes-tsds-unmanaged` is Unmanaged again. ILM manages `000003`. `000002`, which has `prefer_ilm: false`, shows ILM |
| 3 | Both settings set to `null` | `notes-tsds-unmanaged` is back on data stream lifecycle |

`notes-tsds-preferfalse` also went back to ILM with `minimum.enabled: false` and back to data stream lifecycle with `null`. The upgrade record did not check what happens to `000002` with only step 1 applied. In both reruns with streams newly created on 9.6.0, right after step 1 only `000003` was ILM, while `000001` and `000002` were data stream lifecycle. Changing `metrics_enabled` alone leaves existing index settings untouched. On ECH 9.6.0, setting `index.lifecycle.prefer_ilm: true` with `PUT _data_stream/<name>/_settings` on a newly created stream moved its existing `000001` to ILM without a rollover, according to the summary in [`metrics-lifecycle-96.console`](https://github.com/Munsik/engineering-notes/blob/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/change/metrics-lifecycle-96.console). No repeat run on ECH was recorded. Sending the same requests to two fresh local 9.6.0 nodes showed `000001` as ILM without a rollover both times, and after a rollover both generations were ILM under the `metrics` policy.

[Template changes](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream) apply to new backing indices. Check `indices[].managed_by` in `GET _data_stream/<name>` and `_ilm/explain` for each existing generation. Compare them with the prediction in `next_generation_managed_by`. Explicit values in stream settings or the create request also override the `metrics` default.

| Goal | What to do before the upgrade |
| --- | --- |
| Stay on ILM | `index.lifecycle.prefer_ilm: true` in a `@custom` component template or the index template. `notes-tsds-ilmpinned`, created on 9.5.7, stayed on ILM after the upgrade and a rollover |
| Move to data stream lifecycle | Apply a `lifecycle` with `data_retention` to the existing stream too. Check `prefer_ilm: false` if an ILM policy is attached. The minimum lifecycle has no retention |
| TSDS with `prefer_ilm: false` and no lifecycle | If deletion is required, choose one of the options above. With 9.6.0 defaults, the minimum lifecycle takes over and the ILM delete phase does not run |

## Lookup indices and ILM

The index on the right side of an ES|QL `LOOKUP JOIN` uses `index.mode: lookup` ([Search 03](../../search/03-esql/#adding-the-owning-team)). On 9.5.7, I attached an ILM policy with a delete phase and sent `POST _ilm/move/notes-lookup` to move the index to that phase. It returned `acknowledged: true`. After the change to `indices.lifecycle.poll_interval: 10s`, the log shows 07:18:21 and 07:18:46, 25 seconds apart. The final lookup returned HTTP 404. Only the first run confirmed this deletion. In the rerun I stopped the node before deletion. The exact deletion time is unknown.

In 9.6.0, both lifecycle features skip lookup indices. In 9.5.7 I attached the same policy with a delete phase at `min_age: 12m` to the lookup index `notes-lookup2` and a regular index, `notes-plain-ttl`, then upgraded.

- `_ilm/explain` showed `managed: false` and identified lookup mode as the reason.
- Both `POST notes-lookup2/_ilm/retry` and `POST _ilm/move/notes-lookup2` returned HTTP 400 because ILM cannot manage the lookup index.
- At 07:31:31 in the first run’s log, the regular index was gone and the lookup index remained. In the rerun both were still present when checked. There was no later confirmation of deletion in that run.
- On two fresh 9.6.0 nodes on 2026-12-27, creating the lookup index with the policy attached was accepted. The `unmanaged_reason` and both 400 responses matched the above, and after 13 minutes 30 seconds only `notes-plain-ttl` was gone, both times.
- In the [two December 27 upgrades](https://github.com/Munsik/engineering-notes/tree/61fa8afa2262ed0c8e54002b5fb1f0486da039c0/labs/change/upgrade-95-96/confirm144), we waited for the first lookup index to return 404 on 9.5.7 before stopping the node. With the 12-minute policy on the other two indices, the regular index last returned 200 at 732 and 734 seconds and first returned 404 at 742 and 744 seconds, respectively. The clock started after setup and included the restart. The lookup index returned 200 at every check. These times bound the observation, not the exact deletion time.

If deletion is required, assign an owner and test a separate cleanup procedure against retention requirements and dependent joins. An acknowledged `move` alone cannot confirm deletion.

## Pipeline size and count

See [04](../04-data-definitions/#pipeline-size-and-count-limits) for when the limits apply. Here I tested redeployment of an existing pipeline.

On 9.5.7 the `set` value in `notes-big` contained 1,100,000 copies of the letter x. Reconstructing the JSON from `fixtures.sh` gives 1,100,097 bytes including the newline. In both runs on 9.6.0, `_simulate` returned `msg: ok`. The response filter kept only the input field `msg`, so it cannot confirm the value written to `tagged`. Sending the same body to the same name with PUT returned HTTP 400 in both runs.

```text
pipeline request body of size [1mb] exceeds the maximum allowed size of [1mb]; this limit is controlled by the [ingest.pipeline.max_pipeline_size] setting
```

For this body, both sizes appear as `1mb` in the error. The first run’s record also has one PUT whose message showed `[1.1mb]`. When I repeated the same body on two fresh 9.6.0 nodes on 2026-12-27, both PUTs returned the message above. Under the [ingest settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings), Elasticsearch checks the raw request including whitespace before parsing, then the serialized size of the individual definition. The exception for replacements that do not increase the total applies only to `max_total_metadata_size`. A smaller definition under the same name returned `acknowledged: true` in both runs.

With `max_pipelines` set to 23, both runs rejected a new `notes-new` and accepted an update to `notes-small`. The first count was 23 and the rerun reported 18. The rerun script uses `filter_path=*.description`, omitting definitions without descriptions. The difference cannot be attributed to installation timing alone. Count the entries in an unfiltered `GET _ingest/pipeline` response. On the two fresh 9.6.0 nodes with the same objects, the unfiltered count was 23 and only 18 definitions had a description. Setting the limit to 23 gave the same results.

In a [separate test on two 9.6.0 nodes](https://github.com/Munsik/engineering-notes/tree/f95f59832597db5931dca9d899a0a9f044f76af4/labs/editorial-103/pipeline-and-outcomes), we registered `line-a` and `line-b` with identical processors. Only `line-a` had a description. Both runs returned both names for `GET _ingest/pipeline/line-*`, only `line-a` with the [response filter](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/common-options), and both names again without it. That explains how a count can fall without a deletion. We cannot reconstruct which definitions accounted for the earlier difference.

```text
could not create pipeline [notes-new] because the maximum number of pipelines [23] would be exceeded; this limit is controlled by the [ingest.pipeline.max_pipelines] setting
```

With security enabled, the `read_pipeline` privilege needed to [simulate a pipeline](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate) does not by itself authorize a [create or update request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-put-pipeline). Check that the deployment account has `manage_pipeline` or `manage_ingest_pipelines`.

Suppose the stored pipeline writes `tagged: old` and the candidate writes `tagged: new`. Sending the candidate definition in the body of `POST _ingest/pipeline/_simulate` tests the candidate. If the PUT fails, sending the same input to `POST _ingest/pipeline/<id>/_simulate` can still run the old definition. You’ll miss the difference if you check only the input field `msg: ok` in both responses.

In a [separate 9.6.0 test](https://github.com/Munsik/engineering-notes/tree/9b143d4fa6f758202bb335376adcbd8c023dbebe/labs/editorial-103/alias-and-version), a PUT with `if_version=2` against version 1 returned HTTP 400 for a version conflict. Simulating by ID with `event: test` produced `tagged: old`. After we checked the stored version and retried with `if_version=1`, the same input produced `tagged: new`. We saw this sequence in both runs.

In an isolated environment, record the request size in bytes and the PUT response from the deployment tool. After a successful PUT, compare the processors and settings returned by `GET _ingest/pipeline/<id>` with the candidate. Check the version separately and exclude server-generated creation and modification timestamps. Simulate by the same ID without a response filter. Check the input `msg` and the output `tagged` against their expected values before [deciding on cutover](#key-takeaway).

## dense_vector in the fields API

I indexed the same vector two ways into an index with `index.mapping.exclude_source_vectors: false`. Document 1 is a base64 string (`"P4AAAEAAAABAQAAA"`) and document 2 is a number array (`[1.0, 2.0, 3.0]`). These are the results of a search with `"fields": ["v"]`.

| | Document 1 | Document 2 |
| --- | --- | --- |
| 9.5.7 | `["P4AAAEAAAABAQAAA"]` | `[1.0, 2.0, 3.0]` |
| 9.6.0 | `[1.0, 2.0, 3.0]` | `[1.0, 2.0, 3.0]` |
| 9.6.0, `{"field": "v", "format": "binary"}` | `["P4AAAEAAAABAQAAA"]` | `["P4AAAEAAAABAQAAA"]` |

Of the December 14 runs, only the rerun checked `format: binary` and `_source`. In the 9.6.0 rerun, `_source` preserved both input forms. Indices newly created on two fresh 9.6.0 nodes on 2026-12-27 matched the table’s two 9.6.0 rows. For a client that decodes strings, request `format: binary` in `fields` or accept numeric arrays and test both documents. The comparison did not cover `exclude_source_vectors: true`, the [default for new indices](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector).

Both [December 27 upgrades](https://github.com/Munsik/engineering-notes/tree/61fa8afa2262ed0c8e54002b5fb1f0486da039c0/labs/change/upgrade-95-96/confirm144) reproduced all three rows and preserved the two source encodings. Both clusters returned 400 for the oversized PUT under the original and new names. We counted 23 pipelines in each cluster, 18 with descriptions. An existing pipeline that still simulates can fail on redeployment, so record the PUT response as well.

In a [separate test](https://github.com/Munsik/engineering-notes/tree/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/editorial-103/vector-and-exclusions), we indexed the same two inputs on fresh self-managed 9.6.0 Basic nodes. A client expecting Base64 strings could read neither default response. With `binary`, it recovered (1, 2, 3) from both documents. Removing the format from the request left both unreadable again. Both runs agreed. If your client has this constraint, [defer cutover](#key-takeaway) until the formats match.

## Known issues to check as well

[Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues) lists an upload issue with `s3` repositories on both the starting version, 9.5.7, and the target version, 9.6.0. With storage that is not fully compatible with Amazon S3, uploads can fail during snapshot creation or repository analysis. Amazon S3 and fully compatible products are unaffected. The same page says that on 9.5.7, `azure` repositories can, under certain conditions, store snapshot data incorrectly even though snapshot creation reports success, and the failure may only show up at restore. The fix shipped in 9.5.9 and does not repair snapshots already written, so if you use Azure, also run a repository integrity check with `verify_blob_contents=true`. If recovery depends on that repository, test snapshot creation and restore on 9.5.7 first, then repeat the test in staging on 9.6.0. This lab did not exercise that path. See [08](../08-major-upgrade/#known-issues-in-9x) for the `simple_pattern` tokenizer test.

## Upgrade checklist

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Defer the 9.6.0 cutover if your existing client cannot read the vectors, even if all six deprecation checks on 9.5.7 show no warnings.**

As the release engineer, first read the same two documents with the existing client in staging and record the coordinates it recovers. In the separate test, a client that required Base64 strings decoded neither document by default. With `format: binary` in `fields`, it recovered (1, 2, 3) from both.

Check the pipeline separately. The `msg: ok` returned by the `notes-big` simulation came from the input. Redeploying that definition with PUT returned HTTP 400 in both runs. Even if the coordinates match, keep the cutover on hold if redeployment fails or you cannot verify the output.

Once the client recovers the expected coordinates, the PUT succeeds and the deployed pipeline writes the expected `tagged` value, check retention. Record what manages each generation before and after the first rollover. Reconsider cutover only when cleanup for each generation and any lookup indices meets your retention and deletion requirements.

</aside>

1. Run `precheck-96.py` on 9.5.x to find what is affected.
2. For each TSDS, decide between staying on ILM and moving to data stream lifecycle, and put it in the template. Look first at TSDS with `prefer_ilm: false` and no lifecycle.
3. Verify lookup index retention requirements and the replacement cleanup process.
4. Check the request size for every pipeline you plan to deploy. If it exceeds the limit, adjust the serialization or the definition and retest.
5. Find code that reads `dense_vector` through the fields API.
6. Upgrade a test environment to 9.6.0 and try rollovers and PUTs with your real templates and pipelines. Check the output of the version you deployed.
7. After the upgrade, compare `managed_by` and `next_generation_managed_by` from `GET _data_stream`, and `_ilm/explain`, with the results from before.
