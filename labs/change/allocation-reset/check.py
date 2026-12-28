"""Verify requests, election membership, replica state and counts without a cluster."""
import json
from pathlib import Path
import sys

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "raw")
requests = []
for trial in (1, 2):
    rows = list(map(json.loads, (folder / f"run{trial}.jsonl").read_text().splitlines()))
    requests.append([(r["step"], r["method"], r["path"], r["body"]) for r in rows])
    assert all(r["status"] in (200, 201) and not r["response"].get("timed_out") for r in rows)
    data = {r["step"]: r["response"] for r in rows}
    assert len(data) == len(rows) == 26
    assert data["version"]["version"]["number"] == "9.6.0"
    assert data["license"]["license"]["type"] == "basic"
    initial = data["voters"]
    assert len(initial["nodes"]) == 3
    assert set(initial["metadata"]["cluster_coordination"]["last_committed_config"]) == set(initial["nodes"])
    assert all(data[k]["acknowledged"] for k in ("baseline", "restrict", "clear", "restore"))
    assert data["clear"]["persistent"] == {}
    for step, nodes, missing, layer, value in [
        ("before", 3, 0, "persistent", "all"),
        ("down", 2, 1, "persistent", "primaries"),
        ("back", 3, 1, "persistent", "primaries"),
        ("cleared", 3, 1, "defaults", "primaries"),
        ("final", 3, 0, "persistent", "all"),
    ]:
        config = data[step+"-settings"]
        assert config == {layer: {"cluster": {"routing": {"allocation": {"enable": value}}}}}
        h = data[step+"-health"]
        assert (h["number_of_nodes"], h["number_of_data_nodes"]) == (nodes, nodes-1)
        assert h["active_primary_shards"] == 1 and h["active_shards"] == 2-missing
        assert h["unassigned_shards"] == missing and h["delayed_unassigned_shards"] == 0
        assert h["status"] == ("yellow" if missing else "green")
        c = data[step+"-count"]
        assert c["count"] == 1 and c["_shards"]["failed"] == 0
        print(trial, step, layer, value, h["status"], missing, c["count"])
    why = data["reason"]
    assert why["can_allocate"] == "no" and why["primary"] is False
    decisions = why["node_allocation_decisions"]
    assert len(decisions) == 2
    assert all(any(d["decider"] == "enable" and d["decision"] == "NO" and
                   "primaries" in d["explanation"] for d in node["deciders"]) for node in decisions)
assert requests[0] == requests[1]
