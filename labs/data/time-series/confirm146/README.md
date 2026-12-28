# Confirming the TSDS examples on Elasticsearch 9.5.5

[한국어](README.ko.md) · [Plan and withdrawal criteria](PLAN.md) · [Original program](../run.py) · [Earlier results](../results)

Both 9.5.5 Basic clusters reproduced the time bounds and the collision. A second value at the same series ID and timestamp returned 409. A search at that timestamp returned only the first value (0.5). With the failure store enabled, all four creates returned 201, but two went to the failure store and only two to the main stream. Look at individual item destinations before reporting a successful write.

## Results recorded December 27, 2026

Each node used one CPU and a 1 GiB heap. Basic and Trial each ran twice on fresh clusters. The original measurements are separate. The new runs cannot establish the older cluster's license or disk state. The merge watermark was 95% throughout the four new runs. The default allocation high watermark was 90%.

- The start was accepted and the end was rejected in both Basic runs. Disabling automatic creation of past indices rejected the point five hours in the past. Replaying it with the setting enabled succeeded.
- For each mode, one primary held 120,000 points. After flush, three consecutive readings of primary store size agreed with disk analysis. The last column gives the absolute difference between the two runs in bytes over the whole index. This measures storage for the synthetic data, not an isolated license effect.
- Trial downsampled 72,000 points for 200 hosts at five-minute intervals. When the first point was 100 seconds into a bucket, 13 buckets per host yielded 2,600 documents. Moving the start to the bucket boundary gave 12 per host and 2,400 documents. The original sample count was 72,000 in both cases, in both runs. Initial target sizes were 175,145 and 158,369 bytes. After flush the sizes were 175,185 and 158,409 bytes.

| Tier and mode | Run 1 (B/doc) | Run 2 (B/doc) | Absolute difference (B) |
| --- | ---: | ---: | ---: |
| Basic · standard | 59.372 | 59.325 | 5,666 |
| Basic · logsdb | 41.061 | 40.979 | 9,821 |
| Basic · time_series | 39.488 | 39.489 | 172 |
| Trial · standard | 59.422 | 59.964 | 65,023 |
| Trial · logsdb | 25.700 | 25.749 | 5,824 |
| Trial · time_series | 16.703 | 16.703 | 0 |

Run `python3 -B verify_capture.py` here to check the [saved responses](captures/manifest.json) offline. The [first verifier](verify.py) matched the stream by tag and path and stopped with `ValueError: too many values to unpack`. A stream has PUT, GET and DELETE at the same path. [The correction](verify_capture.py) validates the full sequence and selects GET for the two read decoders. It preserves the original capture, hypotheses and verifier. All checks passed on the retained inputs. The commands below are for a fresh capture in a separate directory.

## Before a new capture

Copy the plan, Python files and documentation into a new subdirectory of `labs/data/time-series`. Leave the archived `captures` directory in place. Commit the plan and scripts before the first observation. Keep the parent inputs unchanged. Use Python 3.11+ with requests, a local Unix-socket Docker engine and the installed official image docker.elastic.co/elasticsearch/elasticsearch:9.5.5. A capture refuses to reuse its captures directory. For a repeat, copy just the protocol files, scripts and documentation into a new sibling directory.

Allow roughly 4–10 minutes for four serial containers and another 20–120 seconds for local verification. Budget 40–150 MiB of compressed evidence, at least 1 GiB of free host space and 2 GiB of available Docker disk space beyond the installed image. The checks also require less than 85% unavailable space. These are planning estimates and safeguards, with no benchmark or cloud charge implied. The global D time window is finite. A cold or busy engine may need a fresh complete run.

Run from the new directory on a trusted local machine. Security is off. A random port is published on IPv4 loopback only. Other local users and containers sharing the bridge may still have access. The program creates and deletes synthetic streams, templates and downsample targets and changes a past-index setting on each disposable node. The program never raises a disk watermark. The finally block removes only the container it created and its anonymous volumes. A forced kill may leave an orphan. Inspect the exact lab container before cleanup. Never use a global prune.

```bash
python3 -B record.py capture
python3 -B verify_capture.py
```

## Reading the evidence

Verification uses only the Python standard library and requires a completed capture. It sends no requests. The capture contains start and manifest files and one directory per cluster. Each phase records a UTC reference, environment checks, the parent summary and gzip JSON Lines. Each row contains the sequence, receive time, observation label, method, path, JSON request body when applicable, serialized request SHA-256, HTTP status and JSON response. Bulk payloads are represented by their digest. The verifier regenerates them from the fixed clock and seed. It checks individual replies without using the parent as the expected-answer calculator. Cluster settings are limited to the disk and TSDS keys, license responses to state and type. The program records no host endpoint or access credentials.

There are 1,728,036 attempted creates including the four independent boundary probes across both Basic nodes. D contributes 1,440,000 and E contributes 288,000. A–C contribute the remaining 32 original creates. An accepted failure-store document is excluded from normal points. The offline report shows counts, initial and converged primary bytes and differences between runs. Retain any incomplete directory. Review failures and report both repetitions before updating either article.
