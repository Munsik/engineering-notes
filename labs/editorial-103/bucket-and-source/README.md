# Distinguish missing rows from missing fields

See the [pre-run expectations](plan.ko.md). With Python 3, Docker and the cached official Elasticsearch 9.6.0 image, use two new directories. Each run creates and removes one isolated container with networking off, no published ports, a trial license, a 3 GiB limit and a 1 GiB heap.

```sh
python3 -B compare.py repeat1 > repeat1.log
python3 -B compare.py repeat2 > repeat2.log
cmp repeat1.log repeat2.log
```

Each responses.jsonl row records the method, path, HTTP status, body and warning headers. The script generates all inputs, including 14 timestamps from the gap case in restart-and-tools. Posting data directly to the job uses a deprecated API for this isolated comparison. It does not exercise a datafeed.

In both runs the bounded query matched 12 finalized buckets. With size 8 the oldest row returned was 00:20 UTC. The zero at 00:15 only appeared on the requests for 12. The second comparison kept the same two hits. Requesting only section omitted both bodies. Requesting both fields again restored both texts. This tested response projection only. It did not check authorization, prompt construction or generation. The printed summaries matched across runs. Timestamps of execution, resource identifiers and search timings can differ.
