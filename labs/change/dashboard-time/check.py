"""Verify both trials, including the full input sequence and the separate search control."""
from pathlib import Path
import json
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "raw")
inputs = []
for n in (1, 2):
    env, *rows = map(json.loads, (root / f"run{n}.jsonl").read_text().splitlines())
    assert env["kibana"] == env["elasticsearch"] == "9.6.0"
    assert env["license"]["license"]["type"] == "basic"
    inputs.append([(r["method"], r["route"], r["port"], r["body"]) for r in rows])
    assert [r["status"] for r in rows] == [201, 201] + [200] * 10
    steps = {r["step"]: r for r in rows}
    assert steps["event"]["body"] == {"timestamp": "2026-12-01T10:30:00Z"}
    assert steps["event"]["result"]["_id"] == "receipt"
    window = {"from": "2026-12-01T10:00:00Z", "to": "2026-12-01T11:00:00Z"}
    basic = steps["omitted"]["body"]
    assert "time_range" not in basic and len(basic["panels"]) == 1
    for name in ("saved", "omitted", "restored"):
        expect = name != "omitted"
        assert steps[name]["body"] == (dict(basic, time_range=window) if expect else basic)
        live = steps[name+"-get"]["result"]
        assert not live.get("warnings") and live["id"] == "order-check"
        assert len(live["data"]["panels"]) == 1
        assert ("time_range" in live["data"]) == expect
        assert live["data"].get("time_range") == (window if expect else None)
        obj = steps[name+"-export"]["result"]
        assert obj["type"] == "dashboard" and obj["id"] == live["id"]
        attrs = obj["attributes"]
        assert attrs["timeRestore"] is expect
        assert attrs.get("timeFrom") == (window["from"] if expect else None)
        assert attrs.get("timeTo") == (window["to"] if expect else None)
    for key, bounds, ids in [("inside", (window["from"], window["to"]), ["receipt"]),
                             ("outside", (window["to"], "2026-12-01T12:00:00Z"), [])]:
        assert steps[key]["body"]["query"]["range"]["timestamp"] == dict(zip(("gte", "lt"), bounds))
        res = steps[key]["result"]
        assert not res["timed_out"] and not res["_shards"]["failed"]
        assert res["hits"]["total"] == {"value": len(ids), "relation": "eq"}
        assert [v["_id"] for v in res["hits"]["hits"]] == ids
    print(n, "timeRestore true/false/true, direct hits 1/0")
assert inputs[0] == inputs[1]
