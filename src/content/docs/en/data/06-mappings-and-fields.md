---
title: "Diagnosing Elasticsearch mapping explosion and field limits"
description: "Check for values that become new field names before raising the limit. Compare input with the template and trace what happened to documents over the limit."
translatedFrom: 1d0abcf305341737e8d98937a607f429af4ab674
sidebar:
  label: 06. Mappings and field count
  order: 6
---

Each request ID becomes a new field name in the logs. The collector still gets a 201 after the index reaches its field limit. If you raise the limit, will a search by request ID find yesterday’s logs?

:::note[Scope]
- The tests used Elasticsearch 9.5.5 and 9.6.0. The documentation was checked on December 22, 2026.
- Measurements ran on a local single-node Elasticsearch 9.5.5 (1 vCPU, 1 GB JVM heap) with a Basic license. Experiment code and results are in [`labs/data/mappings-and-fields/`](https://github.com/Munsik/engineering-notes/tree/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields).
- Follow-up on Elasticsearch 9.6.0 (local) covered first writes with dynamic and explicit mappings.
- The [self-managed subscription matrix](https://www.elastic.co/subscriptions) lists logsdb for logs under Basic and synthetic `_source` for logsdb under Enterprise. It lists columnar indices as a technical preview.
:::

[Key takeaway](#key-takeaway)

## What each field costs

`index.mapping.total_fields.limit` (default 1,000) does not count only leaf fields. Object mappings, multi-fields, field aliases and mapped runtime fields all count ([Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)). By default, `host.os.name` adds object mappers for `host` and `os`.

| Cost | What happens | Source |
| --- | --- | --- |
| Cluster state | Every node holds the mappings as part of the cluster state | [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |
| Data node heap | Nodes that hold data use extra heap for every mapped field of each index. See `indices.mappings.total_estimated_overhead` in `_nodes/stats` | Same page |
| Segments | Each segment keeps a copy of each field name it contains. Grows with more segments and more fields | Same page |
| Master | The master distributes mapping updates to all nodes. A surge in new fields can delay `put-mapping` tasks | [Mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion) |
| Kibana | Data views read the field list. With many fields, Discover gets slow or rule payloads exceed limits | Same page |

Fields cannot be removed from an existing index (same page). To reduce them, reindex with a new mapping, or apply a new template from the next rollover and wait for the old indices to age out of retention.

### Measured: heap estimate by field count

For each row I wrote the same document with n numeric fields and `@timestamp` twice to a fresh index. I set the limit to n + 100, used zero replicas and set `refresh=true` on both requests. I subtracted the node’s `total_estimated_overhead_in_bytes` after index creation from the reading after the second write. JSON size comes from serializing the `_mapping` response again on the client.

| Numeric fields | Mapping JSON size | Heap estimate increase | First document (with mapping update) | Same document again |
| --- | --- | --- | --- | --- |
| 100 | 2.8 KiB | 117 KiB | 50 ms | 23 ms |
| 1,000 | 27.4 KiB | 1,017 KiB | 130 ms | 51 ms |
| 5,000 | 136.8 KiB | 5,017 KiB | 363 ms | 171 ms |
| 20,000 | 547.0 KiB | 20,017 KiB | 1,202 ms | 640 ms |
| 50,000 | 1,367.3 KiB | 50,017 KiB | 2,764 ms | 1,932 ms |

- The [9.5.5 calculation](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/IndexService.java#L368-L374) multiplies the total mapper count by 1,024 bytes. Across [all five inputs](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/results/exp_a_field_count.json), the increase in KiB equaled the number of numeric fields plus 17. For 100 numeric fields it was 117 KiB. These records do not identify every additional mapper. The estimate does not measure actual heap consumption.
- The estimate applies per index. By the same formula, 300 backing indices of 50,000 fields each on a data node come to about 14 GiB of estimate alone. This test did not check whether actual heap matches that number.
- The first write includes mapping updates. The gap also includes initialization and refresh effects and excludes propagation across nodes.

<span id="what-happened-when-the-limit-was-raised-cases-from-the-field"></span>

### Before raising the field limit

A merge and a memory failure at the same time do not establish a cause. Record field counts, segment counts and heap use by node over the same interval. Repeat after changing the input structure.

In the [synthetic UUID test](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/results/exp_c_uuid_keys.json), logsdb accepted all 2,000 documents, yet the query for the last document’s key found zero hits. When testing a higher limit, check searchable keys from both ends of the batch.

## What happens when the limit is exceeded

[With a limit of 1,000](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/results/exp_b_field_limit.json), I sent each target one document containing `@timestamp`, `message` and 1,200 string keys from `attr.k0000` through `attr.k1199`.

| Target | Response | Result |
| --- | --- | --- |
| standard index | 400 | `Limit of total fields [1000] has been exceeded`. Document rejected |
| logsdb index | 201 | 498 mapped keys under `attr`, 702 names in `_ignored`. An `exists` query on `attr.k1199` returned 0 hits |
| standard data stream + failure store | 201 | Response included `"failure_store": "used"`. Querying `lab-limit-fs::failures` returned a `document_parsing_exception` |

After a 201, check where the document went. For bulk writes, inspect each item’s `status`, `error` and `failure_store`. For items sent to the [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store), inspect `::failures` for the cause. If `failure_store` is `failed`, the failure store could not save the document either. Get the original from the sender. For regular writes, search for required values after refresh and compare the IDs with the ones you expected.

- The [mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit) default `index.mapping.total_fields.ignore_dynamic_beyond_limit` to `true` in `logsdb` and `logsdb_columnar` and `false` elsewhere. Check `_settings?include_defaults=true` on the write index. When enabled, excess dynamic fields remain unmapped and their names appear in `_ignored`. In columnar modes, only the name of a field ignored this way survives. The value is lost. Check for an independent copy of the input before attempting recovery.
- [Logsdb](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure) stores the original source without the qualifying subscription and can use [synthetic `_source`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field) with it. Compare arrays and keys with the input before replay.
- Allow one mapper for `@timestamp`, two for `message` and its `.keyword`, and one for the `attr` object. That leaves 996 slots, enough for 498 strings if each adds `text` and `.keyword`. Capacity depends on the template and existing mappings.

For the rate in [Ingest 06](../../ingest/06-flow-dashboard/), fix the target and time window. Divide the number of documents matching an `exists` query on [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field) by all documents in the regular index for that window. A document with 702 ignored names counts once. The logsdb results above give a ratio of one document out of one. The denominator excludes rejections and items redirected to the failure store. Leave the rate undefined if the denominator is zero.

If the rate rises, run a `term` query on `_ignored` for the required field name. Check `ignore_malformed` and `ignore_above` in its mapping. In columnar indices, `ignore_above` never adds names to `_ignored`. Even a zero rate can miss inputs that lacked the field entirely.

## Field names that contain values

A common cause of field explosion is a structure that puts values in field names. Keys like `stats.<request ID>.latency` or `monitoring.dataset.<UUID>.events` keep appearing. Each configuration received the same batch of 2,000 synthetic logs once. Each log used 3 of 3,000 UUIDs as keys.

| Mapping | Bulk items with status below 300 / items sent | Entries in `properties` | Hits for first sample | Hits for last sample |
| --- | --- | --- | --- | --- |
| object (standard) | 123 / 2,000 | 997 | 1 | 0 |
| object (logsdb) | 2,000 / 2,000 | 999 | 1 | 0 |
| `flattened` | 2,000 / 2,000 | 4 | 1 | 1 |

[Experiment C](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/run.py) counted `properties` recursively and omitted multi-fields. A count of 999 tells you little about remaining capacity. Each `term` query used the `events` value under one UUID from the first or last document. One hit means that combination matched once across the index. The test did not check the matching ID or search the remaining keys. It also did not retain the last item’s response or its `_ignored` names, so the cause of zero hits remains unconfirmed.

With [`flattened`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened) on `monitoring.dataset`, that path uses one mapping by default as new UUIDs arrive.

- Values without an explicit type are treated as keywords. Numeric range queries compare as strings, and sorting is lexicographic.
- No wildcards in keys, and no highlighting.
- Use `properties` for stable keys that need a type such as `long`. Those values are indexed exclusively in their typed sub-fields. Retest queries that search the parent `flattened` field.

For numeric comparisons per UUID, store one document per pair, such as `{"dataset_id":"A","events":12}`. An [ordinary object array](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/array) with 12 events for A and 2 for B can match a query for A and 2. To preserve pairs in one document, consider a `nested` mapping with a `nested` query.

## Settings that reduce mapper count

| Method | Effect | Caveat |
| --- | --- | --- |
| Dynamic template that maps strings as a single `keyword` | Two mappers per string key become one | Map fields that need full-text search explicitly as `text` or `match_only_text` |
| `subobjects: false` | [Experiment D](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/results/exp_d_subobjects.json) removed 7 object mappers and retained 30 leaf and multi-fields. Both queries on `host.os.name` matched once | [Compatible objects flatten automatically](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/subobjects). No `nested` below this setting. Immutable once set |
| `dynamic: false` | New fields remain in `_source` only on standard indices with stored source | [Columnar indices created before 9.7](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dynamic) lose new fields ignored under this setting |
| `dynamic: strict` | Rejects documents containing unknown fields | Verify redirection on streams with a failure store. Otherwise retain rejected items at the sender for correction and replay |

The official documentation also notes that `subobjects: false` reduces mappers substantially for ECS-style mappings ([Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)).

If strings only need exact matches, a [dynamic template](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-templates) can save mapper slots. In a [separate test](https://github.com/Munsik/engineering-notes/tree/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/editorial-103/review-denominators), we capped a standard index at four fields and enabled ignoring excess dynamic fields. We wrote three documents with one key each, `k1`, `k2` and `k3`, all set to `green`. Could we search the third key?

Both runs on local Elasticsearch 9.6.0 Basic retained all three sources. The default mapping used four slots for the first two keys with `text` and `.keyword`. The third key appeared in `_ignored`. Both the `exists` and `term` queries on `k3` returned zero hits. With only `keyword`, both queries matched the third document. This choice gives up analyzed full-text search and still hits the limit if new names keep arriving.

## Template layers and names

Where you put a setting decides whether it survives an integration upgrade.

- Elasticsearch's built-in templates (`logs-*-*`, `metrics-*-*` and others) have priority 100, and templates created by Fleet integrations use up to 200. On a cluster with Fleet, creating your own index template for these patterns can override the integration templates ([Templates](https://www.elastic.co/docs/manage-data/data-store/templates)).
- Choose a [Fleet](https://www.elastic.co/docs/reference/fleet/data-streams) `@custom` component template by scope. Later rows take precedence. Check the installed template’s `composed_of` order. Leave the integration’s default mappings intact.

| Name | Scope |
| --- | --- |
| `<type>@custom` (for example `logs@custom`) | All data streams of that type |
| `<package>@custom` (such as `system@custom`) | The integration, if this template is present |
| `<namespace>@custom` | The namespace when namespace index templates are supported, enabled and configured |
| `<type>-<dataset>@custom` (such as `logs-system.auth@custom`) | Can affect multiple namespaces sharing this type and dataset |

- Changing a template does not touch existing backing indices. It applies from the next rollover.
- Namespaces are for splitting by environment, team or business unit (up to 100 bytes). Permissions can be granted by namespace pattern (same page). Split namespaces by something numerous, such as customers, and data streams and shards grow by the same factor ([04](../04-shards-and-bulk/#measured-300-per-tenant-data-streams-versus-shared-data-streams)).

## Integration upgrades and type conflicts

Upgrading an integration changes its template, and the new mapping applies from the next backing index. If a field's type changes, backing indices in the same data stream end up with different types for it.

- Preview the next index with [`POST /_index_template/_simulate_index/logs-system.auth-prod`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template). For existing generations use [`GET /logs-system.auth-prod/_field_caps?fields=rating`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps), substituting your stream and field. If you see both `keyword` and `long`, check `indices` under each type and test aggregations and sorting across generations.
- Send a value that violates the new type and inspect the response. Check the failure store if enabled and inspect `_ignored` on the stored document if `ignore_malformed` applies.
- Check whether the template alone exceeds the limit and whether dynamic fields exhaust the remaining capacity after rollover. Dynamic additions to the old index do not automatically carry over.

The checks before and after an upgrade are in [Ingest 02](../../ingest/02-where-to-parse/#operations). For fields that already conflict, convert the type when reading with ES|QL, or wait for the old backing indices to age out of retention.

## When to declare 50,000 fields

On local 9.6.0 we created fresh indices with 100 to 50,000 fields and reversed the order in run two. At 50,000 fields the first write with `refresh=true` took 1,092.14 / 971.10 ms with dynamic mapping and 468.48 / 381.71 ms with explicit mapping. Second writes still took 463.49 / 400.96 and 433.32 / 365.78 ms respectively.

Adding the create and first-write round trips narrows the gap to 1,131.46 / 1,037.86 versus 1,088.54 / 893.66 ms. Precreate the index if the first write is on the critical path. Include creation time when budgeting for rollover. This single node excludes cross-node propagation.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [mapping.json](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/replay/results/mapping.json) · [pilot-dataenv.json](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/replay/results/pilot-dataenv.json)

## Finding older documents after raising the limit

A standard index had one mapped field, `fixed`, a limit of 1 and a setting to ignore excess dynamic fields. Document `old` retained the value 7 for `extra` in `_source`. If we raise the limit to 2 and write the same content as `new`, how many documents will match a search for 7 in `extra`?

[Two local runs on Elasticsearch 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/313d9851bc8b56ac38c3492eb34ae4cd3abbce5a/labs/editorial-103/keep-matches) used identical inputs. We ran a `term` query after each refresh with the request cache off. Raising the limit alone returned zero hits. After the second write, only `new` matched out of two documents. The `_ignored` list on `old` still included `extra`. Rewriting `old` under the same ID made both documents searchable by that field. The same IDs matched in both runs.

Before replaying records, check that the source is available and that no newer changes to the same ID would be lost. [Decide what to replay](#key-takeaway)

## Decision guide

With a field limit of 1 and only `x` mapped, adding `y` returned 400 with `ignore_dynamic_beyond_limit` set to `false`. With it set to `true`, the write returned 201 and both values survived in the source, yet an `exists` query for `y` returned no hits. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

In [two 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries), I set `ignore_above: 3` on a keyword and wrote four documents containing `abc`, `abcd`, `null` or no field. Only `abc` matched `exists`. Only the document with `abcd` recorded the field name in [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field). Monitoring that field alone misses nulls and absent fields.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If you keep hitting the field limit, check the input first and move any request IDs in field names into a fixed field.**

Compare the original log with the mapping. If names like `stats.<request ID>.latency` keep multiplying, have the ingestion team write the values to `request_id` and `latency`. Test a higher limit only for a fixed set of fields and raise it only as much as needed.

After the limit increased in the test, a search for 7 in `extra` found only `new`. The document `old` matched only after a rewrite. Skip replay if all expected IDs match. If any are missing, hold off until you can compare the original input with the latest changes.

</aside>

| Situation | Recommendation |
| --- | --- |
| Field limit exceeded error | Before raising the limit, find which keys are growing. If values are in field names, change the structure or use `flattened` |
| The limit has to go up | If a fixed set of fields exceeds the current limit, test the smallest increase that accommodates it. Check heap and index count per data node |
| logsdb data streams | Check effective limits and the `_ignored` rate, then query required keys |
| Objects with unpredictable keys | Use `flattened` and reserve `properties` for stable keys that need types |
| Indices with hand-written mappings | Map strings as a single `keyword` in the dynamic template. For deep ECS-style structures, consider `subobjects: false` |
| Changing mappings of integration data streams | Use `@custom` component templates and keep the integration’s index template |
| Integration upgrades | Right after the upgrade, check the failure store, `_ignored` and data view conflicts |

## References

- [Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)
- [Mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion)
- [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)
- [Flattened field type](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)
- [subobjects](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/subobjects)
- [Templates](https://www.elastic.co/docs/manage-data/data-store/templates)
- [Elastic Agent data streams](https://www.elastic.co/docs/reference/fleet/data-streams)
