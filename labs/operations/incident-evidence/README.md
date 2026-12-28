# When a higher HTTP success rate coincides with a missing replica

[한국어](README.ko.md)

On December 20, 2026, each test used two fresh Elasticsearch 9.6.0 Basic containers on Rancher Desktop. Each had 2 CPUs, 2,160 MiB of memory and a 768 MiB heap. No published ports, host data, external network or real credentials. Security was off inside these disposable nodes. The scripts only remove their own containers.

## Replay

From this directory, use Python 3.10+ with assertions enabled. The first three commands check saved data. For a new run, use unused paths, a local Docker context and a cached `docker.elastic.co/elasticsearch/elasticsearch:9.6.0` image.

```sh
python3 -B check.py
python3 -B ../../editorial-103/readiness/check.py
python3 -B check_search.py
python3 -B run.py new-capture
python3 -B check.py new-capture
python3 -B search.py new-hits
python3 -B check_search.py new-hits
python3 -B headers.py new-headers.jsonl
```

## Two independent experiments

1. [Collection](run.py) runs the [37 GETs](../offline-collect.sh) and [12 console requests](../incident-first-30min.console) in order, including the repeated settings check. The synthetic index starts with one primary and no replicas. Request one replica on the same node, then repeat. In [run 1](raw/run1.jsonl) and [run 2](raw/run2.jsonl), green yielded 36/37 and 11/12 HTTP 200 responses. Yellow yielded 37/37 and 12/12. All bodies were nonempty. The only 400 was an [allocation explanation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) without a target when no shard was unassigned. With a missing replica the same call returned 200 and `same_shard` denied placement. The run-to-run difference was zero for every status count. The cluster-wide active primary count at yellow was 2 then 1. Background work and request order were uncontrolled. We compared the named index and the status codes, not throughput. Each file has five setup records and 98 observations with a status, byte count and SHA-256 of the received body. We kept the JSON responses for setup, health, allocation explanation and explicit cluster settings. Other response contents and OS output are excluded.
2. [Search](search.py) repeats the [original fixture](../../editorial-103/readiness/run.py) with `size: 2` in place of 0, including the aggregation request. [Run 1](hits/run1.jsonl) and [run 2](hits/run2.jsonl) each preserve all 43 requests and responses after startup. The [check](check_search.py) compares the requests and statuses with the old pair. A missing primary in a new, empty index gave HTTP 200 with one failed shard and ID 1 when partial results were allowed, and 503 otherwise. With both primaries active only ID 1 appeared until the explicit write of ID 2. Both runs agreed on IDs, counts and failures. No document was lost. Neither experiment measures recovery time.

[Header test](headers.py) uses a separate loopback HTTP stub, dummy values and no host diagnostics. The [six observations](raw/headers.jsonl) cover no header, an API key and HTTP Basic authentication twice each. All 37 headers or their absence matched per case, the new directory had mode 0700 and a second call refused to overwrite it. This checks transport only. It does not validate Elasticsearch permissions, TLS, hosted deployments or Support Diagnostic sanitization.
