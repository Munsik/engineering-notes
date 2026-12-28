"""Verify both raw runs and independently recalculate the older observations."""
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]) if len(sys.argv) == 2 else here / "raw"
history = json.loads((here.parents[1] / "ops-checks/results/water.json").read_text())
assert len(history) == 2


def usage(fs):
    return 100 * (1 - fs["available_in_bytes"] / fs["total_in_bytes"])


def report(label, rows):
    print(label, "used %, block s, release s", rows)
    print("ranges (pp, s, s)", [round(max(col)-min(col), 3) for col in zip(*rows)])


old = []
for entry in history:
    assert entry["fill_mib"] == 247 and entry["initial"]["total"] == 256*1048576
    assert entry["during"][:2] == [429, "cluster_block_exception"]
    assert entry["before"][0] in (201, 200) and entry["after"][0] == 200
    up, down = entry["rise"][-1], entry["fall"][-1]
    assert up["block"] == "true" and down["block"] is None
    old.append((round(100*(1-up["available"]/up["total"]), 2), up["seconds"], down["seconds"]))
report("historical", old)

fresh = []
for i in (1, 2):
    records = list(map(json.loads, (root / f"run{i}.jsonl").read_text().splitlines()))
    last = {r["step"]: r for r in records}
    assert last["version"]["result"]["version"]["number"] == "9.6.0"
    assert last["license"]["result"]["license"]["type"] == "basic"
    assert last["ready"]["result"]["status"] == "green"
    assert last["ready"]["result"]["number_of_nodes"] == 1
    assert last["create"]["body"]["settings"] == {"number_of_shards": 1, "number_of_replicas": 0}
    for r in records:
        if "status" not in r:
            continue
        step = r["step"]
        if step in ("during", "delete_doc", "immediate"):
            assert r["status"] == 429 and r["result"]["error"]["type"] == "cluster_block_exception"
        else:
            assert r["status"] == (201 if step == "before" else 200), step
        if step in ("before", "during", "immediate", "after"):
            assert (r["method"], r["route"], r["body"]) == ("PUT", "water/_doc/test", {"test": 1})
    def used(step):
        fs = next(iter(last[step]["result"]["nodes"].values()))["fs"]["total"]
        assert fs["total_in_bytes"] == 256*1048576
        return usage(fs)
    assert used("initial") < 90 < 95 < used("full") and used("final") < 90
    key = "index.blocks.read_only_allow_delete"
    for phase, blocked in (("rise", True), ("fall", False)):
        flags = [r["result"]["water"]["settings"].get(key) == "true" for r in records if r["step"] == phase]
        assert flags[-1] == blocked and all(f != blocked for f in flags[:-1])
    fresh.append((round(used("full"), 2), last["rise_time"]["seconds"], last["fall_time"]["seconds"]))
report("new", fresh)
