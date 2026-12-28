---
title: "Migrating OpenSearch and older Elasticsearch data to Elasticsearch 9.x"
description: "Choose a transfer method based on source version and access. Before cutover, compare mappings, document counts and the results of identical searches and aggregations."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 10. Data migration
  order: 10
tags: [changes, storage, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-25'
---

Document counts match after migration, but daily revenue differs. Pause the cutover and find the first day that diverges. Which records, mappings and time zone settings could account for the discrepancy?

:::note[Scope]
- The examples target self-managed Elasticsearch 9.6.0. See the [9.x API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) and [release notes](https://www.elastic.co/docs/release-notes/elasticsearch), checked December 24, 2026. Serverless is outside this scope.
- The 9.6.0 tests covered a remote copy between two local clusters and retries within one Hosted cluster. The figures in this article were [recomputed](https://github.com/Munsik/engineering-notes/tree/f48e1853867dfe8d494be6361a6287fcd8bb970e/labs/editorial-103/ledger-and-migration) from the stored responses of those tests and of the experiments linked below, with the same results. An earlier 9.5.5 check without individual responses was removed from the basis.
- The requests below use October in Seoul. Their date filters differ from the [original Console commands](https://github.com/Munsik/engineering-notes/blob/main/labs/change/data-migration.console) and the recorded tests. The revised requests and the OpenSearch integration are unverified.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[Key takeaway](#key-takeaway)

## Comparing migration methods

| Method | Source | Conditions | Strengths | Limits |
| --- | --- | --- | --- | --- |
| Reindex from remote | Elasticsearch | Requires `_source` and access to the remote host | Applies new mappings | Transfers matching documents over the network |
| Snapshot restore | Compatible Elasticsearch snapshot | Check the snapshot version and index creation version separately | Skips reindexing | Retains the existing mapping |
| Archive indices or searchable snapshots | Older Elasticsearch indices | Check version compatibility and subscription | Useful for occasional lookups | Read-only with limited query support for older indices |
| Logstash | Elasticsearch or OpenSearch | Requires an input that can read the source | Can transform records in transit | Check plugin compatibility and throughput |
| Replay | Original logs, database or queue | Requires access to the originals and a way to replay them | Applies new mappings and pipelines | Recovery depends on source retention |

[Remote reindex](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices) forwards the query unchanged. Use syntax the source understands. With a source running Elasticsearch 7.10 or later, 9.6.0 pages through a point in time (PIT). The request’s `scroll` parameter has no effect here. [`cluster.reindex.pit.keep_alive`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-management-settings) controls PIT lifetime and defaults to 15 minutes. Use `scroll` to adjust the search context lifetime only for sources older than 7.10.

In the [snapshot compatibility table](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore), first check that the snapshot version is no newer than the destination. Then check which version created the index. For a 9.6.0 destination, consider archive indices for 5.x and 6.x data. For 7.x, you can also consider searchable snapshots. Both features require Enterprise on [self-managed deployments, page 3](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf).

[Archive indices](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/reading-indices-from-older-elasticsearch-versions) support search and field capabilities but lack GET by document ID and write APIs. If you need writes and can read `_source`, reindex into a new index.

For Logstash, choose the [Elasticsearch input](https://www.elastic.co/docs/reference/logstash/plugins/plugins-inputs-elasticsearch) or the [OpenSearch input](https://docs.opensearch.org/latest/tools/logstash/read-from-opensearch/) for the source. Pin the versions you plan to use with the [Elasticsearch output](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch) and check sample IDs and fields. The individual plugin guides do not establish compatibility for the combination.

## How to choose

```mermaid
flowchart TB
  A{"Can the originals<br/>be collected again?"} -- Yes --> B["Re-collect from the source<br/>with new mappings and pipelines"]
  A -- No --> C{"Is the source<br/>Elasticsearch?"}
  C -- No --> D["Test the source-specific Logstash input"]
  C -- Yes --> E{"Do the mappings<br/>need to change?"}
  E -- No --> F{"Can you restore normally?"}
  F -- Yes --> G["Snapshot restore"]
  F -- No --> H["Read-only access requires a version and license check<br/>For writes, consider remote reindex"]
  E -- Yes --> I{"Is _source enabled for every document<br/>and can the destination reach the source?"}
  I -- Yes --> J["Reindex from remote"]
  I -- No --> K["Pause and recover the originals or fix connectivity"]
```

- Even if you need new mappings, [remote reindex](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) cannot copy documents when the source has `_source` disabled. Check whether you can rebuild them from the original logs or database. A regular snapshot restore preserves the existing mappings.
- If logs expire soon, consider keeping the source cluster read-only until they expire. Check the [version requirements in 08](../08-major-upgrade/#also-check) before searching across clusters.
- For large datasets, consider replaying or reindexing recent records and using compatible snapshots or archives for infrequent historical queries.

## Moving mappings and lifecycle policies

[Reindex](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) does not copy mappings, shard counts or replica counts. Prepare the destination settings first. If the source already transformed the documents, check whether [running the same pipeline again](https://www.elastic.co/docs/manage-data/migrate/migrate-data-using-reindex-api) would change the values. For example, if the source multiplied amounts by 100, skip that conversion when copying historical records.

1. For an Elasticsearch source, export index templates, mappings, analyzers, ingest pipelines and ILM policies. For other sources, record what each setting does.
2. Check which settings the destination supports and identify deprecated or removed options. Verify behavior even when the names match.
3. Create the templates and policies on the destination. Use [`_index_template/_simulate_index`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template) to inspect the settings a new index would receive ([04](../04-data-definitions/#apis-to-check-before-applying)).
4. For logs, evaluate [LogsDB](../../data/03-storage-footprint/). For time series metrics, evaluate [TSDS](../../data/07-time-series/).

Run [`_analyze`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze) on both indices with the same field and input text. Specifying `standard` on both sides can hide differences in the field analyzers.

## Running reindex from remote

```yaml
# elasticsearch.yml on the target cluster. Needs a node restart
reindex.remote.whitelist: ["old-es-01:9200", "old-es-02:9200"]
```

On self-managed clusters, allow the [source host and port](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices) on every **destination** node that can coordinate the request. Omit the scheme in the list above and include `https://` in `remote.host` below. A matching [`reindex.remote.blocklist`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-management-settings) entry blocks the connection even if the host is allowed.

On Elastic Cloud Hosted and ECE, the [default list](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-management-settings) is `["*.io:*", "*.com:*"]`. It does not cover `old-es-01:9200`. [Setting your own list replaces the defaults](https://www.elastic.co/docs/manage-data/migrate/migrate-data-using-reindex-api), so include any other sources you still need. The destination must also be able to reach the source over the network. If the source uses a private certificate authority, configure the destination to trust it ([Hosted procedure](https://www.elastic.co/docs/manage-data/migrate/migrate-from-a-self-managed-cluster-with-a-self-signed-certificate-using-remote-reindex)).

Run this request on the destination cluster. It assumes that `app-logs` covers all October transactions and that `logs-app-default` already exists as a regular data stream. Check for reused IDs across source indices and verify that the destination can parse [each document’s `@timestamp` as `date` or `date_nanos`](https://www.elastic.co/docs/manage-data/data-store/data-streams). With security enabled, [the remote user needs cluster `monitor` and source `read`, and the destination user needs `write`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex).

```console
POST _reindex?wait_for_completion=false
{
  "source": {
    "remote": {
      "host": "https://old-es-01:9200",
      "username": "migrator",
      "password": "<secret>"
    },
    "index": "app-logs",
    "size": 2000,
    "query": { "range": { "@timestamp": { "gte": "2026-10-01T00:00:00+09:00", "lt": "2026-11-01T00:00:00+09:00" } } }
  },
  "dest": {
    "index": "logs-app-default",
    "op_type": "create"
  }
}

# Replace <task_id> with the task value from the response.
GET _reindex/<task_id>
```

- The [Reindex API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) requires `op_type: create` for data streams. A version conflict stops the request above. The regular index tests below used `conflicts: proceed` to count conflicts and continue copying.
- **Check which transactions were copied before retrying.** When a regular [data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams) rolls over, writes go to a new index. If an `_id` exists only in the previous index, retrying can add a second copy of the transaction without a conflict. Once the first copy is [visible to search](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-refresh), search all of `logs-app-default` by transaction ID and compare the [`_index` and `_id`](https://www.elastic.co/docs/manage-data/data-store/data-streams/use-data-stream) of each hit. Resend only transactions you have confirmed are missing.
- [Remote reindex](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices) does not support slicing. If you split the work into parallel requests, monitor both clusters. For large documents, reduce the documents per batch (`size`) to fit the on-heap buffer, which defaults to a maximum of 100 MB.
- Since 9.5 you can [check progress by task ID](https://www.elastic.co/docs/api/elasticsearch/operation/operation-get-reindex) with `monitor`, `monitor_reindex` or `manage_reindex`. On completion, check for `error` or `response`. Inspect the response for timeouts, `failures`, `version_conflicts` and the number created. If the task cannot be found, some records may already have been written.

## Validation

Use the same transaction window and processing cutoff on both sides. Record late arrivals that have reached only one side.

| Step | How | Expected result |
| --- | --- | --- |
| Document counts | Compare [`_count`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-count) over the same time range and conditions | If counts differ, split the range to isolate the gap |
| Sample documents | Pick a random sample by ID or unique key and compare field by field | Equal apart from intended transformations |
| Aggregation results | Run the same business aggregations on both sides | Reconcile amounts against the ledger. Set tolerances in advance for estimates such as [cardinality](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-cardinality-aggregation) |
| Search results | Compare top results of representative queries | If you changed analyzers, you must be able to explain the differences |

```console
# Daily counts on the destination. On the source, use app-logs in place of logs-app-default.
GET logs-app-default/_search
{
  "size": 0,
  "query": { "range": { "@timestamp": { "gte": "2026-10-01T00:00:00+09:00", "lt": "2026-11-01T00:00:00+09:00" } } },
  "aggs": {
    "per_day": { "date_histogram": { "field": "@timestamp", "calendar_interval": "day", "time_zone": "Asia/Seoul" } }
  }
}
```

The [`range` filter](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query) includes midnight on October 1 and excludes midnight on November 1 in Seoul. [`time_zone` in `date_histogram`](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-datehistogram-aggregation) assigns matching records to local days. It does not change the filter. This query counts documents only. By default, the histogram runs from the first day with a match through the last. Suppose the source has one transaction each on October 1 and 31, but only the second reached the destination. Comparing dates present on both sides checks only October 31 and misses the loss. Check both responses for completeness, then compare each day against the ledger for all 31 days. If either response is incomplete, hold the cutover and rerun the query. For sales, compare each transaction’s amount, currency and cancellations against the ledger for the same period. Count missing and duplicate IDs separately as in [Ingest 05](../../ingest/05-count-reconciliation/).

A [separate local test](https://github.com/Munsik/engineering-notes/tree/7718abae8c1f2081a7f6dd7d3ae8150034641787/labs/editorial-103/udp-and-cutover) placed four synthetic orders around the start and end of October. In both runs, the UTC and Seoul ranges each selected two orders, but their totals were 12 and 6, respectively. With just the range set to Seoul, the UTC aggregation put the order at midnight on October 1 in the September 30 bucket. Using Seoul for both yielded 2 on October 1 and 4 on October 31. This test used a regular index and did not run the remote copy request above.

### Why matching counts can hide drift

**Remote copy.** Of [5,000 synthetic records](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/remote.py), 4,500 were dated before November 1. The test copied those records between two self-managed 9.6.0 clusters. The destination was a regular index. The request used `create`, `conflicts: proceed` and a batch size of 2,000.

| [Results in both runs](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-remote.json) | Created | Conflicts | Destination count | Elapsed time (ms) |
| --- | --- | --- | --- | --- |
| First copy into an empty index | 4,500 | 0 | 4,500 | 276 / 179 |
| Retry with the same IDs | 0 | 4,500 | 4,500 | 71 / 45 |

Each request took three batches in both runs. The destination count matched the 4,500 eligible records throughout, but the retries added nothing. Loopback timings cannot predict network throughput. Older sources, OpenSearch and TLS remain unverified.

**Changed destination.** In [two Hosted 9.6.0 runs](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-migration.json), the test copied 41 synthetic records into a regular index and changed the sequence number for ID `0` from 1 to 99. Retrying with `create` and `conflicts: proceed` produced 41 conflicts and an empty `failures` list both times. The document count held at 41. The sum of sequence numbers rose from 219 to 317 (219 − 1 + 99) and stayed there through the retry. The default write mode overwrote all 41 documents, restoring the sum to 219 in both runs. The sum covers synthetic sequence numbers.

For these tests, divide version conflicts by the number of eligible source documents established before the copy. The Hosted retry yielded 41/41. Leave the rate unreported if the eligible count is zero or unknown. Check the ledger before deciding which changes to preserve.

**Partial overlap.** In a [single-node 9.6.0 test](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries), only ID `1` of three source IDs already existed at the destination. Its source value was 1 and its destination value was 99. In both runs, `create` with `conflicts: proceed` inserted two records and left 99 in place after one conflict. From the same initial state, default writes inserted two records and updated one, restoring 1. The test checked the insert, update and conflict counts and read back ID `1`.

If you combine multiple source indices, check whether the [same ID](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices) identifies the same transaction. If the transactions differ, give each a unique destination ID before copying. If they are versions of one transaction, preserve the version the ledger identifies as current.

In a [self-managed 9.6.0 Trial test](https://github.com/Munsik/engineering-notes/tree/1529192e3647b7408def5ec0ba0f0e2ff0a3f4d6/labs/editorial-103/routing-and-identity), east and west each used IDs 1 and 2 for distinct transactions. The amounts were 10 and 40 in east and 20 and 30 in west. We ran one `_reindex` request per source using default writes. The destination did not exist beforehand, so the first request created it as a regular index. Copying east first left 20 and 30. Copying west first left 10 and 40. Both destinations held two transactions totaling 50. The ledger showed four totaling 100. Prefixing each ID with its source name in a fresh destination preserved all four amounts. Both runs with synthetic transactions agreed. The order here applies only to two sequential requests.

### Replaying a canceled order

In a [self-managed Elasticsearch 9.6.0 Trial test](https://github.com/Munsik/engineering-notes/tree/5c5ffec1949a5d381d1f446d4ae4f1127a0808ad/labs/editorial-103/retries-and-revisions), the ledger showed order A as canceled and B as paid. An older copy listed both as paid. We started with two ordinary destination indices, each containing only the cancellation for A.

The default write changed A back to paid. With `create` and `conflicts: proceed`, one conflict left A canceled. Both methods added B and ended with two documents. Keeping the destination value was correct here because the cancellation was the latest change. Defer cutover if the ledger cannot establish which value is current.

We also copied A alone into a regular data stream. Retrying with the same ID produced one conflict. After rollover, the same request succeeded without a conflict. A search across the stream found one copy of A in each of two indices. Both tests gave the same results on a second run with fresh nodes. Each used synthetic data on a single node.

[Use these results to decide on cutover](#key-takeaway)

## Cutover order

**Check the change log before deleting a transaction missing from a query.** In [two trials on self-managed Elasticsearch 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/5887aeb18e2809af14e3e919a5596d9f726f864f/labs/editorial-103/bulk-and-deletes), we copied transactions A and C for January 1, 2026 (UTC) between regular indices in the same cluster. In one case we deleted C at the source. In the other we corrected its date to January 2. Rerunning `_reindex` for January 1 updated only A and deleted nothing in either case. Both destinations still held A and C. Only after confirming the source deletion did we remove C at that destination and verify that both sides held only A. If the date changed, reconcile C under its new date before switching reads.

```mermaid
flowchart TB
  A["Prepare definitions and start capturing changes"] --> B["Copy history and replay changes"]
  B --> C{"Do the records match the ledger?"}
  C -- No --> D["Hold cutover and investigate"]
  C -- Unknown --> D
  C -- Yes --> E["Switch reads and monitor both sides"]
  E --> F{"Have checks and the rollback window ended?"}
  F -- No --> H["Keep source writes active and recheck"]
  F -- Yes --> G["Verify the new write path, stop source writes and reconcile final changes"]
```

- Record a starting position in the change log before copying history. An October 31 sale that arrives on November 1 after the copy can fall through both paths if you split them by transaction time alone. From the recorded position, replay late arrivals, updates, cancellations and deletions. Check for duplicate retries by transaction ID.
- Within a cluster you can swap an [alias](https://www.elastic.co/docs/manage-data/data-store/aliases) between targets of the same type. Set `must_exist: true` on `remove` to stop the swap if the old association is missing, then inspect the result. Moving between clusters also requires changing where the application connects.
- Keep the source up to date during the observation period. Before switching reads back, check the last processed position and reconcile individual transactions. If the source is behind, replay the missing changes first.
- Before stopping source writes, send a test transaction through the new path and verify it in both the ledger and the destination. Keep source writes active if you cannot verify the result.
- For Kibana dashboards and rules, follow [05](../05-kibana-objects/) and [06](../06-dashboards-as-code/). Check separately whether you can migrate visualization objects from other platforms.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Pause cutover if sales totals differ, even when document counts match.**

In the Hosted test, the record count stayed at 41 while the sum of sequence numbers changed from 219 to 317. As the migration owner, align the time windows and amount field types. Check each transaction ID, amount and cancellation against the ledger for the affected day. Reconsider switching reads only after applying late changes and reconciling every transaction with the ledger.

</aside>

| Decision | Guide |
| --- | --- |
| Method | For new mappings, consider remote reindex or replay. For existing mappings, check snapshot compatibility |
| Large volumes | Separate recent and historical write requirements. Time a sample migration |
| Order | Prepare templates, pipelines and ILM first. Check settings for the new index |
| Analyzers | Compare tokens for the same text in the corresponding fields |
| Remote reindex | Use `op_type: create` for data streams. On conflict, compare existing values and change history |
| Validation | Align filters and day boundaries. Compare counts, individual transactions, aggregations and search results |
| Cutover | Resolve gaps and duplicates before switching reads. Check source progress before rolling back |

## References

- [Reindex indices examples (including remote)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-indices)
- [Reindex from a self-managed cluster using a private CA](https://www.elastic.co/docs/manage-data/migrate/migrate-from-a-self-managed-cluster-with-a-self-signed-certificate-using-remote-reindex)
- [Searchable snapshot subscription requirements](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)
- [Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)
- [Reading indices from older Elasticsearch versions](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/reading-indices-from-older-elasticsearch-versions)
