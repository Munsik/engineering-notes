"""Check saved responses offline. Run with Python 3, without -O."""
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "raw"
if not __debug__:
    raise RuntimeError("Enable assertions")


def trial(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    steps = [row["step"] for row in rows]
    assert len(steps) == len(set(steps))
    polls = [step for step in steps if step.startswith("wait_")]
    assert polls and steps == [
        "version", "license", "create", "write_A", "write_B", "before",
        "repo", "verify", "policy", "execute", *polls, "write_C", "delete_A",
        "restore", "ready", "live", "restored"]
    assert all(row["status"] in (200, 201) for row in rows)
    req = {r["step"]: r for r in rows}
    data = {k: v["result"] for k, v in req.items()}
    assert data["version"]["version"]["number"] == "9.6.0"
    assert data["license"]["license"]["type"] == "basic"
    assert req["create"]["body"]["settings"] == {"number_of_shards": 1, "number_of_replicas": 0}
    assert len(data["verify"]["nodes"]) == 1 and data["policy"]["acknowledged"]
    name = data["execute"]["snapshot_name"]
    snap, = data[polls[-1]]["snapshots"]
    assert snap["snapshot"] == name and snap["state"] == "SUCCESS"
    assert snap["indices"] == ["orders-test"] and snap["shards"]["failed"] == 0
    restore = data["restore"]["snapshot"]
    assert restore["snapshot"] == name and restore["indices"] == ["restored-orders-test"]
    assert restore["shards"] == {"total": 1, "successful": 1, "failed": 0}
    assert not data["ready"]["timed_out"] and data["ready"]["status"] == "green"
    assert data["ready"]["active_shards"] == 2 and data["ready"]["number_of_nodes"] == 1
    assert data["delete_A"]["result"] == "deleted" and data["delete_A"]["_id"] == "A"
    amounts = {"A": 10, "B": 20, "C": 30}
    for key, amount in amounts.items():
        step = "write_" + key
        assert req[step]["body"] == {"order": key, "amount": amount}
        assert data[step]["_id"] == key and data[step]["result"] == "created"
    for label, ids in (("before", "AB"), ("live", "BC"), ("restored", "AB")):
        target = "restored-orders-test" if label == "restored" else "orders-test"
        assert req[label]["route"].startswith(target + "/_search?")
        assert req[label]["body"] == {"size": 10, "sort": ["amount"]}
        assert data[label]["_shards"]["failed"] == 0 and data[label]["_shards"]["successful"] == 1
        hits = data[label]["hits"]
        assert hits["total"] == {"value": 2, "relation": "eq"}
        assert hits["hits"] == [{"_id": k, "_source": {"order": k, "amount": amounts[k]}} for k in ids]
    print(path.name, "green, live B C, restored A B, shared B only")
    return snap["uuid"]


assert trial(root / "run1.jsonl") != trial(root / "run2.jsonl")
previous = json.loads((here.parents[1] / "repeat-96/local-restart.json").read_text())
assert previous["version"]["number"] == "9.6.0" and len(previous["rounds"]) == 2
for row in previous["rounds"]:
    for stage, nodes, copies in (("before", 3, 2), ("down", 2, 1), ("rejoined", 3, 1), ("restored", 3, 2)):
        sample = row[stage]["protected"]
        h = sample["health"]
        assert not h["timed_out"] and h["number_of_nodes"] == nodes
        assert h["active_primary_shards"] == 1 and h["active_shards"] == copies
        assert h["unassigned_shards"] == 2 - copies
        assert h["status"] == ("green" if copies == 2 else "yellow")
        assert sample["count"]["status"] == 200
        assert sample["count"]["response"] == {"count": 800, "_shards": {"failed": 0}}
print("Historical protected index, two rounds with 800 documents and 2/1/1/2 active copies")
