# What changes when you double log retention?

[한국어](README.ko.md) · [Plan and decision thresholds](PLAN.md) · [Original lab](../) · [Earlier records](../results/)

On the same 300,000 logs, storing twice as many days in LogsDB fit within the space used by standard with the default codec. It exceeded the budget when the existing standard stream already used `best_compression`. The calculation assumes stable daily volume and bytes per document. It covers primary storage only. We did not run the cluster for twice as long.

## Storage

On December 27, 2026 we ran four fresh self-managed Trial nodes, one at a time. Each had one CPU, a 3 GiB container and a 1 GiB heap. Each version ran all 20 combinations in the order in [inputs.py](inputs.py) and then in reverse on a new node. Seed 42, one primary, zero replicas and 5,000 documents per bulk request stayed fixed. We verified 16,000,000 creates, no item errors, the counts before and after merging to one segment, and agreement with disk usage after the merge. Writes had stopped before the merge. Do not force merge a live write index.

The first two percentages give the largest absolute change across all datasets and configurations, first between the two new runs and then against the corresponding archived run. Every comparison met the 1% limit. The last two columns show the new `base` results for runs 1 and 2. The numerator is twice the post-merge LogsDB size. Only the denominator changes.

| Version | Run 2 vs 1 | New vs old | Relative to std | Relative to std-bc |
| --- | ---: | ---: | ---: | ---: |
| 9.5.5 | 0.272% | 0.795% | 70.40% / 70.46% | 110.30% / 110.41% |
| 9.6.0 | 0.447% | 0.393% | 70.35% / 70.44% | 110.36% / 110.18% |

[Storage by run](storage.tsv) · [Savings and retention](retention.tsv) · [9.5.5 details](matrix/9.5.5-summary.json) · [9.6.0 details](matrix/9.6.0-summary.json)

## Ingest and search

[Timing by run](timing.tsv) keeps CPU milliseconds per 1,000 documents separate from documents per second. The latter includes client I/O, response capture and refresh. For each query we kept three warmups separate from 15 measured requests. The request cache was off. The table file gives minima, medians and maxima in milliseconds for the client through JSON decoding and for server `took`. The gzipped records retain each individual observation. No percentiles are inferred from old medians.

The counts below show how often a comparison with standard tied or changed direction. We make no strict ordering claim for those pairs. Each ingest metric has four alternatives on four datasets. Each query clock has 64 comparisons minus eight empty ranges. The range beginning at 00:30 UTC matched 120,000 documents on each 300,000-document input and none on either 100,000-document input. Empty queries remain visible but do not support timing comparisons. Run order, cluster, host load and warmup still vary together.

| Version | CPU | Documents/s | Client | Server |
| --- | ---: | ---: | ---: | ---: |
| 9.5.5 | 7/16 | 5/16 | 11/56 | 36/56 |
| 9.6.0 | 4/16 | 4/16 | 17/56 | 41/56 |

## Separate behavior checks

Eight more independent nodes covered each version twice on Basic and twice on Trial. See the [9.5.5 checks](checks/9.5.5-summary.json) and [9.6.0 checks](checks/9.6.0-summary.json) for effective settings, warnings, returned documents and sorting. In the two 9.6.0 Trial runs, 8 of 36 ASCII boundary writes failed. Only indexed keywords above 32,766 bytes failed in this fixture. Successful storage alone cannot establish compatibility with subsequent queries, reindexing or migration. Keep production limits in place. These local tests cannot recover the missing Hosted responses, inputs or timings. Check the [subscription matrix](https://www.elastic.co/subscriptions), [columnar limitations](https://www.elastic.co/docs/reference/elasticsearch/columnar) and [merge precautions](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) before applying the results.

## Verify without a cluster

Use Python 3.11+ in this directory with the original project files in place. The matrix verifier regenerates all request payloads from the frozen generator and checks the digests, item and shard status, effective settings, CPU samples, search results and statistics. The manifest for each run is `complete.json`. Verification may take several minutes.

```bash
for version in 9.5.5 9.6.0; do
  for phase in checks matrix; do
    python3 -B verify.py "$phase/$version-1" "$phase/$version-2" | diff -u "$phase/$version-summary.json" - || exit 1
  done
done
for table in storage retention timing; do
  python3 -B report.py "$table" | diff -u "$table.tsv" - || exit 1
done
```

## Before capturing

Use a new child directory of `labs/data/storage-footprint/` containing these files in a trusted copy of the repository. Keep the existing scripts, console and generator untouched. The runner checks the versions of [run.py](../run.py), [fidelity.py](../fidelity.py), [the console](../columnar-96.console) and [the generator](../../../_datagen/loggen.py). Freeze this directory before the first sample. Keep both rounds on the same Python version with requests installed. Python 3.11 or newer is recommended.

Use the local Docker CLI and Unix socket with both official images already available as `docker.elastic.co/elasticsearch/elasticsearch:9.5.5` and `docker.elastic.co/elasticsearch/elasticsearch:9.6.0`. Each disposable node gets one CPU, 3 GiB of memory and a 1 GiB heap. The runner never pulls images. HTTP security is disabled inside the disposable container. Only its ephemeral loopback port is published. Use a trusted single-user host without unrelated jobs, writable mounts or external credentials. Never forward the port. The runner has no external URL argument. It deletes only the streams it creates in the matrix and removes its own container and anonymous volumes in a finally block. If the process is killed, check the intended container ID manually before cleanup.

## New samples

From this directory, choose an empty output location outside the historical results. The following shell example creates one and runs everything sequentially.

```sh
set -eu
out="$(mktemp -d)"
printf '%s\n' "$out"
for phase in checks matrix
do
  for version in 9.5.5 9.6.0
  do
    prefix="$out/$phase-$version"
    python3 -B capture.py "$phase" "$version" 1 "$prefix-1"
    python3 -B capture.py "$phase" "$version" 2 "$prefix-2"
    python3 -B verify.py "$prefix-1" "$prefix-2" > "$prefix-summary.json"
  done
done
```

Use only `checks` in the first loop for a functional review. Run `matrix` separately for the size and latency evidence. Both phases require two complete directories per version. Each destination must be absent. Save the printed path and move approved output to durable storage. Keep summaries outside capture directories. A failure leaves a partial directory. Keep the failure, record any plan change and use a different destination for a new attempt. Do not pool partial and full runs.

## What to review

- `checks` compares ordinary indices and templates on Basic and Trial after license activation. It inspects source representations, settings, mapping injection and sort order. On Trial, compare all four original documents from the fidelity fixture. On 9.6.0 Trial, replay the console cases locally and vary `index` and `ignore_above` independently at three byte boundaries. The [Columnar reference](https://www.elastic.co/docs/reference/elasticsearch/columnar) and old console observation differ for oversized values. Keep accepted and rejected cases and inspect counts. The console uses JSON rows in place of text, single-index lookups and zero replicas. The two original requests remain distinct from the 18 new boundary probes. See [LogsDB settings](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure) and [getting settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings).
- `matrix` indexes 4,000,000 synthetic documents per round across 20 fresh streams. The original 5000-document chunks use seed 42. The second round reverses dataset and configuration order. Each of 80 query groups has three warmups and 15 measurements, giving 1,200 measured requests and 240 warmups per round. Inspect the client and server series separately. Elapsed ingestion includes capture work. Concurrent client count is one. Ranges from 00:30 UTC are empty on fields200 and longmsg. Keep their zero-hit checks apart from latency comparisons.
- `start.json` pins inputs and the capture program. Environment files and node logs retain the image ID, cluster UUID, build, license, JVM, resources and client. Each compressed JSON Lines record has a label, payload hash and length, method, path, UTC time, client duration in ns, status, Warning headers and parsed response. Bulk bodies are regenerated. The ingest response preserves status, result, target, shard failures and item errors through a response filter. The two-message phrase fixture is in [capture.py](capture.py). The output contains synthetic data and local cluster identifiers. Review publication scope before sharing.
- `python3 -B verify.py FIRST SECOND` uses the standard library offline. It checks the file manifest, image/build, distinct clusters, data and query guards, regenerates the original inputs and returns JSON. Inspect `matrix.review` for withdrawals, `drift` for relative differences, `baseline_comparison` for retention ratios and `order_check` for reversals and ties. A summary can contain review flags with exit status zero. A changed checksum, hard mismatch or missing response stops verification. Commit the new captures and review separately from the old summaries.

## Time and capacity estimates

Allow roughly 3–12 minutes for eight functional nodes plus 60–120 minutes for four full matrix rounds on an otherwise idle workstation. The original first-round ingest times sum to 254.9 s for 9.5.5 and 184.3 s for 9.6.0. Two waits of 12 s × 20 cells add 480 s per full round before generation, merging, requests, compression and offline checks. These estimates are planning allowances. The runner makes no cloud allocation.

Reserve at least 2 GiB in system temporary storage, 1 GiB for captures and 5 GiB of free Docker disk beyond the local images, plus room for the engine's watermarks. The largest old first-round pre-merge shard was about 194 MB. [Force merge](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) can need up to three times the shard size in free space. The runner stops writes first, merges only the current backing index and removes the stream after collection. [Disk usage](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage) is expensive. Individual structures are estimates. Base decisions on primary bytes and verified document counts.

The local runs cannot recover missing 9.5.5 Hosted server samples, reconstruct a lost 9.6.0 Hosted response or establish deployment-wide behavior. Preserve the historical caveats and treat any Hosted check as a separate protocol.
