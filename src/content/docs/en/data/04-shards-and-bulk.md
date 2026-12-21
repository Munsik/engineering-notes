---
title: "Sizing Elasticsearch shards and bulk requests"
description: "Estimate the primary count from volume and target shard size. Benchmark increasing bulk sizes with real documents and check for uneven writes across shards."
translatedFrom: fe714baab075483a8387de36e853ba337050521c
sidebar:
  label: 04. Shards and bulk
  order: 4
---

Larger bulk requests lengthen the queue on just one node. Should you increase the batch size again or investigate a hot shard? Trace how a single request splits across primary shards.

:::note[Scope]
- The tests used self-managed Elasticsearch 9.5.5 and 9.6.0 and Elastic Cloud Hosted (ECH) 9.6.0. I checked the guidance on shard placement, bulk sizing, and tenant access on December 21, 2026.
- On Elastic Cloud Serverless, Elastic manages and adjusts sharding automatically, and custom routing is not available ([Differences from other Elasticsearch offerings](https://www.elastic.co/docs/deploy-manage/deploy/elastic-cloud/differences-from-other-elasticsearch-offerings)). The shard count decisions in this article do not apply to Serverless.
- The [original experiment](https://github.com/Munsik/engineering-notes/tree/main/labs/data/shards-and-bulk) ran on one 9.5.5 node with one vCPU and a 1 GB JVM heap. I measured distributed performance separately on three hot nodes in Elastic Cloud Hosted 9.6.0 on December 20, 2026.
:::

[Key takeaway](#key-takeaway)

## What each shard costs

If writes saturate one node while another sits idle, more primaries can put the second node’s CPU and storage to work. Throughput can increase when placement spreads the primaries across nodes, routing spreads the documents and clients keep enough requests in flight. A single-node test cannot measure that benefit ([shard distribution](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards), [parallel indexing](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)).

A shard is a Lucene index ([01](../01-segments/#a-shard-is-a-lucene-index)). Each shard has its own segments, mappings and statistics, so the same data costs more to manage when it is spread over more shards.

| Cost | What happens | Source |
| --- | --- | --- |
| Search | A search runs one thread per shard. Many shards use up the search thread pool quickly | [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |
| Heap | Each index, shard, segment and mapped field uses heap. Each segment also keeps its own copy of field names | Same page |
| Master | Keep fewer than 3,000 indices per 1GB of heap on master-eligible nodes | Same page |
| Cluster limit | `cluster.max_shards_per_node` defaults to 1,000. The limit is this value times the number of non-frozen data nodes. Frozen has its own `cluster.max_shards_per_node.frozen`, default 3,000 | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |

The cluster limit counts all primary and replica shards of open indices, including unassigned shards. Hitting it can block index creation, snapshot restores, or reopening a closed index. [Placement limits](https://www.elastic.co/docs/reference/elasticsearch/index-settings/total-shards-per-node) use `cluster.routing.allocation.total_shards_per_node` across all indices or `index.routing.allocation.total_shards_per_node` for one index. These limits can leave shards [unassigned](https://www.elastic.co/docs/troubleshoot/elasticsearch/increase-shard-limit) if too few nodes qualify.

### Size guidelines

The starting point in the official guide ([Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)):

- Keep each shard between 10GB and 50GB.
- Keep each shard under 200 million documents. Lucene's hard limit is 2,147,483,519 documents per shard, and documents marked as deleted count toward it.
- With ILM, set rollover `max_primary_shard_size` to 50GB and `min_primary_shard_size` to 10GB.

The guide treats these ranges as a starting point, to be confirmed by benchmarking on your own hardware and data.

### Default rollover conditions

Check which policy applies first. The original ILM policy response is unavailable. The data stream lifecycle defaults below can change across versions.

| Management | Conditions to check | Where to look |
| --- | --- | --- |
| Built-in ILM `logs` policy | `max_age`, `max_primary_shard_size` | `GET _ilm/policy/logs` |
| Data stream lifecycle | `max_age=auto`, `max_primary_shard_size=50gb`, `min_docs=1`, `max_primary_shard_docs=200000000` | Default of [`cluster.lifecycle.default.rollover`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings) |

With `max_age` alone, even a non-empty data stream with very little data gets a new index every period, and small shards pile up. The official guide also recommends `max_primary_shard_size` over `max_age` when the retention policy allows it.

## How bulk and shards interact

On the coordinating node, a bulk request is split by target shard and each part goes to that shard's primary.

```mermaid
flowchart LR
    C["Client<br/>_bulk 1,000 docs"] --> CO["Coordinating node<br/>computes target shard per doc"]
    CO --> S0["shard 0<br/>about 50 docs"]
    CO --> S1["shard 1<br/>about 50 docs"]
    CO --> SD["..."]
    CO --> S19["shard 19<br/>about 50 docs"]
```

Each shard that receives documents incurs work. The diagram assumes an even split. With the default [translog settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/translog), the primary and all allocated replicas sync the translog to disk before acknowledging success.

The single-node test had no replicas or competing writes. I divided the increase in `indices.bulk.total_operations` by the client request count over the same interval. With other writes in flight, this ratio cannot tell you how a particular request split.

### Measured: bulk size x primary shard count

One client sent synthetic documents sequentially to indices with 1, 5 and 20 primaries, zero replicas, `refresh_interval: 30s` and auto-generated IDs. The input seed changed between runs and was shared within each run. The single-document case indexed 5,000 documents in total, batches of ten indexed 30,000 and the rest indexed 100,000.
Every column shows run 1 / run 2, including the second run after the node restart. The [measurement script](https://github.com/Munsik/engineering-notes/blob/main/labs/data/shards-and-bulk/run.py) divides the length of the last request body in each case by 1,024. The ASCII payload includes action lines and newlines.

Documents indexed per second:

| Documents per request | Last request (KiB) | 1 primary | 5 primaries | 20 primaries |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.8 / 0.8 | 328 / 235 | 468 / 389 | 502 / 539 |
| 10 | 7.7 / 7.7 | 3,343 / 2,244 | 2,220 / 2,297 | 1,529 / 1,682 |
| 100 | 76.4 / 75.5 | 18,446 / 11,618 | 10,831 / 12,748 | 4,650 / 5,723 |
| 1,000 | 758.1 / 756.5 | 29,600 / 24,778 | 26,225 / 25,314 | 18,430 / 20,733 |
| 5,000 | 3,787.5 / 3,784.0 | 30,731 / 27,355 | 30,301 / 28,912 | 27,032 / 27,907 |

Elasticsearch CPU milliseconds per 1,000 documents. Parentheses show the increase in node bulk operations divided by client requests.

| Bulk size | 1 primary | 5 primaries | 20 primaries |
| --- | --- | --- | --- |
| 1 | 1,904.0 (1.00) / 3,210.0 (1.00) | 1,028.0 (1.00) / 1,594.0 (1.00) | 968.0 (1.00) / 940.0 (1.00) |
| 10 | 165.3 (1.00) / 337.3 (1.00) | 207.0 (4.46) / 239.7 (4.47) | 301.3 (8.05) / 295.7 (8.03) |
| 100 | 35.7 (1.00) / 69.3 (1.00) | 55.1 (5.00) / 50.4 (5.00) | 105.7 (19.87) / 94.7 (19.88) |
| 1,000 | 25.4 (1.00) / 33.7 (1.00) | 31.3 (5.00) / 32.5 (5.00) | 40.2 (20.00) / 41.0 (20.00) |
| 5,000 | 26.6 (1.00) / 30.7 (1.00) | 29.4 (5.00) / 29.9 (5.00) | 32.4 (20.00) / 33.1 (20.00) |

The `write` pool recorded zero rejections in every condition. The test did not record rejections in `write_coordination`. Raw results are in [`results/A_bulk_shards.csv`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/shards-and-bulk/results/A_bulk_shards.csv).

- **Batches of 1,000 delivered 36.7 to 105.4 times the throughput of single writes.** The ratios pair the same run and primary count. Different input totals and durations prevent isolating the fixed cost per request.
- With 100 documents and 20 primaries, the two runs averaged 19.87 and 19.88 shard operations per request. That gives about five documents per operation on average. Individual shards can receive different counts.
- **The ranking reversed at 5,000 documents per request.** With one primary as the baseline, 20 primaries delivered 12.0% less throughput in run 1 and 2.0% more in run 2. One primary always ran first, so these observations cannot separate restart and order effects.
- A third run repeated only the one-primary condition to investigate warm-up. In table order it produced 292 / 2,714 / 16,135 / 29,902 / 31,572 documents per second. No other primary count ran in that round, so it stays outside the paired comparison.

### Reversing the order on 9.6.0

On December 20, 2026, I used a fresh Elasticsearch 9.6.0 Basic node on Rancher Desktop for each run. After warming up with 3,000 documents in a separate index, I indexed the same 20,000 synthetic documents per configuration. A batch size of 1,000 means 20 requests. If each hit all 20 primaries, I expected 400 shard operations. Run 2 reversed the table order.

| Primaries | Documents per request | Shard operations in each run | Docs/s, run 1 | Docs/s, run 2 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1,000 | 20 | 29,174 | 45,389 |
| 20 | 1,000 | 400 | 18,958 | 20,442 |
| 20 | 5,000 | 80 | 38,551 | 24,059 |
| 1 | 5,000 | 4 | 55,197 | 23,007 |

Each configuration stored all 20,000 documents without errors and matched the expected primary bulk count. The ranking at 5,000 documents reversed again. One run per order cannot establish the cause. The rate divides 20,000 by the sum of curl request times in seconds, excluding gaps and the final refresh. The input and timer differ from the 9.5.5 study, so the two studies cannot measure a version speedup. [Code and observations](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/bulk)

### Distributing writes across three ECH nodes

In the [two-container trial](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/distribution), both nodes shared two vCPUs and storage in one VM. Moving from one primary to two spread writes across nodes, but the throughput ranking reversed between runs. The trial cannot predict the benefit of adding an independent server.

The [separate ECH 9.6.0 test](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/ech) varied the primary count on a fixed set of three hot nodes. I excluded a warm-up that lost access to a shard during deployment and restarted with fresh indices after the cluster returned to green.

Each target allowed one shard per node and had zero replicas. I reindexed the same 20,000 synthetic documents into one or three primaries. I fixed `_reindex` at three slices and a source batch size of 500. After one warm-up per condition, the order was 1→3, 3→1, 3→1, 1→3.

| Primaries | Documents by shard | Four durations (ms) | Median of per-run documents/s |
| ---: | --- | --- | ---: |
| 1 | 20,000 on one node | 198 / 219 / 211 / 170 | 97,898 |
| 3 | 6,685 / 6,628 / 6,687 on three nodes | 202 / 183 / 185 / 197 | 104,815 |

For each run I divided the document count by the reindex response’s `took` in seconds. The median rate was 7.1% higher with three primaries. Yet the first run won all four pairs. Both times the single primary went first, it ran on the same node. Each run lasted less than 0.22 seconds. That leaves little evidence for predicting a capacity gain.

A separate direct `_bulk` request added 5,000 documents per index. Each request produced one or three primary operations, respectively. Seven of eight responses reported `took: 0`, so I excluded these values from speed calculations. All eight indices finished with 25,000 documents and a sequence sum of 312,487,500.

### Reversing the order on each node

In the [follow-up](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/ech/crossover.json), I increased the input to 100,000 documents. Each node hosted the single primary twice, once going first and once going second. Each run used a fresh index. With three primaries, each node held one.

| Single primary on | Order | One primary (ms) | Three primaries (ms) |
| --- | --- | ---: | ---: |
| A | 1→3 | 942 | 912 |
| B | 3→1 | 920 | 872 |
| C | 1→3 | 889 | 904 |
| A | 3→1 | 897 | 856 |
| B | 1→3 | 812 | 947 |
| C | 3→1 | 886 | 912 |

The three primary shards held 33,436, 33,183, and 33,381 documents. The node hosting each shard varied across runs. Three primaries finished faster in three of six pairs. They won both comparisons when the single primary was on A and neither when it was on C. The two configurations split the wins on B. Median per-run rates were 111,984 documents/s for one primary and 110,134 for three, reversing the earlier ranking.

Writes spread across the nodes. Every reindex run included source reads and finished in under a second. CPU samples covered only the boundaries of each phase. These measurements cannot establish sustained single-node capacity or attribute the differences to node speed or merges.

For a capacity test, hold the document mix and batch size fixed. Increase concurrency in steps. At each step, compare successful writes, latency, rejections, CPU and disk waits per node, and merges over equal intervals. Defer a capacity claim if latency or errors exceed your limits at the target load, even when throughput rises. [Key takeaway](#key-takeaway)

### Replicas and individual search latency

I chose two indices with a single primary on the same node and added two replicas to one index. Each `_msearch` contained 48 range queries with grouped aggregations at a concurrency limit of four. With the request cache off, I warmed up both arms, compared four pairs, swapped the replica counts and repeated the test.

Without replicas, one node handled all 384 searches. With two replicas, the primary handled 126 and the replicas together handled 258. Median elapsed time across eight batches of 48 fell from 37 ms to 34 ms, while **individual p95 over 384 searches per condition was 4 ms in both**. Before the swap, the batch medians were 40 ms with zero replicas and 34 ms with two. After the swap they were 33.5 ms and 34 ms. The pooled 3 ms difference did not hold across both phases.

Each search [selects one copy per shard](https://www.elastic.co/docs/deploy-manage/distributed-architecture/reading-and-writing-documents), so concurrent searches can use different copies. If all nodes already serve traffic, additional copies can reduce filesystem cache per copy. Apply the [search tuning guidance](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed) and measure batch time and individual latency separately at the same load.

### Comparing with the official recommendation

The official documentation does not set bulk size by document count. It recommends starting at 100 documents on a single node with one shard and doubling until throughput flattens. If results are similar, pick the smaller size, and keep each request under a few tens of MB because many concurrent requests put pressure on memory ([Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)).
These observations leave the plateau unresolved. Try additional sizes between 1,000 and 5,000 documents and compare request latency and rejections as well as throughput.

Related defaults:

| Item | Default | Source |
| --- | --- | --- |
| `write` thread pool size | Number of allocated processors. Handles shard-level writes and ingest processors | [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) |
| `write` queue size | `max(10000, processors x 750)`. 10,000 up to 9.1 | Same page |
| `write_coordination` thread pool | Since 9.1. Handles bulk request coordination. Size is the processor count, queue 10,000. Up to 9.0 the `write` pool did this too | Same page |
| Maximum HTTP request size | `http.max_content_length` defaults to 100 MB | [Bulk API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk) |
| Indexing pressure | `indexing_pressure.memory.limit` defaults to 10% of heap. At the limit, the node rejects new coordinating and primary operations. Replica operations have a threshold of 1.5 times that limit. | [Indexing pressure](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-pressure-settings) |

Inspect `errors` and each item’s status in the [bulk response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk). If only some items returned 429, retry just those items with [randomized exponential backoff](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed). As you increase concurrency, check for queues and rejections on the nodes handling the busiest shards.

## Multi-tenant design

**Correction · December 21, 2026.** We withdraw the recommendation to enforce tenant access with a filtered alias. In [two isolated trials](https://github.com/Munsik/engineering-notes/tree/4082cfa8d1cd5db7f245c0f2c23eb53931a65f6e/labs/editorial-103/visibility), the same administrator ran the same search against the index and the alias. The index returned two documents each for A and B. The alias returned only the two for A. Both trials tested search scope. Verify tenant permissions separately.

When data has to be separated per customer or business unit (tenant), there are three common approaches.

| Approach | Structure | Benefit | Cost and limits |
| --- | --- | --- | --- |
| Data stream per tenant | One per tenant, such as `logs-app-tenant042` | Easy to vary retention, permissions and deletion per tenant | Shard count grows with tenant count. Many small shards |
| Shared data stream + tenant field | Store `tenant.id` in each document | Adding a tenant does not require a separate shard | Retention is harder to vary by tenant. [Filtered aliases](https://www.elastic.co/docs/deploy-manage/security/limitations) cannot securely restrict access to documents. |
| Shared index + custom routing | Pass the value of `tenant.id` as the routing value | With default partitioning, a search using the same routing value targets one shard per index | A large tenant can concentrate writes. Data streams require [`allow_custom_routing`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index) in the template at creation. Serverless does not support custom routing. |

### Measured: 300 per-tenant data streams versus shared data streams

The scenario is 100 tenants x 3 datasets (app, access, audit). The same 300,000 documents were indexed in two layouts. All logsdb, one primary, zero replicas.

- Per tenant: 300 data streams such as `mt-tenant-042-app`
- Shared: 3 data streams such as `mt-shared-app`, with `tenant.id` in each document

| Item | Per tenant (300) | Shared (3) |
| --- | --- | --- |
| Added shards | 300 | 3 |
| Added segments | 653 / 657 | 4 / 4 |
| Cluster state size (metadata, routing table JSON) | About 800KB more | About 8KB more |
| Estimated field mapping heap on the data node | 17.2MB | 0.17MB |
| Storage (primary) | 64.06 / 64.03 MB | 38.53 / 38.54 MB |
| Documents indexed per second | 4,285 / 4,853 | 14,285 / 16,961 |
| CPU per 1,000 documents | 191.0 / 152.5 ms | 47.6 / 38.0 ms |
| Pieces per bulk | 300 | 3 |
| Query for one tenant (log level aggregation) | 14.5 / 8.4ms | 14.3 / 7.3ms |
| Aggregation across all tenants (`mt-*`, time range + tenant terms) | 245.4 / 187.0 ms | 15.6 / 9.8 ms |

The field mapping heap estimate is `indices.mappings.total_estimated_overhead_in_bytes` from `GET _nodes/stats`. Raw results are in [`results/B_multitenant.csv`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/shards-and-bulk/results/B_multitenant.csv).

The [test driver](https://github.com/Munsik/engineering-notes/blob/main/labs/data/shards-and-bulk/run.py) reused the same input for both layouts within each run. It changed the seed between runs and always tested the per-tenant layout first. Indexing time includes request construction and the final refresh. Query times are client medians over 20 searches for one tenant and 10 aggregations across tenants.

- Shared streams indexed **3.33 and 3.49 times** as many documents per second as separate streams. Spreading 5,000 documents across 300 shards left about 17 per shard. The test did not isolate the effects of index creation or execution order.
- Separate streams used **1.66 and 1.66 times** the primary storage of shared streams. Single-tenant medians differed by 0.2 ms and 1.1 ms. The all-tenant aggregation took 15.7 and 19.1 times as long. For one tenant the test compared selecting dedicated indices with filtering on `tenant.id` in shared indices.
- Deduplicated mapping size increased by 357 bytes in each layout. The **estimated increase** in data-node mapping heap was 100 times as large with separate streams. This measures neither actual JVM usage nor a safe tenant count.

[Self-managed Platinum and Enterprise](https://www.elastic.co/pricing/self-managed) include document-level security. For ECH, verify the [subscription](https://www.elastic.co/subscriptions) on the deployment. Test [document-level security](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) with read-only accounts. Verify that each account can read only its tenant’s documents. Another role granting unrestricted reads on the same index can remove the restriction. Control writes separately. This benchmark did not test access controls, retention, or deletion deadlines. If sharing cannot meet those requirements, separate the tenants and measure shard counts and sizes before and after rollover.

## When writes pile onto one shard or node

Hot spotting is uneven resource usage across nodes. Typical causes are hardware differences, shard placement, and writes concentrated on particular indices ([Hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)).

### Measured: one shard grows because of routing skew

On one node, the test routed 200,000 synthetic documents across four primaries. For each document, the generator assigned `tenant-000` with 70% probability. Otherwise it kept the original tenant, which could also be `tenant-000`. The resulting tenant ID served as the routing value. This table covers one run.

| shard | Documents | Size | Cumulative indexing time |
| --- | --- | --- | --- |
| 0 | 23,841 | 9.6MB | 855ms |
| 1 | 15,079 | 6.3MB | 497ms |
| 2 | 12,087 | 5.2MB | 468ms |
| 3 | 148,993 | 53.7MB | 5,299ms |

Shard 3 accounted for 74.5% of documents (148,993/200,000) and 74.4% of cumulative indexing time (5,299/7,119 ms). A single node cannot show how CPU usage or write queues would differ across nodes. With default routing partitioning, adding primaries still sends all documents with the same routing value to one shard.
`index.routing_partition_size` can spread one routing value over several shards, but it can only be set at index creation, cannot be combined with join fields, and increases the number of shards each request searches ([_routing field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field)). Partitioning requires `_routing`. Omitting an existing document’s routing value where the mapping permits it can put the same ID on a second shard. If one large tenant continues to dominate writes, test a separate index for that tenant. Raw results are in [`results/C_skew.json`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/shards-and-bulk/results/C_skew.json).

### Diagnosis order

The examples select fields from the [hot spotting guide](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting). From 9.1 onward, include `write_coordination` to check for rejections during bulk coordination. The revised examples include a primary flag and have not been rerun in this form.

```mermaid
flowchart TD
    A["Only some nodes show<br/>high CPU or queues"] --> B["1. Compare node resources<br/>_cat/nodes"]
    B --> C{"Do hardware or heap<br/>differ between nodes?"}
    C -- Yes --> H["Align hardware and JVM settings first"]
    C -- No --> D["2. Write queue and rejections<br/>_cat/thread_pool/write"]
    D --> E["3. Shard placement and size<br/>_cat/allocation, _cat/shards"]
    E --> F["4. Which shards receive writes<br/>_stats/indexing?level=shards"]
    F --> G{"Cause"}
    G -- "Shards of a write-heavy index<br/>sit on only some nodes" --> G1["Check spare capacity and allocation rules<br/>Test spreading primaries"]
    G -- "Routing skew" --> G2["Split out large tenants,<br/>redesign routing"]
    G -- "Uneven shard sizes" --> G3["Base rollover<br/>on size"]
```

```console
GET _cat/nodes?v&s=name&h=name,node.role,heap.percent,cpu,disk.used_percent,available_processors
GET _cat/thread_pool/write,write_coordination,search?v&s=n,nn&h=n,nn,q,a,r,c
GET _cat/allocation?v&s=node&h=node,shards,disk.percent,disk.indices
GET _cat/shards?v&h=index,shard,prirep,docs,store,node&s=store:desc
GET _stats/indexing?level=shards&filter_path=indices.*.shards.*.routing.node,indices.*.shards.*.routing.primary,indices.*.shards.*.indexing.index_total
```

[`queue` and `active`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool) are point-in-time values. Sample `rejected` and `completed` twice on the same node and compare the increases. Sum the changes in `index_total` by node for shards with `routing.primary` set to `true`. Establish a new baseline after a node restart or [shard relocation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats).

### Cluster limits on creating shards

- Creating or rolling over an index or data stream fails with `this action would add [x] shards, but this cluster currently has [y]/[z] maximum normal shards open`. Raising the limit is only a stopgap. The real fix is to add nodes or reduce the number of shards ([Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)).
- Use `GET _cluster/stats?filter_path=indices.shards.total` for the total shard count and `GET _cat/count/<index>` for the document count. Before removing an [empty index](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards), verify that it is no longer a write target and that retention rules permit removal. A low document count alone is insufficient grounds for deletion.
- For indices that are no longer written to, reduce shards with shrink, or merge short-period indices with reindex.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**More primary shards do not guarantee balanced writes. Compare the actual write counts on each node.**

On ECH, one primary put all 20,000 writes on one node. With three primaries, three nodes shared the writes. Match the increase in each shard’s indexing count to the node hosting its primary during the test. If writes concentrate on one node, check placement and routing. If they are balanced, check CPU and disk waits per node.

</aside>

| Decision | Guideline |
| --- | --- |
| Primary shard count | Start from target size and expected volume. If writes concentrate on a few nodes, test spreading them to spare nodes and compare sustained throughput and recovery time |
| Shard size | Where retention rules permit, start with `max_primary_shard_size: 50gb`. Age alone can produce many small shards. |
| Bulk size | Vary size on identical input. Choose the smaller request if throughput is similar. |
| Bulk and shard count | Check per-shard counts and rejections. Vary request size and concurrency separately |
| Multi-tenant | Test shared streams where isolation and retention requirements permit. Separate tenants when needed to meet those requirements |
| Writes concentrated on one shard | Check the routing value distribution. With default partitioning, a given routing value selects one shard per index. |

## References

- [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)
- [Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)
- [Hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)
- [Total number of shards for an index on a single node exceeded](https://www.elastic.co/docs/troubleshoot/elasticsearch/increase-shard-limit)
- [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings)
- [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings)
- [_routing field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field)
- [Differences from other Elasticsearch offerings](https://www.elastic.co/docs/deploy-manage/deploy/elastic-cloud/differences-from-other-elasticsearch-offerings)
- Elasticsearch 9.5.5 source: [`BulkOperation.java`](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/action/bulk/BulkOperation.java)
