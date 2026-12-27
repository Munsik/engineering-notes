# Rechecking the log storage comparison

[한국어](README.ko.md) · [Plan and withdrawal rules](PLAN.md) · [Existing lab](../README.md) · [Existing results](../results/)

The original comparison used tarballs on different machines. This follow-up records local HTTP responses, per-request timings, exact request digests, deployment details and independent repetitions for Elasticsearch 9.5.5 and 9.6.0. Both commands below are for new samples. This directory contains the protocol and code. Results require a complete pair of captures and an offline review.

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
