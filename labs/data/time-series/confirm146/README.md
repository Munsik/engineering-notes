# Confirming the TSDS examples on Elasticsearch 9.5.5

[한국어](README.ko.md) · [Plan and withdrawal criteria](PLAN.md) · [Original program](../run.py) · [Earlier results](../results)

This draft records no new measurements. The goal is to check create responses, stored points, stream ranges, past indices, primary sizes and five-minute summaries on two fresh Basic nodes and two fresh Trial nodes. A new result cannot supply the missing historical version, license or disk responses. Keep both sets separate.

## Before capture

Place these files together in a new subdirectory of labs/data/time-series. Commit the plan and scripts before the first observation. Keep the parent inputs unchanged. Use Python 3.11+ with requests, a local Unix-socket Docker engine and the installed official image docker.elastic.co/elasticsearch/elasticsearch:9.5.5. A capture refuses to reuse its captures directory. For a repeat, copy just the protocol files, scripts and documentation into a new sibling directory.

Allow roughly 4–10 minutes for four serial containers and another 20–120 seconds for local verification. Budget 40–150 MiB of compressed evidence, at least 1 GiB of free host space and 2 GiB of available Docker disk space beyond the installed image. The checks also require less than 85% unavailable space. These are planning estimates and safeguards, with no benchmark or cloud charge implied. The global D time window is finite. A cold or busy engine may need a fresh complete run.

Run from the new directory on a trusted local machine. Security is off. A random port is published on IPv4 loopback only. Other local users and containers sharing the bridge may still have access. The program creates and deletes synthetic streams, templates and downsample targets and changes a past-index setting on each disposable node. The program never raises a disk watermark. The finally block removes only the container it created and its anonymous volumes. A forced kill may leave an orphan. Inspect the exact lab container before cleanup. Never use a global prune.

```bash
python3 -B record.py capture
python3 -B verify.py
```

## Reading the evidence

Verification uses only the Python standard library and requires a completed capture. It sends no requests. The capture contains start and manifest files and one directory per cluster. Each phase records a UTC reference, environment checks, the parent summary and gzip JSON Lines. Each row contains the sequence, receive time, observation label, method, path, JSON request body when applicable, serialized request SHA-256, HTTP status and JSON response. Bulk payloads are represented by their digest. The verifier regenerates them from the fixed clock and seed. It checks individual replies without using the parent as the expected-answer calculator. Cluster settings are limited to the disk and TSDS keys, license responses to state and type. The program records no host endpoint or access credentials.

There are 1,728,036 attempted creates including the four independent boundary probes across both Basic nodes. D contributes 1,440,000 and E contributes 288,000. A–C contribute the remaining 32 original creates. An accepted failure-store document is excluded from normal points. The offline report shows counts, initial and converged primary bytes and differences between runs. Retain any incomplete directory. Review failures and report both repetitions before updating either article.
