# Segment and force merge experiments

[한국어](README.ko.md)

These experiments support [01. Segment lifecycle](https://munsik.github.io/engineering-notes/en/data/01-segments/) and [02. Merge and force merge](https://munsik.github.io/engineering-notes/en/data/02-merge-and-force-merge/).

## Environment and inputs

The original run on November 25, 2026 used Elastic Cloud Hosted 9.5.5 (Lucene 10.5.1) with two hot nodes. Each had 8 GB RAM, 4 GB JVM heap and two vCPUs. The default was one primary and no replicas. B', one C2 series and D2 used one replica. A single browser client sent batches of 2,000 synthetic documents, about 350 bytes each. The generator in [lab.js](lab.js) uses 50 hosts, five services and a 32-word vocabulary. Compare conditions within a run. Absolute values depend on the environment.

Use [segments-and-merge.console](segments-and-merge.console) in Kibana Dev Tools for individual inspection requests. The [results](results/) directory contains the original JSON and derived CSVs. The first run is in [raw.json](results/raw.json). [raw_run2.json](results/raw_run2.json) includes a second run, an update experiment with one replica and baseline kNN results. [raw_run3.json](results/raw_run3.json) includes force merge with one replica and kNN with 40 segments.

| Experiment | Function or input | Result files | Article |
| --- | --- | --- | --- |
| A. Load a million documents with refresh unset, 1s, 30s and -1, twice | `expRefresh()`, `expRefresh({ suffix: '-r2' })` | A_refresh.csv, A_timeline.csv | 01 |
| B. Update 200,000 documents five times with the same IDs, then expunge deletes | `expUpdate()` | B_update.csv | 01 |
| B'. Repeat B with one replica | `expUpdate({ suffix: '-rep1', replicas: 1 })` | B_update_replica1.csv | 01 |
| C1. Snapshot increments before and after force merge | `expForceMergeSnapshot()` | C_snapshot.csv | 02 |
| C2. Store size during force merge, with zero or one replica | `expForceMergePeak(index)` | C_forcemerge.csv, C_peak_samples.csv | 02 |
| D. Mapped @timestamp, ts and dynamic @timestamp, including loading after reopen, twice | `expPolicy()`, `expPolicy({ suffix: '-r2' })` | D_policy.csv, D_timeline.csv | 02 |
| D2. Open the primary before dynamic mapping and the replica afterwards, twice on December 4, 2026 | `expPolicyPerCopy()` | D2_policy_per_copy.csv | 02 |
| E. kNN with multiple segments and with one, two runs starting at 40 segments | `expKnn()`, `expKnnSegments()`, `expKnnSegments({ suffix: '-seg40-r2' })` | E_knn.csv | 02 |
| Disk usage | Console request | disk_usage in raw.json | 01 |
| F. Compare only_expunge_deletes for tiered and time-based policies | [expunge-by-policy.console](expunge-by-policy.console) | Inline observations | 02 |

A timeline row in A records documents sent, elapsed seconds, segments and committed segments. In D, including the reopen phase, the row contains documents sent, elapsed seconds and searchable segments.

## Verify the archive offline

Run `python3 check-samples.py` and `node check-peak.mjs` from this directory.

- The 51 samples without a replica were 278 to 315 ms apart. The third column in that JSON series is free filesystem space. The 12 samples with one replica were 237 to 293 ms apart. The third column there is total store size across both copies. The script reconciles all 63 samples with [the CSV](results/C_peak_samples.csv) and checks units and key figures in both articles. The configurations each ran once and started at different sizes and segment counts. They cannot isolate the effect of replication.
- The 150 ms pause in C2 follows the statistics and task requests. The gaps between the last sample and the archived `forcemerge_ms` values are 200 ms and 5,046 ms. The previous collector included a five-second wait after observing completion. That code cannot explain the first gap. Both durations are excluded from performance claims. The original JSON and CSVs are unchanged.
- The revised function measures `ms` from receipt of the task ID to the response confirming completion. It reports the subsequent wait as `settleMs`. A simulated clock verifies that 250 ms to observe completion stays separate from a 5,000 ms wait. Seven failure cases cover the setting, health, submission, statistics, task lookup, shard failure and task error. This test runs offline.

## Run the experiments

Use an isolated lab. These functions create and delete indices and snapshots. Check for existing `segments-lab-*` names first. C1 deletes the three named snapshots it uses. Stop if any name is already in use.

1. Paste [lab.js](lab.js) into the browser developer console on a signed-in Kibana tab.
2. Run `await expRefresh()` (about nine minutes in this environment). Use another suffix for a second run.
3. Run `await expPolicy()` and `await expUpdate()`.
4. Run `await expForceMergeSnapshot()` and `await expForceMergePeak('segments-lab-policy-dynamic-ts')` on the indices from A and D, respectively.
5. Run `await expKnnSegments()` for kNN.
6. Once you have verified the scope, `await cleanup()` deletes indices matching `segments-lab-*`.

## Interpreting a run

- The lab allowed 15 seconds for the 10-second store statistics cache. For C2, the collector sets `index.store.stats_refresh_interval` to `0s` using `?reopen=true`. For the unset refresh interval in A, it waited 40 seconds before loading to allow for search inactivity. A count of two in `refresh.external_total` with unset and -1 intervals does not establish two periodic refreshes.
- The console proxy accepted batches of 2,000 documents (about 0.7 MB) and failed at 5,000 (about 1.8 MB) in this lab.
- C1 added zero files in each of the first two snapshots. Snapshots can [reuse existing segments](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore). The archive does not identify which earlier operation stored them.
- The `_cat/segments` counts in `idxStats()` cover all copies. Look for `all_copies` in the replica CSVs. For the second C2 series, set `number_of_replicas` to 1 for the second D run, then call `expForceMergePeak('segments-lab-policy-ts-field-r2')`.
- In E, the default policy merged 30,000 documents into two segments during loading. To start with 40, the lab set `index.merge.policy.segments_per_tier: 64` and `refresh_interval: -1`, then refreshed every 750 documents. Treat this as an experimental setup.
- The original D reopen phase used a seed of 7 plus the absolute position. The current generator uses an offset. Do not assume byte-identical input.
- F ran on a local single-node Elasticsearch 9.5.5 tarball with 1 GB heap. A merge initially waited for disk space. The lab changed the allowed utilization from 95% to 99% and maximum headroom to 1 GB together. The individual effects are unknown. Do not transfer those settings to production.
