---
title: "Recovering from Elasticsearch flood-stage write blocks"
description: "Free disk space and check shard relocation. Elasticsearch automatically removes the write block once disk usage drops below the high watermark."
translatedFrom: f2bc2f118e6424d46fcb7e84dc95345973c52f3e
sidebar:
  label: 04. Disk full
  order: 4
---

Writes fail with a `read-only-allow-delete` block. Can you retry as soon as space is available? Check disk usage, shard relocation and when the block actually clears.

:::note[Scope]
- Elasticsearch 9.x. The official documentation and known issues were rechecked in November 2026.
- The commands are in [`labs/operations/disk-full.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/disk-full.console) and were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026.
:::

[Key takeaway](#key-takeaway)

## Watermarks

| Level | Default (percentage / max headroom) | Behavior |
| --- | --- | --- |
| low | 85% / 200GB | No new replicas are allocated to that node (primaries of new indices are the exception) |
| high | 90% / 150GB | Shards are moved off that node to other nodes |
| flood-stage | 95% / 100GB | Writes are blocked (read-only-allow-delete) on every index with a shard on that node |

Source: [Watermark errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors). According to the same page, the write block is lifted automatically once disk usage drops below the high watermark. The red mark at 75% in the Elastic Cloud console is only a visual indicator and has nothing to do with how Elasticsearch behaves.

### On large disks, free space is the threshold

Each percentage watermark comes with a max headroom. The defaults are 200GB for low, 150GB for high and 100GB for flood-stage, and 20GB for flood-stage on dedicated frozen nodes. On a large disk you reach the headroom before the percentage. For example, flood-stage on a 10TB disk triggers at 100GB free (about 99% used), not at 95% (500GB free) ([Cluster-level shard allocation and routing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings#disk-based-shard-allocation)).

According to the same page, the default max headroom applies only when you have not set that watermark yourself. If you change a watermark to a percentage, the default headroom goes away, and on large disks the block triggers earlier, not later.

flood-stage blocks every index that has even one shard on that node. That is why one full disk can stop writes to many indices at once.

## Clearing read-only

```mermaid
flowchart TD
    A["Writes fail:<br/>read-only-allow-delete"] --> B["1. Which node is full<br/>GET _cat/allocation"]
    B --> C["2. Free up space<br/>delete old indices, reduce replicas, add nodes or disk"]
    C --> D{"Below the high<br/>watermark (90%)?"}
    D -- Yes --> E["Confirm the block cleared automatically"]
    D -- No --> C
    E --> F["3. Prevent it<br/>ILM, size-based rollover, frozen"]
```

```console
GET _cat/allocation?v&s=disk.percent:desc
GET _cat/indices?v&h=index,pri,rep,store.size,creation.date.string&s=store.size:desc&bytes=gb
GET _health_report/disk
```

Ways to free up space ([Fix data node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-data-node-out-of-disk), [Decrease disk usage](https://www.elastic.co/docs/troubleshoot/elasticsearch/decrease-disk-usage-data-node)):

| Method | Effect | Caveat |
| --- | --- | --- |
| Delete old indices or data stream backing indices | Immediate | Check the retention policy. A data stream's write index cannot be deleted |
| Reduce replicas | Immediate, by the size of that index | That index loses data if a single node is lost. A temporary measure |
| Add nodes, add disk | Fixes the root cause | Takes time |
| Raise watermarks temporarily | Buys time | If the disk really fills, the node stops. Always set them back once space is freed |

```console
PUT logs-app-2026.10.*/_settings
{ "index.number_of_replicas": 0 }

PUT _cluster/settings
{
  "persistent": {
    "cluster.routing.allocation.disk.watermark.high": "93%",
    "cluster.routing.allocation.disk.watermark.flood_stage": "97%"
  }
}
```

After raising watermarks, free up space and set them back to `null`. If you forget, there is no warning next time until the disk is completely full. Setting a percentage directly, as in the example above, also turns off the default max headroom, so on nodes with large disks the block can trigger even sooner. For large disks, adjust headroom values such as `cluster.routing.allocation.disk.watermark.flood_stage.max_headroom` instead.

`cluster.routing.allocation.disk.threshold_enabled: false` turns off the disk decider and also removes existing read-only blocks (same page). It switches off all disk protection, so I do not recommend it even as an emergency fix.
If disks fill on dedicated master nodes or other nodes, follow [Fix master node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-master-node-out-of-disk) and [Fix other node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-other-node-out-of-disk).

## When disk grows for no clear reason

If `disk.used` (total disk usage) in `_cat/allocation` is much larger than `disk.indices` (shard data), something other than shard data is using the disk.

| Cause | How to check |
| --- | --- |
| Logs, heap dumps or other programs on the same disk | Run `du -sh` outside the data directory too. The [default heap dump location](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings) is the logs or data directory depending on the version. Check the active JVM’s `-XX:HeapDumpPath`. |
| translog not being cleaned up | `uncommitted_size_in_bytes` in `GET _stats/translog?level=shards` |
| Temporary files from ongoing or failed recoveries | `GET _cat/recovery?active_only=true` |
| Temporary growth during force merge | [Data 02](../../data/02-merge-and-force-merge/) |

If you run 9.5.0 to 9.5.2, check the known issue first. When a node holding a primary goes over the indexing pressure limit, part of the bulk it is processing may not be replicated to the replica, and the primary and replica can diverge. In that state the translog is not cleaned up, disk usage grows far beyond normal, and recovery can take a very long time. It was fixed in 9.5.3, and users on 9.5 are advised to upgrade to 9.5.3 or later soon ([Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues), [elastic/elasticsearch#158212](https://github.com/elastic/elasticsearch/issues/158212)). The issue describes how to tell whether you are affected and the workaround.

## Preventing it

| Method | What it means |
| --- | --- |
| Automate retention | The delete phase in ILM or data stream lifecycle |
| Size-based rollover | `max_primary_shard_size: 50gb`. With time-only rollover, shards grow and fill one node's disk at once |
| Move older data | Frozen tier ([Data 05](../../data/05-tiers-and-retention/)) |
| Reduce stored size | logsdb ([Data 03](../../data/03-storage-footprint/)) |
| Watch the trend | The monthly check in 01. Add capacity before reaching 85% |
| Watch ILM errors | `GET */_ilm/explain?only_errors=true`. When ILM stops, both deletion and rollover stop |

When sizing, do not assume disks can be used up to 85%. If one node is lost, the remaining nodes have to take its shards, so normal usage has to stay lower by that amount.

<span id="how-long-did-writes-take-to-resume"></span>

## Time to resume writes

On December 18, 2026, we pinned an index with no replica to one of three Elasticsearch 9.6.0 nodes on Rancher Desktop. We wrote a 247 MiB file to a 256 MiB tmpfs data path, leaving the host disk alone. [Flood stage](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) was 95%, high was 90%, and the disk update interval was 10 seconds.

| Run | Used at block | File creation to block | Removal to automatic release | Write HTTP status |
| --- | --- | --- | --- | --- |
| 1 | 96.55% | 7.33 s | 9.93 s | 201 → 429 → 200 |
| 2 | 96.57% | 9.88 s | 9.92 s | 200 → 429 → 200 |

Used percentage is 100 × (1 − available bytes / total bytes). We polled for the block to appear and disappear every 0.5 seconds. Reusing the document ID explains why only the first write returned 201. Block onset differed by 2.55 seconds. Writes can remain blocked until the next disk update after space is freed.

Both 429 responses carried `cluster_block_exception`. Free space before increasing retries. If the block persists, check free space on every node hosting a shard of the index and inspect the block setting. This test covers capacity thresholds. Physical I/O and relocation times remain unmeasured.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [disk.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/disk.py) · [water.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/water.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Free disk space before trying to clear a write block caused by a full disk.**

Relocation needs room on other nodes too. Check shard movement and recovery below the high watermark. If writes still fail, inspect the remaining blocks.

</aside>

| Situation | Recommendation |
| --- | --- |
| Read-only errors | Free up space to get below 90%. The block clears automatically |
| Short on time | Reduce replicas temporarily, raise watermarks temporarily. Set them back once space is freed |
| `disk.used` larger than `disk.indices` | Check outside the data directory, translog and recoveries. On 9.5.0 to 9.5.2, check the known issue first |
| It keeps happening | Size-based rollover, automated retention, plan when to add capacity |

## References

- [Watermark errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)
- [Cluster-level shard allocation and routing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)
- [Fix data node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-data-node-out-of-disk)
- [Decrease disk usage](https://www.elastic.co/docs/troubleshoot/elasticsearch/decrease-disk-usage-data-node)
- [Fix master node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-master-node-out-of-disk)
- [Fix other node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-other-node-out-of-disk)
- [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)
- [elastic/elasticsearch#158212](https://github.com/elastic/elasticsearch/issues/158212)
