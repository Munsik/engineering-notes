# Force merge targets on a single shard

[한국어](README.ko.md)

On 2026-12-21 we compared a target of two segments with one. Each run started a fresh local Elasticsearch 9.6.0 Basic node with no external network, no host mount, a two-CPU quota, 2160 MiB of memory and a fixed 768 MiB heap. The runner removes its own container and volumes. Use a local Docker engine with the image in [run.py](run.py) already present.

From this folder run `python3 -B run.py fresh` with a new output path. Run `python3 -B check.py` to check the archived [first](raw/run1.jsonl) and [second](raw/run2.jsonl) runs. To check a new capture, put a copy of check.py beside a new directory named raw containing the two new files.

Each target uses a separate ordinary index on the same node, in fixed order 2 then 1. One primary, no replicas, periodic refresh off. Index integers 1 through 6 with the same IDs, refresh each write, block writes and flush. Compare the primary's searchable segments and the names of .si files before and after the synchronous request. Confirm the same six sorted values and zero deletions. Each line preserves a request or directory listing. The ls route substitutes the index name for its UUID and status 0 means success.

Both runs started with six segments and 20 directory entries including the lock. Target 2 left two segments and eight entries. Target 1 left one segment and five entries. The between-run range was zero for each count. Immediate primary store readings stayed at 24,964 bytes throughout. These readings do not establish a final disk saving. This test measures neither latency nor historical cloud behavior.
