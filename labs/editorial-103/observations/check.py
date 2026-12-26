"""Check each response and recompute over the named unit. No network."""
from collections import Counter
from math import ceil
from pathlib import Path
from statistics import median
import json
import sys
from run import CORPUS, datasets, mapping, queries

if not __debug__:
    raise RuntimeError("Enable assertions")

def check(path):
    rows = list(map(json.loads, path.read_text().splitlines()))
    results = {v["step"]: v for v in rows}
    assert len(results) == len(rows) == 83
    assert all(v["status"] == 200 for v in rows)
    assert results["version"]["result"]["version"]["number"] == "9.6.0"
    assert results["license"]["result"]["license"]["type"] == "basic"
    for label, n, docs in datasets():
        assert results[label+"-index"]["body"] == mapping(label)
        bulk = results[label+"-bulk"]
        assert list(map(json.loads, bulk["body"].splitlines())) == docs
        assert bulk["result"]["errors"] is False
        assert [item["index"]["status"] for item in bulk["result"]["items"]] == [201]*n
    order = list(queries(path.name))
    assert [r["step"] for r in rows[8:]] == [r[0] for r in order]
    for label,index,body in order:
        item = results[label]
        assert item["body"] == body and item["route"] == index+"/_search"
        assert not item["result"]["timed_out"] and item["result"]["_shards"]["failed"] == 0
    ranks = []
    for boost in (1, 2):
        hits, values, durations = [], [], []
        for i,q in enumerate(CORPUS["queries"]):
            req = results[f"q{i}-{boost}"]
            resp = req["result"]
            ids = [hit["_id"] for hit in resp["hits"]["hits"]]
            hits.append(next((k for k,doc in enumerate(ids,1) if doc in q["relevant"]),0))
            values.append(resp["took"])
            durations.append(req["elapsed_ns"]/1e6)
        ranks.append(hits)
        assert len(values)==36
        print(path.name,boost,"top 1",hits.count(1),"MRR@10",round(sum(1/r for r in hits if r)/36,4))
        for label,series in [("took",values),("client",durations)]:
            print(label, *[round(x,3) for x in sorted(series)[17:19]], "median ms", round(median(series),3))
    print("changed first-relevant ranks", [i+1 for i,(a,b) in enumerate(zip(*ranks)) if a!=b])
    for t,n in [(54,8),(55,4)]:
        data = results[f"calls-{t}"]["result"]["aggregations"]["services"]
        assert data["sum_other_doc_count"]==0
        cells = {(s["key"],m["key"]):m["doc_count"] for s in data["buckets"] for m in s["minutes"]["buckets"]}
        assert len(cells)==90 and sum(cells.values())==97
        assert sum(v for (service,minute),v in cells.items() if minute=="54")==n
        if t==54:
            first=set(cells)
        assert set(cells)==first
    data = results["durations"]["result"]["aggregations"]
    assert data["once"]["sum_other_doc_count"]==data["weighted"]["sum_other_doc_count"]==0
    once = [v["duration"]["value"] for v in data["once"]["buckets"]]
    weighted = [v["key"] for v in data["weighted"]["buckets"] for _ in range(v["doc_count"])]
    assert Counter(weighted) == Counter(once+[10000]*19)
    for values,n,expected in [(once,100,9500),(weighted,119,10000)]:
        assert len(values)==n and sorted(values)[ceil(.95*n)-1]==expected
    print("97 rows / 90 bins, minute 54: 8 vs 4. p95 per conversation vs per row: 9500 vs 10000 ms")
    return ranks

if __name__ == "__main__":
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent
    a,b=[check(root/f"run{r}.jsonl") for r in (1,2)]
    print("rank changes between runs",sum(x!=y for group,other in zip(a,b) for x,y in zip(group,other)))
