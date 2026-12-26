# Three hot nodes, two different questions

[한국어](README.ko.md) · [Data 04](../../../src/content/docs/en/data/04-shards-and-bulk.md) · [Console observations](observations.json)

On December 20, 2026 KST, I tested an Elastic Cloud Hosted 9.6.0 deployment with three hot nodes (14.8 GB reported heap each). A deployment interrupted an earlier warm-up. I removed those test indices, waited for green health with no recovery in progress and started over. Only the fresh run appears here. Node letters replace deployment identifiers.

Run `python3 -B check.py` to recompute the results. The JSON transcribes the response fields used for comparisons, including 768 individual search times. It condenses identical checks across successful responses. It is not a complete HTTP trace. No ECH credentials, production records or hostnames are required.

To repeat on a disposable three-hot-node lab, use `python3 requests.py notes-test-abcdefgh preflight` and replace the example suffix with a fresh random value. Review each printed stage in Kibana Console. Stop if the prefix exists, health changes, a shard fails, a run times out or totals differ. A failed stage needs a fresh prefix. Use this sequence:

1. Run `preflight`, `create`, then `input`. Require 23 assigned primaries across 11 new indices, 20,000 synthetic input documents with v from 0 through 19,999, sum 199,990,000. Only these disposable, reproducible indices use zero replicas and disabled periodic refresh.
2. Run `warm`, then `write`. Each reindex uses the same three-shard source, three slices, 500 documents per source batch and a fresh target. Observe 20,000 creations per target, no failures, retries or conflicts. Divide 20,000 by each server duration in seconds before taking the median. One versus three primaries gave 97,898 versus 104,815 documents/s. Three won two of four pairs. This short comparison includes source reads, slicing and writes. It cannot measure sustained capacity.
3. Use two one-primary indices on the same node. Here they were a1 and d1. Adjust the tags if placement differs. Run `copies1`, `prime1`, `read1`, then `copies2`, `prime2`, `read2`. Each phase swaps which index has two replicas. Warm-ups are separate. Each batch runs 48 searches with concurrency at most four and the request cache disabled. Verify status 200, zero failed shards and exactly 20,000 − 100 × i hits at position i starting at zero. Compare the query counter changes with 192 per condition per phase. Individual nearest-rank p95 was 4 ms in both groups. Median server batch times were 37 and 34 ms. These exclude client and Kibana time. Cache warmth, routing and concurrent workloads can change the outcome.
4. Run `baseline`, `direct1`, `direct2`. Compare changes in primary bulk operations. Each direct 5,000-document request added one or three operations. Seven responses reported zero milliseconds even though the shard counters advanced. Do not derive request rates from those times or treat cumulative shard time as elapsed time. Check 25,000 documents and sum 312,487,500 on every measured index.
5. Remove only the exact disposable names created for this run. Confirm no matching shards remain and health is green. No cluster setting changes are needed.

[Reindex](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) · [Multi search](https://www.elastic.co/docs/api/elasticsearch/operation/operation-msearch) · [Indexing](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) · [Search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)

## Reversing the order on each node with 100,000 documents

The first run won all four pairs in the smaller trial. The same node held the single primary both times that condition ran first. Separating the search phases also matters. Batch medians with zero and two replicas were 40 and 34 ms before the swap, then 33.5 and 34 ms after it. The pooled difference was not consistent across phases.

[The follow-up](crossover.json) used new input and new indices. Node labels A, B and C apply only within this series. Print each stage with a command such as `python3 crossover.py notes-test-abcdefgh preflight`. Replace the example suffix and use a different prefix from the first trial. The script only prints requests.

1. Run `preflight`. Require no conflicting names, green health, no relocating, initializing or unassigned shards and three hot nodes with spare resources. Stop on any failed request. Substitute actual node names into `create --nodes A B C`. Check placement of 31 primaries across 15 test indices.
2. Run `input1`, `input2` and `input3` once each. The three stages send 8, 16 and 16 requests with 2,500 documents each. Verify no errors, 100,000 documents, minimum 0, maximum 99,999 and sum 4,999,950,000.
3. Exclude both `warm` runs. In `first` and `second`, place the single primary on A, B then C. Reverse the order of the two conditions at each node. Both source and targets use zero replicas and disabled periodic refresh on disposable data. Read in batches of 500 with three slices. Require 100,000 creations per run without failures, conflicts, retries or timeouts.
4. Run `verify` to check statistics and placement for all 15 indices. Clean up only the exact names created for the run, then check remaining indices and health with `after`. Run `python3 -B check.py` to compare both series of recorded response fields to the articles.

Median rates were 111,984 documents/s for one primary and 110,134 for three. Three won twice against a single primary on A, once on B and neither time on C. There was only one pair per node and order. CPU and heap readings are snapshots around each block. Merge counts are cumulative at verification. They cannot attribute differences to node capacity or merges. Counts and sums do not prove sequence identity. The [delivery study](../delivery/) checks individual records separately.
