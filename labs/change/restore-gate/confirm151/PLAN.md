# Same-version recovery and tokenizer confirmation plan

[한국어](PLAN.ko.md)

December 27, 2026 KST. Earlier observations inform these predictions. This follow-up cannot establish what was planned before the original 8.19.10 restore and 9.6.0 upgrade. Freeze this plan, the [inputs](cases.py), [runner](run.py) and [offline verifier](verify.py) before collecting results. Each run records the SHA-256 of both plans and all three scripts.

## Scope

Create two fresh self-managed 9.5.5 nodes and two fresh 9.6.0 nodes, one at a time. The official Docker images must already be present locally. Each run uses a single node with active Basic, one CPU, 2,160 MiB memory, 768 MiB heap, security, ML and automatic GeoIP downloads off, no external network, no published ports and no host mounts. Use only container loopback and a temporary filesystem repository. The repository under the container data directory is disposable and would be lost with the node.

Require identical image IDs and build hashes within each version and four distinct cluster UUIDs. The version.build_hash in [GET /](https://www.elastic.co/docs/api/elasticsearch/operation/operation-info) is the Git commit SHA that Elasticsearch reports for the build. Keep it separate from the Docker image ID, the source file digests below and this article’s commit. Once startup completes, record each planned request's timestamp, method, path, body, HTTP status and JSON response. Only the license and node environment requests select a subset of response fields. Startup readiness probes are outside the dataset. Record the unfiltered deprecation response. Neither an empty response nor a particular warning count is a pass condition. These new nodes cannot establish an earlier cluster's warnings or Kibana readiness.

## Snapshot completion and recovery

[Create](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-create) · [Inspect](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-get) · [Restore](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore) · [Compatibility](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)

1. Write order A as paid at business revision 1 into an index with one primary and zero replicas. Write one synthetic receipt to a separate event data stream. Both resources are required. Check names and the backing index against the actual inventory.
2. Pause writes. Take short with orders only, then full with orders and the stream. Exclude global state and all feature states in both. Expect asynchronous acceptance for each PUT, then poll up to 90 times, waiting one second after each in-progress result. The first poll may already show completion. Expect SUCCESS and zero failed shards for both. Expect short to contain 1/1 shard and omit the required stream. Expect full to contain 2/2 shards including the stream and its backing index. Checking only for success would incorrectly accept short.
3. Restore only the order index from full under a different name. Check one successful shard and green health. The synthetic cutoff ledger contains A cancelled at revision 2 and B paid at revision 1. The two order changes are independent. Stop writing to the source. Insert only B into the restored copy, then apply A’s missed cancellation. At each stage, search for all orders and for paid orders. Compare every ID and document. Reject timeout, shard failure, missing rows or extra rows.

| Copy | All IDs | Paid IDs | Comparison with cutoff |
| --- | --- | --- | --- |
| Immediately restored | A | A | Mismatch |
| Only B added | A, B | A, B | Count matches, A’s revision and status and the paid query differ |
| A’s cancellation also applied | A, B | B | Both queries and the ledger agree |

These two queries test a small synthetic order list. No recovery time or allowable downtime is measured. The checks cannot establish stream restoration or resumption, recovery of feature or global state, actual intake, cancellations or retries, a return across versions, or complete application query coverage.

## Counterexamples using identical patterns

On December 27, 2026, we compared the 9.6.0 section of [known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues), the [9.5.7 release notes](https://www.elastic.co/docs/release-notes/elasticsearch), the [report](https://github.com/elastic/elasticsearch/issues/164857), the [fix](https://github.com/elastic/elasticsearch/pull/164859) and SimplePatternTokenizerFactory.java at two public tags. Only source links and the SHA-256 of each original file are retained.

- [v9.5.5](https://raw.githubusercontent.com/elastic/elasticsearch/v9.5.5/modules/analysis-common/src/main/java/org/elasticsearch/analysis/common/SimplePatternTokenizerFactory.java) · `3f455f66fd358d0f22c5908ffcda417f53d6adc5a123cde6c212e19698b58db1` · Passes a string to the constructor.
- [v9.6.0](https://raw.githubusercontent.com/elastic/elasticsearch/v9.6.0/modules/analysis-common/src/main/java/org/elasticsearch/analysis/common/SimplePatternTokenizerFactory.java) · `af164daa4612fb94b99cf54b4e5bb911a535db45274ae6d25c9ba65d589ac8b0` · Calls Operations.determinize lazily and passes the result of dfa.get().

Use the [analyze API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze) to submit the same three simple_pattern definitions to both versions. Expect the control [a-z]+ to produce abac, xx, ab in order on both. For the original Console letter and date patterns, predict HTTP 400 and `please determinize the incoming automaton first` in both 9.5.5 responses. On 9.6.0 expect HTTP 200 with ab, ac, ab and 12/14/2026, 2026-12-14 respectively. This prediction draws on the report, tagged code and earlier local tests. It conflicts with the 9.6.0 warning, so retain the exact build and inputs.

On 9.6.0 also attach each analyzer to a separate new index. Check creation and shard acknowledgments, green status and analysis results. With the shorter original Console letter input abac expect just ab, ac. Expect the same two date tokens as in standalone analysis. Use per-index health in place of the original CAT request and add a date index. These tests do not reopen preexisting indices or perform a rolling upgrade. Differences between source tags alone cannot identify the cause in every environment.

## Verification and stop conditions

Use Python 3.10 or later from this directory. The first command checks only the inputs. The second uses new local Docker nodes and refuses an existing output path. The last checks saved results offline.

```sh
python3 -B verify.py --plan
python3 -B run.py --capture raw
python3 -B verify.py --raw raw
```

There are 28 steps on 9.5.5 and 34 on 9.6.0, including two polling steps each. Poll counts, timestamps and temporary IDs may differ. Each node contributes one run. Preserve setup and transport failures, incomplete records and disagreements. Withhold the affected conclusion. Collect the remaining analyzer requests even after an analyzer HTTP error and score them offline. A single contradiction or disagreement within a pair defeats a claim of agreement. Never adjust a criterion after seeing the results to obtain a pass. Normal and exceptional cleanup removes only the newly created container and its anonymous volumes.

The original Hosted responses and pilot timeout remain unavailable. Keep this exercise separate from the 8.19.10 Kibana rehearsal and the 9.5.7 to 9.6.0 upgrade. Do not pool observations with earlier records.
