"""Verify 120 archived configurations and compute paired client times, in ms."""
from pathlib import Path
from collections import defaultdict
import json, gzip, hashlib
from statistics import median

BASE = Path(__file__).resolve().parent
if not __debug__:
    raise SystemExit("Enable assertions")


def summary(values):
    return [round(v, 2) for v in (min(values), median(values), max(values))]


def calculate():
    clusters = set()
    images = set()
    report = []
    bodies = defaultdict(set)
    for node in (1, 2):
        folder = BASE/("time"+str(node))
        env = json.loads((folder/"environment.json").read_text())
        assert env["cluster"]["version"]["number"] == "9.6.0"
        assert env["license"]["license"] == {"status": "active", "type": "basic"}
        dev, = env["node"]["nodes"].values()
        assert dev["os"]["allocated_processors"] == 1 and dev["jvm"]["mem"]["heap_max_in_bytes"] == 2**30
        clusters.add(env["cluster"]["cluster_uuid"])
        images.add(env["image"])
        pairs = defaultdict(dict)
        for cycle in (1, 2, 3):
            path = folder/("cycle"+str(cycle))
            rows = json.loads((path/"mapping.json").read_text())
            with gzip.open(path/"raw.jsonl.gz") as f:
                raw = [json.loads(t) for t in f]
            assert len(rows) == 20 and len(raw) == 100
            expected = [(r, n, d) for r in (1, 2) for n in (100, 1000, 5000, 20000, 50000)
                        for d in ((True, False) if r == 1 else (False, True))]
            for j, row in enumerate(rows):
                r, n, d = expected[j]
                assert (row["run"], row["n"], row["dynamic"]) == (r, n, d)
                idx = f"bench-{r}-{n}-{int(d)}"
                data = raw[j*5:j*5+5]
                assert [line[0] for line in data] == ["PUT", "POST", "POST", "GET", "DELETE"]
                assert [line[3] for line in data] == [200, 201, 201, 200, 200]
                assert [line[1] for line in data] == ["/"+idx+s for s in ("", "/_doc?refresh=true", "/_doc?refresh=true", "/_mapping", "")]
                assert all(data[i][4]["acknowledged"] for i in (0, 4))
                assert all(data[i][4]["_shards"]["failed"] == 0 for i in (1, 2))
                assert data[1][4]["_id"] != data[2][4]["_id"]
                bodies[n].update(line[2] for line in data[1:3])
                props = data[3][4][idx]["mappings"]["properties"]
                assert len(props) == row["fields"] == n+1
                assert props["@timestamp"]["type"] == "date" and all(props[f"f{i:05}"]["type"] == "long" for i in range(n))
                create, first, second = row["create_first_second_ms"]
                assert min(create, first, second) > 0
                pairs[(n, cycle, r)][d] = [first, create+first, second]
        for n in sorted(bodies):
            for i, mode in enumerate(("first", "create+first", "second")):
                values = [p for (k, c, r), p in pairs.items() if k == n]
                delta = [round(p[True][i]-p[False][i], 2) for p in values]
                assert len(delta) == 6
                report.append(dict(node=node, fields=n, metric=mode,
                                   dynamic=summary([p[True][i] for p in values]),
                                   explicit=summary([p[False][i] for p in values]),
                                   paired_ms=summary(delta), positive=sum(x > 0 for x in delta),
                                   dynamic_first=delta[::2], explicit_first=delta[1::2]))
    assert len(clusters) == 2 and len(images) == 1
    for n, hashes in bodies.items():
        doc = {"@timestamp": "2026-11-27T00:00:00Z", **{f"f{i:05}":i for i in range(n)}}
        assert hashes == {hashlib.sha256(json.dumps(doc).encode()).hexdigest()}
    return report


if __name__ == "__main__":
    print(json.dumps(calculate(), indent=2))
