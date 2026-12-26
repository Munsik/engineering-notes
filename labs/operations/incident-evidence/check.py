"""Verify the measured response codes and the reasons for them, without a running cluster."""
import json
from pathlib import Path
import sys
from run import HERE, inputs

if not __debug__:
    raise RuntimeError("Enable assertions")


def verify(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    collector, console = inputs()
    routes = {"collector": [url for _, url in collector], "console": console}
    assert len(rows) == 103
    setup = [r for r in rows if r["source"] == "control"]
    assert len(setup) == 5 and all(r["status"] == 200 for r in setup)
    assert setup[0]["response"]["version"]["number"] == "9.6.0"
    assert setup[1]["response"]["license"]["type"] == "basic"
    assert setup[2]["input"] == {"settings": {"number_of_shards": 1, "number_of_replicas": 0}}
    assert setup[4]["input"] == {"index.number_of_replicas": 1}
    for phase, missing in [("green", 0), ("yellow", 1)]:
        for group, expected in routes.items():
            sample = [r for r in rows if (r["phase"], r["source"]) == (phase, group)]
            assert [r["route"] for r in sample] == expected
            assert all(r["method"] == "GET" and r["input"] is None and r["size"] > 0 for r in sample)
            if group == "collector":
                health, = [r["response"] for r in sample if r["route"] == "/_cluster/health"]
                assert health["status"] == phase and health["unassigned_shards"] == missing
                assert health["unassigned_primary_shards"] == 0
                print(path.name, phase, "active primaries", health["active_primary_shards"])
            row, = [r for r in sample if r["route"] == "/_cluster/allocation/explain"]
            reply = row["response"]
            if missing:
                assert row["status"] == 200 and reply["index"] == "evidence" and reply["primary"] is False
                assert reply["shard"] == 0 and reply["can_allocate"] == "no"
                assert any(d["decider"] == "same_shard" and d["decision"] == "NO"
                           for node in reply["node_allocation_decisions"] for d in node["deciders"])
            else:
                assert row["status"] == 400 and "no unassigned shards" in reply["error"]["reason"]
            assert all(r["status"] == 200 for r in sample if r is not row)
            print(group, sum(r["status"] == 200 for r in sample), "/", len(sample))
    return [(r["phase"], r["source"], r["method"], r["route"], r["input"], r["status"]) for r in rows]


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "raw"
    assert verify(folder / "run1.jsonl") == verify(folder / "run2.jsonl")
    print("Both runs used the same requests and returned the same HTTP statuses.")
