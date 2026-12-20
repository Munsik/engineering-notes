"""Validate a captured pair offline. No cluster connection."""
import json
from pathlib import Path
import sys


def verify(path):
    rows = [json.loads(s) for s in path.read_text().splitlines()]
    steps = {v["step"]: v for v in rows}
    assert len(steps) == len(rows) == 19
    assert {k: v["status"] for k, v in steps.items() if v["status"] != 200} == {
        "no_target": 400, "write_all": 503, "write_1": 201}
    results = {k: v["result"] for k, v in steps.items()}
    assert results["version"]["version"]["number"] == "9.6.0"
    assert results["license"]["license"]["type"] == "basic"
    assert "no unassigned shards" in results["no_target"]["error"]["reason"]
    defaults = results["defaults"]["probe-yellow"]["defaults"]["index"]
    assert defaults["write"]["wait_for_active_shards"] == "1"
    assert defaults["unassigned"]["node_left"]["delayed_timeout"] == "1m"
    assert defaults["allocation"]["max_retries"] == "5"
    for key in ("yellow", "after", "green"):
        h = results[key]
        assert h["number_of_data_nodes"] == h["active_primary_shards"] == h["active_shards"] == 1
        assert h["status"] == ("green" if key == "green" else "yellow")
        assert h["unassigned_shards"] == int(key != "green")
    assert {(r["prirep"], r["state"], r["unassigned.reason"]) for r in results["shards"]} == {
        ("p", "STARTED", None), ("r", "UNASSIGNED", "REPLICA_ADDED")}
    decision = results["explain"]["node_allocation_decisions"][0]["deciders"]
    assert any(d["decider"] == "same_shard" and d["decision"] == "NO" for d in decision)
    for n in ("all", "1"):
        request = steps["write_" + n]
        assert request["body"] == {"n": 1} and request["method"] == "PUT"
        assert request["route"] == "probe-yellow/_doc/1?refresh=true&timeout=2s&wait_for_active_shards=" + n
    assert results["write_all"]["error"]["type"] == "unavailable_shards_exception"
    assert results["write_1"]["_shards"] == {"total": 2, "successful": 1, "failed": 0}
    assert [results[k]["count"] for k in ("count_all", "count_1", "final")] == [0, 1, 1]
    # Indicator timing is observed, never a condition for successful writes.
    print(path.name, results["report"]["indicators"]["shards_availability"])
    return [(v["step"], v["method"], v["route"], v["body"], v["status"]) for v in rows]


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("raw")
    assert verify(folder / "run1.jsonl") == verify(folder / "run2.jsonl")
    print("Two runs, 19 requests each. Same requests, statuses, active copies and counts.")
