# Writing to a yellow index

[한국어](README.ko.md) · [Run 1](raw/run1.jsonl) · [Run 2](raw/run2.jsonl)

On December 20, 2026 we ran two independent Elasticsearch 9.6.0 Basic containers in sequence on Rancher Desktop. Each used two CPUs, 2,160 MiB of memory, a 768 MiB heap, no published port, no mounted data and no external network. Security was off inside the isolated container. All documents were synthetic.

From this folder, use `python3 check.py` to check the archived pair. To repeat, use Python 3.10+, Docker and the local image named in [run.py](run.py). Run `python3 run.py /tmp/new-yellow-trial` with an unused directory and then `python3 check.py /tmp/new-yellow-trial`. Only the containers started by the runner are removed. Each run records 19 calls after startup. The two clean starts are the independent repetitions.

With one active primary and an unassigned replica, both runs returned 503 for `all` and 201 for `1` with the same ID, document and two-second timeout. Counts after each attempt were 0 and 1. The successful response reported two copies in total, one successful and zero failed. Removing the replica requirement changed health to green with one active copy. No status or count differed across runs. The order was fixed. We did not measure latency or simulate permanent disk loss.

In both runs the cluster health API reported yellow for the index. Just afterward the health report indicator was green and mentioned a replica being created. These sequential observations do not establish how long the discrepancy lasts. The shard listing and allocation explanation established the missing replica and the same-node constraint.
