# Which searches does the cluster reject?

[한국어](README.ko.md) · [Run 1](raw/run1.jsonl) · [Run 2](raw/run2.jsonl)

Run in this directory with Python 3 and Docker. Cache `docker.elastic.co/elasticsearch/elasticsearch:9.6.0` locally. Use a new output directory each time. The runner creates and removes a fresh Basic node per trial with no external network or published ports, security disabled, 2 CPUs, 2160 MiB memory and 768 MiB heap.

```sh
python3 -B check.py
python3 -B run.py fresh
python3 -B check.py fresh
```

Each run indexes service-1, api-1 and service-2 with the same timestamp into one primary without replicas. The same string is indexed as a keyword (name), stored as a keyword with doc values only (name.dv) and indexed as a wildcard field (name.pattern). The exact query asks for service-1 and the pattern is *-1. Read the cells as hit counts unless marked HTTP. The cluster setting is search.allow_expensive_queries. Null removes the override.

| Request / 요청 | true | false | null |
| --- | --- | --- | --- |
| term · name | 1 | 1 | 1 |
| term · name.dv | 1 | HTTP 400 | 1 |
| wildcard · name | 2 | HTTP 400 | 2 |
| wildcard · name.pattern | 2 | 2 | 2 |

Both runs agreed in all 12 cells. With the override removed, we set search.max_buckets to 2. Two buckets succeeded, three failed with HTTP 400. Composite pages yielded 2, 1 and 0 keys. A PIT cursor with the timestamp alone returned an empty page. Copying the full sort array yielded all three IDs. Between-run differences were zero for counts and HTTP codes. Do not infer latency or heap savings. PIT IDs are local to each disposable node and closed at the end.

The checker separately reads [old local probes](../../repeat-96/local-restart.json) and [Hosted counts](../../repeat-96/ech-aggregation.json). The historical [generator](../../repeat-96/console.py) supplied fixed keys matched against the recorded responses. The new runner uses the returned after_key dynamically.
