---
title: "Diagnosing Elasticsearch mapping explosion and field limits"
description: "Check for values that become new field names before raising the limit. Compare input with the template and trace what happened to documents over the limit."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 06. Mappings and field count
  order: 6
---

Ingestion hits the field limit. Each request ID becomes a new field name. If you raise the limit or skip indexing excess fields, which values will still be searchable?

:::note[Scope]
- Elasticsearch 9.5.5. The official documentation was rechecked in November 2026.
- Measurements ran on a local single-node Elasticsearch 9.5.5 (1 vCPU, 1GB JVM heap) with a basic license. Experiment code and results are in [`labs/data/mappings-and-fields/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/mappings-and-fields).
- Follow-up on Elasticsearch 9.6.0 (local) covered first writes with dynamic and explicit mappings.
:::

[Key takeaway](#key-takeaway)

## What each field costs

`index.mapping.total_fields.limit` (default 1,000) does not count only leaf fields. Object mappings, multi-fields, field aliases and mapped runtime fields all count ([Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)). A single `host.os.name` brings `host` and `os` object mappers with it.

| Cost | What happens | Source |
| --- | --- | --- |
| Cluster state | Every node holds the mappings as part of the cluster state | [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |
| Data node heap | Nodes that hold data use extra heap for every mapped field of each index. See `indices.mappings.total_estimated_overhead` in `_nodes/stats` | Same page |
| Segments | Each segment keeps a copy of the mapped field names. Grows with more segments and more fields | Same page |
| Master | Every new field sends a mapping update through the master to all nodes. In an explosion, `put-mapping` tasks back up | [Mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion) |
| Kibana | Data views read the field list. With many fields, Discover gets slow or rule payloads exceed limits | Same page |

Fields cannot be removed from an existing index (same page). To reduce them, reindex with a new mapping, or apply a new template from the next rollover and wait for the old indices to age out of retention.

### Measured: heap estimate by field count

I indexed documents with n numeric fields into one index and recorded how much the node's `total_estimated_overhead` increased.

| Fields | Mapping JSON size | Heap estimate increase | First document (with mapping update) | Same document again |
| --- | --- | --- | --- | --- |
| 100 | 2.8 KiB | 117 KiB | 50ms | 23ms |
| 1,000 | 27.4 KiB | 1,017 KiB | 130ms | 51ms |
| 5,000 | 136.8 KiB | 5,017 KiB | 363ms | 171ms |
| 20,000 | 547.0 KiB | 20,017 KiB | 1,202ms | 640ms |
| 50,000 | 1,367.3 KiB | 50,017 KiB | 2,764ms | 1,932ms |

- The [9.5.5 calculation](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/IndexService.java#L368-L374) multiplies the total mapper count by 1,024 bytes. Across [all five inputs](https://github.com/Munsik/engineering-notes/blob/main/labs/data/mappings-and-fields/results/exp_a_field_count.json), the increase in KiB equaled the number of numeric fields plus 17. For 100 numeric fields it was 117 KiB. These records do not identify every additional mapper. The estimate does not measure actual heap consumption.
- The estimate applies **per index**. By the same formula, 300 backing indices of 50,000 fields each on a data node come to about 14 GiB of estimate alone. This test did not check whether actual heap matches that number.
- The first write includes mapping updates. The gap also includes initialization and refresh effects and excludes propagation across nodes.

<span id="what-happened-when-the-limit-was-raised-cases-from-the-field"></span>

### Before raising the field limit

A merge and a memory failure at the same time do not establish a cause. Record field counts, segment counts and heap use by node over the same interval. Repeat after changing the input structure.

In the [synthetic UUID test](https://github.com/Munsik/engineering-notes/blob/main/labs/data/mappings-and-fields/results/exp_c_uuid_keys.json), logsdb accepted all 2,000 documents, yet the query for the last document’s key found zero hits. When testing a higher limit, check searchable keys from both ends of the batch.

## What happens when the limit is exceeded

With the limit at 1,000, one document with 1,200 keys was sent to three targets.

| Target | Response | Result |
| --- | --- | --- |
| standard index | 400 | `Limit of total fields [1000] has been exceeded`. Document rejected |
| logsdb index | 201 | Only 498 keys mapped, 702 recorded in `_ignored`. Unmapped keys are not searchable |
| standard data stream + failure store | 201 | Document went to the failure store (`document_parsing_exception`) |

- logsdb and `logsdb_columnar` default `index.mapping.total_fields.ignore_dynamic_beyond_limit` to `true`. Dynamic fields beyond the limit are not mapped and are left in `_ignored`. Other index modes default to `false` and reject the document ([Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)). The original value stays in `_source`, but you cannot search or aggregate on that key.
- So in logsdb, exceeding the limit shows up not as an error but as **silently missing search results**. Watch the `_ignored` rate per data stream ([Ingest 06](../../ingest/06-flow-dashboard/)).
- Only 498 of the 1,200 keys were mapped because dynamic string mapping creates two fields, `text` and `.keyword`. That is the default for an index created without an index template. In `logs-*-*` data streams using the built-in `logs` template, new string fields were mapped as a single `keyword` (measured). With the same limit, the number of keys that fit differs by a factor of two depending on mapping rules.

## Field names that contain values

A common cause of field explosion is a structure that puts values in field names. Keys like `stats.<request ID>.latency` or `monitoring.dataset.<UUID>.events` keep appearing. In the test, 2,000 documents were indexed, each using 3 of 3,000 UUIDs as keys.

| Mapping | Documents indexed | Mapped fields | Search by a key from the first document | Search by a key from the last document |
| --- | --- | --- | --- | --- |
| object (default, standard) | 123 / 2,000 | 997 | Works | Fails (document was rejected) |
| object (logsdb) | 2,000 / 2,000 | 999 | Works | Fails (key went to `_ignored`) |
| `flattened` | 2,000 / 2,000 | 4 | Works | Works |

`flattened` maps a whole object as one field and indexes every value inside as keyword ([Flattened](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)). The trade-offs:

- Every value is a keyword. Numeric range queries compare as strings, and sorting is lexicographic.
- No wildcards in keys, and no highlighting.
- From 9.4, `properties` can map specific keys separately with their own types (same page). Use this for the few keys you query often.

The best fix is to change the structure. Move the value out of the key name, as in `{"dataset_id": "<UUID>", "events": 12}`, into an array or a separate document, and the field count stays fixed. If the source cannot change, restructure it in an ingest pipeline or map it as `flattened`.

## Settings that reduce mapper count

| Method | Effect | Caveat |
| --- | --- | --- |
| Dynamic template that maps strings as a single `keyword` | Two mappers per string key become one | Map fields that need full-text search explicitly as `text` or `match_only_text` |
| `subobjects: false` | No intermediate object mappers. In an ECS-style document, mappers went from 37 to 30 (measured). Searching `host.os.name` still works | Objects cannot be placed under it. Cannot be changed on an existing mapping, so it applies to new indices ([subobjects](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/subobjects)) |
| `dynamic: false` | Fields not in the mapping stay in `_source` only and are not mapped | Read them later with a runtime field or ES\|QL if needed. Search is slow |
| `dynamic: strict` | Documents with fields not in the mapping are rejected | Use with failure store to avoid losing data |

The official documentation also notes that `subobjects: false` reduces mappers substantially for ECS-style mappings ([Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)).

## Template layers and names

Where you put a setting decides whether it survives an integration upgrade.

- Elasticsearch's built-in templates (`logs-*-*`, `metrics-*-*` and others) have priority 100, and templates created by Fleet integrations use up to 200. On a cluster with Fleet, creating your own index template for these patterns can override the integration templates ([Templates](https://www.elastic.co/docs/manage-data/data-store/templates)).
- So put settings and mappings for integration data streams in `@custom` component templates. There are three, by scope ([Data streams](https://www.elastic.co/docs/reference/fleet/data-streams)).

| Name | Scope |
| --- | --- |
| `<type>@custom` (for example `logs@custom`) | All data streams of that type |
| `<package>@custom` (for example `system@custom`, GA in 9.1) | All data streams of that integration |
| `<type>-<dataset>@custom` (for example `logs-system.auth@custom`) | That one data stream |

- Changing a template does not touch existing backing indices. It applies from the next rollover.
- Namespaces are for splitting by environment, team or business unit (up to 100 bytes). Permissions can be granted by namespace pattern (same page). Split namespaces by something numerous, such as customers, and data streams and shards grow by the same factor ([04](../04-shards-and-bulk/#measured-300-per-tenant-data-streams-versus-shared-data-streams)).

## Integration upgrades and type conflicts

Upgrading an integration changes its template, and the new mapping applies from the next backing index. If a field's type changes, backing indices in the same data stream end up with different types for it.

- If a field changes from `keyword` to `long`, test both aggregations and sorting across old and new indices together.
- Send a value that violates the new type and inspect the response. Check the failure store if enabled and inspect `_ignored` on the stored document if `ignore_malformed` applies.
- On data streams already near the field limit, the upgrade can fail once the new template's fields are added.

The checks before and after an upgrade are in [Ingest 02](../../ingest/02-where-to-parse/#operations). For fields that already conflict, convert the type when reading with ES|QL, or wait for the old backing indices to age out of retention.

## When to declare 50,000 fields

On local 9.6.0 we created fresh indices with 100 to 50,000 fields and reversed the order in run two. At 50,000 fields the first write with `refresh=true` took 1,092.14 / 971.10 ms with dynamic mapping and 468.48 / 381.71 ms with explicit mapping. Second writes still took 463.49 / 400.96 and 433.32 / 365.78 ms respectively.

Adding the create and first-write round trips narrows the gap to 1,131.46 / 1,037.86 versus 1,088.54 / 893.66 ms. Precreate the index if the first write is on the critical path. Include creation time when budgeting for rollover. This single node excludes cross-node propagation.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [mapping.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/mapping.json) · [pilot-dataenv.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/pilot-dataenv.json)

## Decision guide

With a field limit of 1 and only `x` mapped, adding `y` caused the write to fail. With `ignore_dynamic_beyond_limit` enabled, both values survived in the source, yet an `exists` query for `y` returned no hits. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

In [two 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries), I set `ignore_above: 3` on a keyword and wrote four documents containing `abc`, `abcd`, `null` or no field. Only `abc` matched `exists`. Only the document with `abcd` recorded the field name in [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field). Monitoring that field alone misses nulls and absent fields.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Find the input creating new field names before raising the limit.**

Values used as keys can exhaust the higher limit too. Compare the source with the mapping and test that previously missing or rejected fields are searchable after the input changes.

</aside>

| Situation | Recommendation |
| --- | --- |
| Field limit exceeded error | Before raising the limit, find which keys are growing. If values are in field names, change the structure or use `flattened` |
| The limit has to go up | Raise it gradually from 1,000. Do not jump to tens of thousands. Calculate data node heap and index count together |
| logsdb data streams | Monitor the `_ignored` rate. Exceeding the limit does not show up as an error |
| Objects with unpredictable keys (labels, tags, external API responses) | `flattened`. Type only frequently used keys with `properties` (9.4 and later) |
| Indices with hand-written mappings | Map strings as a single `keyword` in the dynamic template. For deep ECS-style structures, consider `subobjects: false` |
| Changing mappings of integration data streams | Use `@custom` component templates, not your own index template |
| Integration upgrades | Right after the upgrade, check the failure store, `_ignored` and data view conflicts |

## References

- [Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)
- [Mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion)
- [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)
- [Flattened field type](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)
- [subobjects](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/subobjects)
- [Templates](https://www.elastic.co/docs/manage-data/data-store/templates)
- [Elastic Agent data streams](https://www.elastic.co/docs/reference/fleet/data-streams)
