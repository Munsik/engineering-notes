---
title: "Recovering from Elasticsearch flood-stage write blocks"
description: "Free space after a flood-stage block. Check the high watermark on every node hosting a shard of the index, then verify the block has cleared before testing a write."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 04. Disk full
  order: 4
tags: [storage, incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

Your log index returns HTTP 429 with a `cluster_block_exception`. The error mentions `flood-stage` and `read-only-allow-delete`. If the same write fails just after you free space, which should you check first, disk usage or the index block?

:::note[Scope]
- This procedure covers self-managed Elasticsearch 9.x. We checked the [documentation](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) on December 28, 2026. We completed [two single-node runs](https://github.com/Munsik/engineering-notes/tree/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/flood-release) on Elasticsearch 9.6.0 Basic on December 20. This node management procedure does not apply to Serverless.
- Replace `water` in the [diagnostic requests](https://github.com/Munsik/engineering-notes/blob/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/disk-full.console) with the affected index. Check your permissions to monitor the cluster and index and read their settings.
:::

[Key takeaway](#key-takeaway)

## Watermarks

[Disk watermarks](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) are thresholds that govern shard placement and writes. These defaults apply to ordinary data nodes.

| Level | Used space / cap on required free space | What happens above the threshold |
| --- | --- | --- |
| low | 85% / 200GB | Elasticsearch restricts new shard allocations. Primaries of newly created indices are exempt, but their replicas are subject to the limit. |
| high | 90% / 150GB | Elasticsearch tries to move existing shards off the node. Relocation can stall if no node in the same tier meets the allocation rules. |
| flood-stage | 95% / 100GB | Elasticsearch blocks writes to every index with even one shard on that node. |

In the [block setting](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block), `allow_delete` means you can delete an entire index. Deleting individual documents can temporarily take up more space, so the block prevents it.

### On large disks, free space is the threshold

With percentage watermarks, the required free space is the smaller of the calculated amount and the cap (max headroom). The [default cap](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) applies only if the corresponding watermark is unset. Dedicated frozen nodes have a default flood-stage cap of 20GB.

For example, on a regular data node with a 10TB disk, 5% is roughly 500GB. The default cap of 100GB puts the block threshold at about 99% used. Explicitly setting the three watermarks to `85%`, `90%` and `95%` and omitting the caps requires roughly 500GB free. Check both overrides and defaults in [cluster settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings). Percentages refer to used space and byte values to free space. Use the same convention for low, high and flood stage.

## Clearing read-only

Check the failed item for a `cluster_block_exception` that cites the flood-stage watermark. A 429 alone cannot identify a disk block. For percentage settings, usage must fall below the effective high watermark. For byte settings, free space must exceed the configured value.

```mermaid
flowchart TD
    A["Confirm flood-stage in the error"] --> B["Locate the index shards and check free space per node"]
    B --> C["Free space and check shard movement"]
    C --> D{"Does each shard host meet<br/>the high watermark?"}
    D -- No --> F["Check allocation limits and capacity"]
    D -- Unknown --> G["Refresh disk statistics and settings"]
    D -- Yes --> E{"Block cleared?"}
    E -- No or unknown --> G
    E -- Yes --> H["Test an approved write on the affected path"]
```

```console
GET _cluster/settings?include_defaults=true&flat_settings=true
GET _cat/allocation?v&s=disk.percent:desc
GET _cat/indices?v&h=index,pri,rep,store.size,creation.date.string&s=store.size:desc&bytes=gb
GET _health_report/disk
GET _cat/shards/water?v
GET water/_settings?flat_settings=true
GET _cat/recovery?v&active_only=true
```

Match the nodes in the [shard list](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards) to their [disk usage](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation). Use [index sizes](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-indices) to identify candidates for removal and the [disk health report](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report) to assess the impact. If shards stay put with no [active recoveries](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-recovery), specify the index, shard number and primary flag in the [allocation explain API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) to see what prevents a move. Use `current_node` to identify the node holding a particular replica.

| Option | What to check first |
| --- | --- |
| [Add capacity](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-data-node-out-of-disk) | Check the lead time and target tier. |
| [Delete indices past their retention period](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-delete) | Confirm approval and recovery requirements. Before deleting the current write index of a data stream, roll over the stream to switch writes to a new index. |
| [Temporarily reduce replicas](https://www.elastic.co/docs/troubleshoot/elasticsearch/decrease-disk-usage-data-node) | Check whether the node holds a replica you can remove. Removing an unassigned replica frees no space. With [zero replicas](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules), losing the only copy can mean losing data. |

[Temporarily raising thresholds](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) adds no disk capacity. Record the original replica counts, watermarks and caps before temporary changes and restore them after expansion. Elasticsearch releases the block automatically once every node hosting a shard of the index has more free space than the effective high watermark requires. Confirm that `index.blocks.read_only_allow_delete` has cleared in the [index settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings) before trying an approved test write. Follow the separate procedures for [dedicated master nodes](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-master-node-out-of-disk) and [other node roles](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-other-node-out-of-disk).

If rollover changed the write index, verify the new write and the old index’s block status separately. Before resuming the backlog, match bulk item errors to the document IDs already processed.

## When disk grows for no clear reason

[`disk.used`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation) includes the operating system, other applications and the translog (a log of recent operations). `disk.indices` counts shard storage, excludes the translog and can count hard-linked files more than once. The gap alone cannot establish a leak or identify its cause.

- Check logs on the same disk and the [JVM heap dump path](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings). Never remove files by hand from the data directory.
- In [shard statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats), track `size_in_bytes` and `uncommitted_size_in_bytes` separately using `GET _stats/translog?level=shards`. Also check for a [force merge](../../data/02-merge-and-force-merge/) in progress.
- Check the [known issue affecting 9.5.0 through 9.5.2](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues). If the node holding a primary crosses its indexing pressure limit during a bulk request, some items may go unreplicated. Divergence between copies can prevent translog trimming. Unacknowledged items may appear in searches and later disappear. On the 9.5 line, upgrade to at least 9.5.3, which includes the fix.

## Preventing it

- In [ILM rollover](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover), `max_primary_shard_size: 50gb` is an example threshold for switching writes based on the largest primary shard. It sets no limit on node storage. Align the [delete phase](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-delete) with retention policy and check [ILM errors](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle) with `GET */_ilm/explain?only_errors=true`.
- The [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes ILM in Basic. Partially mounted searchable snapshots on the [frozen tier](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers) require Enterprise and a snapshot repository. See [choosing a tier](../../data/05-tiers-and-retention/).
- Check whether the other nodes in the tier have enough room to take the shards of a failed node.

<span id="how-long-did-writes-take-to-resume"></span>

## Time to resume writes

The December 18, 2026 archive covers two runs on the same three-node Elasticsearch 9.6.0 cluster on Rancher Desktop. We pinned an index with no replicas to one node and placed a 247 MiB test file on a 256 MiB memory filesystem (tmpfs). We did not fill the host disk. The archive has no license response to establish the subscription tier.

We set the disk update interval to 10 seconds. The [flood-stage](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) and high watermarks default to 95% and 90%. There is no record of setting or checking the effective values of those two thresholds in the earlier experiment.

| Three-node archive | Run 1 | Run 2 |
| --- | --- | --- |
| Usage when the block was observed | 96.55% | 96.57% |
| File creation to observed block | 7.328 s | 9.879 s |
| File removal to observed release | 9.933 s | 9.921 s |
| Write status before, during and after the block | 201 → 429 → 200 | 200 → 429 → 200 |

Usage is 100 × (1 − available bytes / total bytes). We waited 0.5 seconds between polls of the block setting. We reused the index and document ID, so only the initial creation returned 201. The first write in run 2 returned 200. The runs differed by 2.551 seconds for observing the block and 0.012 seconds for observing release.

In both runs the write during the block returned HTTP 429 with `cluster_block_exception`. After removing the file, we waited until the block setting disappeared before writing again. These runs did not test a write immediately after file removal.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks) · [disk.py](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/disk.py) · [water.json](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/water.json)

### Retrying immediately after freeing space

In the pilot for the [single-node test](https://github.com/Munsik/engineering-notes/tree/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/flood-release) on December 20, 2026, the filtered settings request returned an empty object. We stopped after 90 polls without observing a block. The empty response could not establish whether a block was active. Both formal runs read the full index settings without that filter.

Each formal run used a fresh Elasticsearch 9.6.0 Basic node with one primary shard and no replicas. In both runs, the cluster settings response listed the same `defaults` for flood stage (95%), high (90%) and the disk update interval (10 seconds). We set that interval to 10 seconds for the experiment. The product default is 30 seconds.

The procedure required a 256 MiB tmpfs with at least 253 MiB initially free. We expected to observe a block after adding a 247 MiB test file and release after removing it. The procedure allowed up to 90 settings checks per phase and called for another write with the same ID and body after release.

| Single-node observations | Run 1 | Run 2 |
| --- | --- | --- |
| Usage after observing the block | 96.56% | 96.56% |
| File creation to observed block | 8.253 s | 7.645 s |
| End of immediate retry to observed release | 10.058 s | 9.503 s |
| Create document | 201 | 201 |
| Write while blocked | 429 | 429 |
| Delete document while blocked | 429 | 429 |
| Write immediately after file removal | 429 | 429 |
| Write after observed release | 200 | 200 |

In both runs the block setting appeared as `true` and then disappeared. The next write updated the same document. Every 429 from the blocked write, document deletion and immediate retry carried `cluster_block_exception`. We added checks for these 429 responses and their error type after the first formal run. The procedure did not assume that an immediate retry would always fail.

The times in the table are observations from those two runs. The two runs differed by 0.608 s for the block and 0.555 s for release. The intervals include 0.5-second waits between polls and request processing. The release timer started after file removal in the three-node experiment and after the immediate retry finished in the single-node experiment.

The two experiments cannot establish a production retry delay. Neither measured physical disk throughput, shard relocation time or the time to clear a write backlog.

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Free disk space first when a flood-stage block stops writes. Leave the block in place while space is short.**

In both single-node runs the write immediately after file removal still returned 429. The same write returned 200 in each run after we verified that the block had cleared.

Check free space and shard movement on every node hosting a shard of the index. If any node lacks the space required by the effective high watermark, find an eligible destination in the same tier or add capacity.

If space is sufficient but the block remains, check the latest statistics and settings again. Once it clears, try an approved test write on the affected path. If the error changes, stop this procedure and investigate the new failure.

</aside>

If writes still fail, check the reason in the latest error. If a different block is in effect, stop here and investigate that setting.
