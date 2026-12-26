---
title: "Recovering from Elasticsearch flood-stage write blocks"
description: "Free disk space and check shard relocation. Elasticsearch automatically removes the write block once disk usage drops below the high watermark."
translatedFrom: a49adf0319a4c9e5ffbe63aea3985261c783ba4c
sidebar:
  label: 04. Disk full
  order: 4
---

Your log index returns HTTP 429 with a `cluster_block_exception`. The error mentions `flood-stage` and `read-only-allow-delete`. If the same write fails just after you free space, which should you check first, disk usage or the index block?

:::note[Scope]
- Self-managed Elasticsearch 9.x. We checked the [documentation](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) on December 20, 2026 and [ran two trials](https://github.com/Munsik/engineering-notes/tree/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/flood-release) on 9.6.0 Basic. This node management procedure does not apply to Serverless.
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

For example, on a regular data node with a 10TB disk, 5% is roughly 500GB. The default cap of 100GB puts the block threshold at about 99% used. Explicitly setting flood-stage to `95%` and omitting the cap requires roughly 500GB free. Check both overrides and defaults in [cluster settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings). A threshold in bytes refers to free space.

## Clearing read-only

```mermaid
flowchart TD
    A["Confirm flood-stage in the error"] --> B["Locate the index shards and check free space per node"]
    B --> C["Free space and check shard movement"]
    C --> D{"All affected nodes below<br/>the effective high watermark?"}
    D -- Yes --> E["Check the block and try a write"]
    D -- No --> C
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

Match the nodes in the [shard list](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards) to their [disk usage](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation). Use [index sizes](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-indices) to identify candidates for removal and the [disk health report](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report) to assess the impact. If shards stay put with no [active recoveries](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-recovery), specify the index, shard number and primary flag in the [allocation explain API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) to see what prevents a move.

| Option | What to check first |
| --- | --- |
| [Add capacity](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-data-node-out-of-disk) | Check the lead time and target tier. |
| [Delete indices past their retention period](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-delete) | Confirm approval and recovery requirements. Before deleting the current write index of a data stream, roll over the stream to switch writes to a new index. |
| [Temporarily reduce replicas](https://www.elastic.co/docs/troubleshoot/elasticsearch/decrease-disk-usage-data-node) | Check whether the node holds a replica you can remove. Removing an unassigned replica frees no space. With [zero replicas](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules), losing the only copy can mean losing data. |

[Temporarily raising thresholds](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) adds no disk capacity. Record the original replica counts, watermarks and caps before temporary changes and restore them after expansion. Once usage drops below the effective high watermark, Elasticsearch releases the block automatically. Confirm that `index.blocks.read_only_allow_delete` has cleared in the [index settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings) and try an approved test write. Follow the separate procedures for [dedicated master nodes](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-master-node-out-of-disk) and [other node roles](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-other-node-out-of-disk).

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

On December 18, 2026, we pinned an index with no replica to one of three Elasticsearch 9.6.0 nodes on Rancher Desktop. We wrote a 247 MiB file to a 256 MiB tmpfs data path, leaving the host disk alone. [Flood stage](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) was 95%, high was 90%, and the disk update interval was 10 seconds.

| Run | Used at block | File creation to block | Removal to automatic release | Write HTTP status |
| --- | --- | --- | --- | --- |
| 1 | 96.55% | 7.33 s | 9.93 s | 201 → 429 → 200 |
| 2 | 96.57% | 9.88 s | 9.92 s | 200 → 429 → 200 |

Used percentage is 100 × (1 − available bytes / total bytes). We polled for the block to appear and disappear every 0.5 seconds. Reusing the document ID explains why only the first write returned 201. Block onset differed by 2.55 seconds. Writes can remain blocked until the next disk update after space is freed.

Both 429 responses carried `cluster_block_exception`. Free space before increasing retries. If the block persists, check free space on every node hosting a shard of the index and inspect the block setting. This test covers capacity thresholds. Physical I/O and relocation times remain unmeasured.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks) · [disk.py](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/disk.py) · [water.json](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/water.json)

### Retrying immediately after freeing space

For the [new trials and raw responses](https://github.com/Munsik/engineering-notes/tree/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/flood-release) on December 20, 2026, each run started with a fresh Elasticsearch 9.6.0 Basic node. We used one primary, zero replicas, a 247 MiB file on a 256 MiB memory filesystem and a 10-second disk update interval. We wrote the same document ID and body throughout and tried deleting the document while blocked.

| Run | Used after block | Time to observe block | Immediate retry completion to observed release | Create → blocked write → write just after file removal → write after release |
| --- | --- | --- | --- | --- |
| 1 | 96.56% | 8.253 s | 10.058 s | 201 → 429 → 429 → 200 |
| 2 | 96.56% | 7.645 s | 9.503 s | 201 → 429 → 429 → 200 |

In both runs, deleting the document while blocked also returned 429. A write immediately after removing the test file failed. It succeeded once the block disappeared. The two runs differed by 0.608 s for block onset and 0.555 s for release. These times include request processing and 0.5 s sleeps between polls. The earlier experiment started the release timer at a different point. Neither experiment establishes a production retry delay.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If the disk is full, leave the write block in place while you free space.**

Shards need room on other nodes to relocate. Check their movement and retest writes once the affected node falls below the high watermark. Investigate any remaining blocks if writes still fail.

</aside>

If writes still fail, check the reason in the latest error. If a different block is in effect, stop here and investigate that setting.
