import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

from cluster import call, clock, ready, save, url, wait

query = {
    "size": 0,
    "query": {"match_all": {}},
    "aggs": {
        "hash": {
            "sum": {
                "script": {
                    "source": "long x=doc['n'].value; for(int j=0;j<200;j++){x=(x*31+j)%1000003;} return x;"
                }
            }
        }
    },
}


def snapshot():
    n = next(iter(call("_nodes/n2/stats/jvm,thread_pool,process")["nodes"].values()))
    return {
        "cpu_ms": n["process"]["cpu"]["total_in_millis"],
        "heap": n["jvm"]["mem"]["heap_used_in_bytes"],
        "gc": {
            k: [v["collection_count"], v["collection_time_in_millis"]]
            for k, v in n["jvm"]["gc"]["collectors"].items()
        },
        "pool": {
            k: n["thread_pool"]["search"][k]
            for k in ("completed", "rejected", "queue", "active")
        },
    }


def test(workers):
    barrier = threading.Barrier(workers)

    def worker(_):
        rows = []
        with requests.Session() as s:
            barrier.wait()
            while clock() < end:
                t = clock()
                r = s.post(
                    url + "load/_search?request_cache=false", json=query, timeout=30
                )
                elapsed = clock() - t
                j = r.json()
                assert r.status_code in (200, 429), str(j)[:200]
                if r.ok:
                    assert not j["timed_out"] and not j["_shards"]["failed"]
                rows.append(
                    [
                        round(t - start, 4),
                        r.status_code,
                        round(1000 * elapsed, 2),
                        j.get("took"),
                    ]
                )
                time.sleep(0.04)
        return rows

    before = snapshot()
    polls = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        start = clock()
        end = start + 6
        jobs = [pool.submit(worker, i) for i in range(workers)]
        while not all(f.done() for f in jobs):
            polls.append([round(clock() - start, 3), snapshot()["pool"]])
            time.sleep(0.25)
        raw = sorted(row for j in jobs for row in j.result())
    seconds = round(clock() - start, 4)
    print(workers, len(raw), sum(r[1] == 429 for r in raw))
    return {
        "workers": workers,
        "seconds": seconds,
        "before": before,
        "after": snapshot(),
        "polls": polls,
        "raw": raw,
    }


if __name__ == "__main__":
    from cluster import verify_lab

    verify_lab()
    wait(ready)
    call(
        "load",
        {
            "settings": {
                "number_of_replicas": 0,
                "routing.allocation.require._name": "n2",
            },
            "mappings": {"properties": {"n": {"type": "long"}}},
        },
        "PUT",
    )
    payload = "".join(
        "{}\n{}\n".format('{"index":{}}', json.dumps({"n": i})) for i in range(30000)
    )
    r = requests.post(
        url + "load/_bulk?refresh=true&filter_path=errors",
        data=payload,
        headers={"Content-Type": "application/x-ndjson"},
        timeout=60,
    )
    assert not r.json()["errors"], r.text[:150]
    for i in range(5):
        call("load/_search?request_cache=false", query)
    rows = []
    for n in [1, 10, 1, 10]:
        rows.append(test(n))
        save("load", rows)
        time.sleep(2)
    call("load", method="DELETE")
