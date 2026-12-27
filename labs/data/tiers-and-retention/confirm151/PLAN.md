# Which ledgers did the search actually cover?

[한국어](PLAN.ko.md)

Freeze this plan, `input.json`, `capture.py` and `verify.py` in the same revision **before** the first run. Record the revision with the results. This is an independent, small self-managed experiment. It cannot supply missing Hosted responses or explain any earlier timing.

## Decision and prediction

An auditor requires four documents across three specified ledgers for November 2026 UTC. All records fall within the interval. Search the entire fixed set, with no time-window changes. Hold a move to frozen if any required pair of index and document ID is absent, if a request fails, or if completion of the actual first rule run by its deadline is unknown. Recovery only reopens the coverage decision.

Use the following inventory, fixed independently of search results. A document must match both its ID and `entry`. Compare multisets to catch duplicates and unexpected records.

| Required target | Form | IDs |
| --- | --- | --- |
| `tier151-hot` | regular | h1 |
| `tier151-full` | full mount of `tier151-csrc` | c1 |
| `tier151-part` | partial mount of `tier151-fsrc` | f1, f2 |

**All** means four pairs from three ledgers. **Short** means h1 and c1 from two ledgers. Missing both f1 and f2 fails this audit even if the filtered request succeeds.

| Query DSL and ES\|QL API cases | Healthy | Unassigned | Same retry before repair | After repair |
| --- | --- | --- | --- | --- |
| All, partial results allowed | All | Short, partial | Short, partial | All |
| All, partial results disallowed | All | Shard error, no result | Shard error, no result | All |
| Exclude `data_frozen`, partial results allowed | Short | Short | Short | Short |

For a partial result predict HTTP 200 and one failed shard out of three in Query DSL, or `is_partial=true` in ES|QL. For every other successful result predict HTTP 200 with zero failures or `is_partial=false`, respectively. Search four states × three requests × two APIs = 24 requests per node. Record HTTP and error type for each refusal. Record skipped shards separately. Skipping depends on execution and cannot establish coverage. A retry before repair tests persistence and does not count as a second run.

## Method

- Run twice on 9.5.5 and twice on 9.6.0, sequentially on fresh local nodes. Keep the image ID fixed per version and require four different cluster UUIDs. Each node has an active Trial, one CPU, 3 GiB container limit, 1 GiB heap, 1 GiB shared cache, one primary and zero replicas per index. The local `fs` repository disappears with the container. Use default combined node roles. The tier preference identifies a logical target here. No claim about physical separation follows.
- Create the regular ledgers with explicit IDs. Force merge the two static sources and snapshot both together. For a **separate** mount control, compare `tier151-fsrc` with its full copy `tier151-control` and partial mount `tier151-part`. Verify the same f1 and f2 in each, snapshot identity and settings. Capture primary store bytes before the search, and node cache counters before the first control search and after recovery. The extra control and both sources stay outside the three audit targets. The store reading is a point observation, with no assumed size ordering or savings. Cache reservation and total disk usage are different measurements.
- Vary just the partial-results parameter or the top-level exclusion relative to the open request within each API. Explicit names, size limit 20 and documents stay fixed. Use `allow_partial_search_results` for Search and `allow_partial_results` for ES|QL. Use a Query DSL `must_not` on `_tier` as the query or ES|QL API body `filter`. This is a direct API test. A Security ES|QL rule has different filter options.
- Exclude the only node by name on the partial index, close and reopen it without waiting for active shards. Require an unassigned primary, allocation rejection by the filter and two active peers. Observe shard state before and after each set of requests. Retry once without repair. Clear that one exclusion, wait for green and repeat. This is a controlled unassignment. It does not recreate a restart or a repository outage.
- Repeat the original setup's `index.blocks.write=true` on both static sources after merging and before the snapshot. Read the repository, snapshot and original index name from the mounted settings. Restore to `tier151-restored` on hot, ignoring only `index.lifecycle.name`. Predict that the regular copy retains the write block and refuses creation of r1 with HTTP 403 and `cluster_block_exception`. Both copies must still contain only f1 and f2. Clear just the write block on the new disposable regular copy, retry the identical create and require r1 only on that copy. A green index with the original document count alone cannot establish write readiness. Never change a production block on the basis of this exercise.
- In a separate data stream, check automatic rollover at two refreshed documents (i1, i2), frozen minimum age 20 s after rollover and ILM polling every 5 s. Sample explain and backing indices every 2 s plus request time. Require replacement of the first backing index by its partial mount, a new write index and both IDs from the replacement at frozen completion. Observations may miss steps between polls.

## Run and review

Use Python 3.10+ standard library, a local Docker Unix socket and both official images already present. Use a trusted isolated machine. Elasticsearch security is disabled on this disposable node. Docker publishes only on IPv4 loopback. No host directories, cluster addresses or credentials are accepted. The commands create files exclusively in the current directory. Keep incomplete runs under their original names.

```sh
python3 -B capture.py 9.5.5 955-a.jsonl
python3 -B capture.py 9.6.0 960-a.jsonl
python3 -B capture.py 9.6.0 960-b.jsonl
python3 -B capture.py 9.5.5 955-b.jsonl
python3 -B verify.py 955-a.jsonl 955-b.jsonl 960-a.jsonl 960-b.jsonl
```

Each JSONL records file hashes, environment, parsed JSON requests and responses, warnings, statuses, UTC and monotonic timestamps. Check the first file alone with `python3 -B verify.py 955-a.jsonl` before continuing. A single check leaves repetition pending. Review nested errors and warnings before publication. Preserve every run. The runner removes its own container and anonymous volumes on exit through `finally`. After a hard kill, check cleanup before continuing.

The verifier reports client elapsed milliseconds from just before sending through receipt of the response body. Mount times exclude the subsequent green check. ILM spans the first create request through the final backing observation. Compare both raw observations and run B minus A per version for elapsed times and bytes. Check each API outcome, including skipped counts, within each version and inspect any differences across versions. Do not pool versions. Two runs per version cannot estimate tail latency, rule completion, a cold cache, throughput, costs or Hosted behavior.

Stop on wrong identity, input drift, invalid shard state, failed setup, transport failure, unexpected responses, mismatched records or inconsistent repeats. Startup budget is 240 s, Trial 60 checks, green wait 90 s, unassignment 60 s and ILM polling 300 s, plus in-flight HTTP calls with 120 s socket timeout. Leave affected conclusions pending. Preserve discrepancies, identify the cause and freeze any amended protocol before repeating. Never revise an expectation to count an earlier failure as a pass.

## Elastic documentation

- [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots), [mount](https://www.elastic.co/docs/api/elasticsearch/operation/operation-searchable-snapshots-mount), [restore to a regular index](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-searchable-snapshot-to-regular-index)
- [Allocation filters](https://www.elastic.co/docs/reference/elasticsearch/index-settings/shard-allocation), [open index](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-open), [tier matching](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-tier-field)
- [Search](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search), [ES|QL](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query), [rule data sources](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)
- [Rollover](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover), [ILM searchable snapshot](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)
- [Restore options](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore), [index blocks](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block)
