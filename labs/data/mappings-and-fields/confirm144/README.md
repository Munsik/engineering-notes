# Did the last document remain searchable?

[한국어](README.ko.md)

On December 27, 2026, two fresh single-node Elasticsearch 9.5.5 Basic containers received the same synthetic input. Each had one CPU, a 1 GiB heap and security and ML disabled. Two further pairs of containers tested the scope of a node statistic and metadata separately. These are new observations. They cannot identify the documents or background indices in the [older summary](../results).

## Results

- In [experiment C](record.py), each of three targets received 2,000 create operations in each run. All 12,000 items had explicit statuses. Standard returned 123 successes and 1,877 field-limit errors per run. Both logsdb and flattened returned 2,000 successes per run. Query the last ID and then combine it with the term for the sampled UUID and its event count of 570. In logsdb, both ID lookups found the stored source, all three parent paths were in `_ignored` and neither combined query matched. With flattened, both combined queries returned the expected ID. Success counts and query counts differed by zero between runs. This test covers one sampled key, not numeric comparison semantics.
- B wrote one 1,200-key document per target. Standard returned 400. Logsdb returned 201 with 498 mapped keys and 702 ignored. The 1,000 mapping paths were the timestamp, message, message.keyword, the attr object and 498 text/keyword pairs. A standard data stream with a failure store returned 201 with `failure_store: used`. Its failure record showed a parsing exception. D had 37 vs 30 paths and one matching document on each side. Both runs agreed.
- In A the estimated increase in KiB for 100, 1,000, 5,000 and 20,000 numeric fields equaled the field count plus 17 in both trials. At 50,000, the node went from 0 to 50,063 and from 46 to 50,063. The first draft of the verifier incorrectly assumed a constant increment. First-write times for that row were 2,051 and 2,184 ms, second writes 999 and 899 ms. The respective spreads were 133 and 100 ms. These are single client observations per run, not capacity or performance recommendations.
- In the [scope test](FOLLOW.md), the node total in both trials went from 80 to 50,097 and back to 80. The target contributed 50,017. The deprecation and ILM history indices contributed 46 and 34. See the index breakdown in the nodes response, not the separate index statistics response that returned UUIDs alone. We cannot attribute the earlier 46 to a particular index.
- In the [small controls](METADATA.md), adding one numeric field and a timestamp produced two explicit properties and 16 metadata fields. Adding a second number changed the count from 18 to 19. Both sets of field names are in the captures. [MappingLookup](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/mapper/MappingLookup.java#L332-L338) includes metadata mappers in the counter. [IndexService](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/IndexService.java#L368-L374) multiplies that count by 1,024. This estimate is separate from the field limit and from measured heap use.

## Verification and reproduction

Run `python3 -B verify.py` and `python3 -B controls.py` here. They use only the standard library. Each raw gzip line records method, path, SHA-256 of the serialized request body, status and decoded JSON response. The [original generator](../run.py) supplies inputs. Document IDs, timing and node identifiers vary. The verifier checks the saved observations, including the observed background counts. Review any difference in a fresh run before drawing conclusions.

For a new capture, copy this directory's Python files into an empty sibling directory under the unchanged parent. Use Python with requests, Docker and the local official 9.5.5 image. Read the [plan](PLAN.md), then in the copy run `python3 -B record.py capture`, `python3 -B scope.py` and `python3 -B metadata.py` in order. The scripts create isolated loopback containers and remove only those containers and their volumes. The parent script issues deletes. Do not point it at a shared cluster.

## Paired timing on 9.6.0

This separate [experiment](TIMING.md) used two more clusters. We called the [original mapping function](../../../replay/storage.py) three times per node. Each call reversed the order after one pass. Each size therefore has six pairs on each node, three per order. All 120 configurations had the expected field count and two successful writes. The table gives the dynamic time minus the explicit time for each pair. Positive values favor explicit mapping. The median of paired differences can differ from the difference of the two medians.

| Node | Fields | Client interval | Positive | Min ms | Median ms | Max ms |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 1000 | first | 6/6 | 3.09 | 44.96 | 116.56 |
| 1 | 1000 | create+first | 4/6 | -11.61 | 29.39 | 105.74 |
| 1 | 1000 | second | 4/6 | -4.31 | 0.42 | 12.45 |
| 1 | 50000 | first | 6/6 | 595.74 | 871.22 | 1192.28 |
| 1 | 50000 | create+first | 6/6 | 121.83 | 169.53 | 519.20 |
| 1 | 50000 | second | 3/6 | -105.69 | -21.11 | 71.21 |
| 2 | 1000 | first | 6/6 | 16.05 | 28.71 | 83.36 |
| 2 | 1000 | create+first | 6/6 | 2.15 | 25.27 | 59.23 |
| 2 | 1000 | second | 3/6 | -2.99 | -0.12 | 54.75 |
| 2 | 50000 | first | 6/6 | 453.96 | 598.14 | 1536.86 |
| 2 | 50000 | create+first | 3/6 | -150.46 | 77.22 | 689.95 |
| 2 | 50000 | second | 2/6 | -804.59 | -49.39 | 127.03 |

Explicit mapping shortened the first write in all twelve 50,000-field pairs. It shortened creation plus first write in nine. The three reversals on node 2 occurred in both orders. The second write also varied in direction. We cannot infer a consistent overall speedup or the time needed for a real rollover. The clusters ran sequentially on the same host while a separate upgrade was idle between lifecycle checks. There were two independent clusters. Do not count the repeated measurements within each cluster as independent deployments.

Run `python3 -B compare.py` and compare stdout with [paired.json](paired.json), including both order strata and the other three sizes. To capture again in an empty sibling, follow the 9.5.5 instructions for dependencies, use a local official 9.6.0 image and run `python3 -B timing.py`. Leave the original replay and time-series scripts in place. The wrapper assigns the disposable port before the first request.

## Search and recovery checks

The [five additional checks](EDGES.md) used two more 9.6.0 Basic nodes. All 63 requests per node are in [run 1](edges1.jsonl) and [run 2](edges2.jsonl). The expected IDs and counts matched twice. The ignored key became searchable on the old document only after rewriting it. A missing field and an explicit null both escaped the ignored-field count. An array matched one term and still had an ignored value. A new subfield needed a rewrite too. A copy of two documents recovered both code values only if source retained them. Run `python3 -B edges.py` with requests installed for offline replay, or add `capture` in an empty sibling copy with the local 9.6.0 image for a new pair.
