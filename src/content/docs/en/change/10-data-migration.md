---
title: "Migrating OpenSearch and older Elasticsearch data to Elasticsearch 9.x"
description: "Choose a transfer method based on source version and access. Before cutover, compare mappings, document counts and results from the same searches and aggregations."
translatedFrom: aa3bfe669316daef5341ad1e95a45d42b10a5532
sidebar:
  label: 10. Data migration
  order: 10
---

Document counts match after migration, but daily revenue differs. Pause the cutover and find the first day that diverges. Which records, mappings and time zone settings could account for the discrepancy?

:::note[Scope]
- The target is Elasticsearch 9.5.x. The official documentation was rechecked in November 2026.
- This article does not evaluate other platforms. It only notes compatibility differences that can be confirmed from public material.
- Commands and validation scripts are in [`labs/change/data-migration.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/data-migration.console).
- The 9.5.5 check omitted the remote block. The December 18 rerun used two separate local 9.6.0 clusters for remote reindex and ECH 9.6.0 for same-cluster retries.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[Key takeaway](#key-takeaway)

## Comparing migration methods

| Method | Source | Conditions | Strengths | Limits |
| --- | --- | --- | --- | --- |
| Reindex from remote | Almost any Elasticsearch version | `reindex.remote.whitelist` in the target cluster's `elasticsearch.yml`, `_source` on the source index | Reindexed with the target mapping. No intermediate storage needed | Reads every document over the network. Slow for large volumes |
| Snapshot restore | Compatible Elasticsearch versions | The target is newer than the source and the index is within the compatibility range | Fastest. Documents are not reindexed | Brings over the source's mappings and settings as they are. Cannot be used with other platforms |
| Archive indices, searchable snapshots | Snapshots of indices created on 7.x or earlier | The archive feature in 9.x | Reads old data without reindexing | Read-only. Limited features |
| Logstash | Elasticsearch, OpenSearch and others | The Logstash `elasticsearch` input must be able to read the source | Absorbs version and platform differences. Can transform along the way | Logstash setup and throughput to manage |
| Re-collection from the source | Original logs, databases, message queues | The originals must still exist | Clean, with new mappings and new pipelines | Only within the originals' retention |

The official documentation says reindex from remote is built to work with "almost any version of Elasticsearch you are likely to encounter." On sources older than 7.10, it cannot use point in time and reads with scroll instead ([Reindex from remote](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices#reindex-remote-compatibility)). Snapshots cannot be restored to an older version, and the index has to be compatible with the target version. To bring a 7.17 index into 9.x, use the archive feature or searchable snapshots ([Snapshot compatibility](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore#snapshot-restore-version-compatibility)).

Other platforms have different snapshot formats and APIs, so do not expect snapshot restore or reindex from remote to work as is. In that case, the realistic options are reading with the Logstash `elasticsearch` input and writing with the Elasticsearch output, or collecting again from the source. Test whether the Logstash input can read a particular platform version.

## How to choose

```mermaid
flowchart TB
  A{"Can the originals<br/>be collected again?"} -- Yes --> B["Re-collect from the source<br/>with new mappings and pipelines"]
  A -- No --> C{"Is the source<br/>Elasticsearch?"}
  C -- No --> D["Logstash"]
  C -- Yes --> E{"Do the mappings<br/>need to change?"}
  E -- No --> F{"Are the indices<br/>compatible with 9.x?"}
  F -- Yes --> G["Snapshot restore"]
  F -- "No, 7.x or earlier" --> H["Archive indices<br/>or reindex from remote"]
  E -- Yes --> I["Reindex from remote"]
```

- If you want to use the migration to clean up mappings, reindex or re-collection fits better than snapshots. Snapshots carry over the source's problems too.
- For logs with a fixed retention period, another option is not moving old data at all and keeping the source cluster read-only for the rest of the retention period. Check the version conditions for searching both together with cross-cluster search ([also check in 08](../08-major-upgrade/#also-check)).
- For large volumes, mix methods. Recent data by re-collection or reindex, old data by snapshot or archive.

## Moving mappings and lifecycle policies

Move the definitions before the data.

1. Export the source's index templates, mappings, analyzers, ingest pipelines and ILM policies.
2. Apply what changed in the target version. Check for deprecated settings, removed types and renamed options. With another platform, even settings with the same name can behave differently.
3. Create the templates and policies on the target first, and check the result with `_index_template/_simulate_index` ([04](../04-data-definitions/#apis-to-check-before-applying)).
4. For logs or metrics, decide whether to take the opportunity to move to data streams with LogsDB or TSDS ([Data 03](../../data/03-storage-footprint/), [Data 07](../../data/07-time-series/)).

Be especially careful with analyzers. The same sentence gives different search results if the tokenizer and filters differ. Run the same sentences through `_analyze` on the source and the target and compare the tokens.

## Running reindex from remote

```yaml
# elasticsearch.yml on the target cluster. Needs a node restart
reindex.remote.whitelist: ["old-es-01:9200", "old-es-02:9200"]
```

If the source uses a certificate from a private CA, configure the target nodes to trust that CA ([Remote reindex with a private CA](https://www.elastic.co/docs/manage-data/migrate/migrate-from-a-self-managed-cluster-with-a-self-signed-certificate-using-remote-reindex)).

```console
POST _reindex?wait_for_completion=false
{
  "source": {
    "remote": {
      "host": "https://old-es-01:9200",
      "username": "migrator",
      "password": "<secret>"
    },
    "index": "app-logs-2026.10.*",
    "size": 2000,
    "query": { "range": { "@timestamp": { "lt": "2026-11-01" } } }
  },
  "dest": {
    "index": "logs-app-default",
    "op_type": "create"
  }
}

# Progress
GET _tasks?actions=*reindex&detailed=true
```

- Writing into a data stream needs `op_type: create`.
- Remote reindex does not support slicing. To raise throughput, split by index or time range and run several requests at once. Watch the load on the source cluster too.
- `size` in the remote request is the batch size. Remote reindex receives batches into an on-heap buffer on the target node (100MB maximum by default), so lower `size` for large documents.
- Failed documents are recorded in `failures` in the response. Most are documents that do not fit the target mapping.

## Validation

Do not stop once the document counts match. Check in four steps.

| Step | How | Expected result |
| --- | --- | --- |
| Document counts | Compare `_count` for the same time range and conditions | Equal. If not, split the range to narrow down where they differ |
| Sample documents | Pick a random sample by ID or unique key and compare field by field | Equal apart from intended transformations |
| Aggregation results | Run the aggregations used by key dashboards and reports on both sides | Equal. For approximate aggregations (cardinality and so on), set the tolerance in advance |
| Search results | Compare top results of representative queries | If you changed analyzers, you must be able to explain the differences |

```console
# Document counts per day. Run the same request on the source and the target and compare
GET logs-app-default/_search
{
  "size": 0,
  "query": { "range": { "@timestamp": { "gte": "2026-10-01", "lt": "2026-11-01" } } },
  "aggs": {
    "per_day": { "date_histogram": { "field": "@timestamp", "calendar_interval": "day", "time_zone": "Asia/Seoul" } }
  }
}
```

When comparing by day, use the same `time_zone` on both sides. Without the time zone, day boundaries move and every day looks slightly off. Also check whether the source system stored dates without a time zone. For matching counts against the originals, the approach in [Ingest 05](../../ingest/05-count-reconciliation/) can be used as is.

### Why matching counts can hide drift

**Remote copy.** Two local 9.6.0 clusters copied the 4,500 of 5,000 documents dated before November 1, in batches of 2,000. Each fresh destination took three batches (276 / 179 ms). Retrying the same IDs with `create` created zero and reported 4,500 conflicts each time (71 / 45 ms). Destination count divided by eligible source count was always 100%. Loopback leaves older versions, OpenSearch compatibility, TLS and WAN throughput untested. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-remote.json)

**Changed destination.** On a regular ECH 9.6.0 index I copied 41 documents and changed one sequence from 1 to 99. In both trials [`create` with `conflicts: proceed`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) reported 41 conflicts and an empty failure list. The count stayed at 41 but the sum remained 317 instead of 219. Default overwrite updated all 41 documents and restored the sum to 219 both times.

Conflict rate is `version_conflicts / total`. At 100% this request added nothing. Decide which side owns changes before overwriting, then compare values by ID. Equal sums can hide offsetting errors. A data stream destination requires `create`. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-migration.json)

A partial conflict still needs a decision. In [two 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries), only the first of three IDs already existed at the destination. Its source value was 1 and its destination value was 99. With `create` and `conflicts: proceed`, two inserts succeeded and one conflict preserved 99. From the same initial state, default writes inserted two and changed 99 to 1. Both destinations ended with three documents.

## Cutover order

```mermaid
flowchart LR
  A["Move definitions<br/>templates, pipelines, policies"] --> B["Move historical data"]
  B --> C["Dual writes<br/>new data to both sides"]
  C --> D["Validate<br/>counts, samples, aggregations"]
  D --> E["Switch reads<br/>dashboards, applications"]
  E --> F["Observation period"]
  F --> G["Stop writes<br/>source becomes read-only"]
  G --> H["Retire the source"]
```

- Data that arrives while historical data is being moved is handled by dual writes. Write to both sides from the ingest layer, or have two consumers on the queue. Set one cutoff time for the migration: everything before it is filled by the migration, everything after it by dual writes. Then no period overlaps or goes missing.
- If applications point at an alias instead of an index name, the cutover is a single alias swap.
- Keep writing to the source during the observation period even after reads have switched. If something goes wrong, only the reads need to switch back.
- Move Kibana objects (dashboards, rules) with the methods in [05](../05-kibana-objects/) and [06](../06-dashboards-as-code/). Visualization objects from other platforms have a different format, so plan on rebuilding them.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Run the same business queries on both sides before cutover.**

Matching counts can hide aggregations that changed with the mapping. If results diverge, align the comparison window and check field types before repeating the test.

</aside>

| Decision | Guide |
| --- | --- |
| Method | Reindex from remote or re-collection to clean up mappings, snapshots to move fast, Logstash or re-collection for other platforms |
| Large volumes | Re-collect or reindex recent data; use snapshots or archives for older data |
| Order | Move definitions such as templates, pipelines and ILM before data, and check them with simulate |
| Analyzers | Run the same text through `_analyze` on both sides and compare the tokens |
| Reindex from remote | `op_type: create` for data streams. No slicing, so split by time range and run in parallel. Lower `size` for large documents |
| Validation | Four steps: document counts, sample documents, aggregation results, search results. Use the same `time_zone` for per-day comparisons |
| Cutover | Split migration and dual ingest at one cutoff time. Switch reads with an alias and keep writing to the source during the observation period |

## References

- [Reindex indices examples (including remote)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices)
- [Reindex from a self-managed cluster using a private CA](https://www.elastic.co/docs/manage-data/migrate/migrate-from-a-self-managed-cluster-with-a-self-signed-certificate-using-remote-reindex)
- [Reindex data stream API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-data-stream)
- [Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)
- [Reading indices from older Elasticsearch versions](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/reading-indices-from-older-elasticsearch-versions)
