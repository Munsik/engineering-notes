# A successful API response can hide an incomplete recovery

[한국어](README.ko.md)

On December 20, 2026, we started two fresh Elasticsearch 9.6.0 Basic nodes in sequence on Rancher Desktop. Each had two CPUs, 2,160 MiB of memory and a 768 MiB heap. The container has no external network, ports or shared data. [The runner](run.py) uses only its internal loopback address. It creates all input and removes only the container it started. Never use the allocation constraint from this exercise on a live cluster.

## Reproduction and counting

From this directory, run `python3 check.py` for [run 1](run1.jsonl) and [run 2](run2.jsonl). For a fresh pair with the local 9.6.0 image, run `python3 run.py /tmp/new-audit-pair` using an unused path, then `python3 check.py /tmp/new-audit-pair`. There are 43 recorded requests per run after startup checks. Setup and recovery depend on earlier steps. The two clean starts are the repetitions. Both had the same inputs, statuses, mappings, failed shard counts and hit counts. We do not compare latency. An earlier pilot requested the license too soon and received 404. The recorded runs waited for Basic before collecting evidence.

## Two failure modes

- **Template rollback.** Each write sent the same string to the same alias and document ID. Changing the [index template](https://www.elastic.co/docs/manage-data/data-store/templates) from keyword to long left the first generation writable (200 for an update). The next generation rejected the value (400). Restoring the template alone still yielded 400. The next [rollover](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover) created a keyword field and yielded 201. Both the first and third indices held a document. Check mappings and reconcile replays by business ID before resuming delivery.
- **A missing shard.** The query covered all matching indices. One missing replica yielded one hit and zero failed shards. One missing primary on a new empty index yielded one hit and one failed shard with [partial results](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) allowed, or 503 with them disabled. After removing the allocation filter, the same query still returned one hit with both primaries available. The count rose to two only after a second write. A hit is one matching document, not a count of available shards. No data loss, outage duration or multi-node recovery time was measured.
