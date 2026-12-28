# Rollover after restoring a data stream under a new name

[한국어](README.ko.md)

On December 21, 2026 we started two fresh self-managed Elasticsearch 9.6.0 Basic nodes in sequence. Each container had two CPUs, 2160 MiB of memory and a 768 MiB heap. Only loopback was available, with no external network, published ports or host mounts. Disabled security and the local filesystem repository are for this single-node test only.

From this folder, run `python3 -B check.py` for [run one](raw/run1.jsonl) and [run two](raw/run2.jsonl). With the image specified in [run.py](run.py) present in local Docker, use `python3 -B run.py fresh` with a new path, then `python3 -B check.py fresh`. The container and its repository are removed after each run.

- Lines 1–10. Index one synthetic order on one primary with no replicas. Snapshot without global state and restore source-events as trial-events. Check health and search. We deliberately omitted the matching destination template to expose a failure. Prepare it before a real restore.
- Lines 11–16. Send the same unconditional rollover request before and after adding the template. Both runs went from HTTP 400 to 200. Immediately after failure, health was still green and search still found one order.
- Lines 17–21. Write the same body with a new ID and check the write index, mapping and returned IDs. Both runs gave 201, generation two and two hits. Counts and generation numbers varied by zero between runs at each step. The second document is intentional and cannot establish retry deduplication. We did not measure recovery time or multi-node performance.
