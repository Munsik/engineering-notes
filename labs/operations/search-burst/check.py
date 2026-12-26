"""Verify fresh results and independently recompute archived metrics offline."""
import ast
import json
import math
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("Assertions required")
here = Path(__file__).resolve().parent
archive = here.parents[1] / "ops-checks"
query = ast.literal_eval(next(stmt.value for stmt in ast.parse((archive / "load.py").read_text()).body
                              if isinstance(stmt, ast.Assign) and stmt.targets[0].id == "query"))
routes = [line[4:] for line in (here.parent / "slow-cluster.console").read_text().splitlines()
          if line.startswith("GET ")]


def aggregate():
    total = 0
    for x in range(30000):
        for j in range(200):
            x = (x * 31 + j) % 1000003
        total += x
    return total


expected = aggregate()


def verify(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    req = {r["step"]: r for r in rows}
    assert len(rows) == len(req) == 54
    data = {k: v["result"] for k, v in req.items()}
    assert data["version"]["version"]["number"] == "9.6.0"
    assert data["license"]["license"]["type"] == "basic" and data["count"]["count"] == 30000
    assert all(r["status"] == 200 for r in rows if not r["step"].startswith("burst_"))
    assert [req[f"inspect{i}"]["route"] for i in range(8)] == routes
    node, = data["inspect6"]["nodes"]
    cfg = data["inspect6"]["nodes"][node]
    assert cfg["os"]["allocated_processors"] == 2
    assert cfg["thread_pool"]["search"]["size"] == 1 and cfg["thread_pool"]["search"]["queue_size"] == 4
    assert data["profile"]["profile"]["shards"] and req["profile"]["body"] == dict(query, profile=True)

    def pool(step):
        return data[step]["nodes"][node]["thread_pool"]["search"]

    for phase in ("serial", "burst", "serial_again"):
        start, end = pool(phase+"_start"), pool(phase+"_end")
        failures = []
        times = []
        for i in range(10):
            r = req[f"{phase}_{i}"]
            assert r["body"] == query and r["route"] == "load/_search?request_cache=false"
            assert r["status"] in (200, 429)
            if r["status"] == 429:
                err = r["result"]["error"]
                assert "es_rejected_execution_exception" in json.dumps(err)
                failures.append(err["phase"])
            else:
                times.append(r["seconds"])
        delta = end["rejected"] - start["rejected"]
        assert delta == len(failures)
        print(path.name, phase, "queue", start["queue"], end["queue"], "429", failures,
              "rejected", start["rejected"], end["rejected"], "successful max ms", max(times)*1000)
    for r in rows:
        if r["route"].startswith("load/_search") and r["status"] == 200:
            res = r["result"]
            assert not res["timed_out"] and not res["_shards"]["failed"]
            assert res["aggregations"]["hash"]["value"] == expected
    return node, [(r["method"], r["route"], r["body"]) for r in rows]


def historical():
    trials = json.loads((archive / "results/load.json").read_text())
    assert [r["workers"] for r in trials] == [1, 10, 1, 10]
    for trial in trials:
        raw, a, b = trial["raw"], trial["before"], trial["after"]
        assert all(row[1] in (200, 429) for row in raw)
        good = sorted(row[2] for row in raw if row[1] == 200)
        p95 = good[math.ceil(len(good)*0.95)-1]
        bad = len(raw) - len(good)
        assert bad == b["pool"]["rejected"] - a["pool"]["rejected"]
        cpu = (b["cpu_ms"] - a["cpu_ms"]) / (10 * trial["seconds"])
        gc = sum(b["gc"][k][1]-v[1] for k, v in a["gc"].items())
        print("archive", trial["workers"], bad, len(raw), round(100*bad/len(raw), 2),
              len(good), p95, round(cpu, 2), gc, max(x[1]["queue"] for x in trial["polls"]))


historical()
print("expected aggregation", expected)
root = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "raw"
a, x = verify(root / "run1.jsonl")
b, y = verify(root / "run2.jsonl")
assert a != b and x == y


def settings(path):
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    data = {r["step"]: r["result"] for r in rows}
    assert len(data) == len(rows) == 19
    assert all(r["status"] == (201 if r["step"] == "write" else 200) for r in rows)
    assert data["license"]["license"]["type"] == "basic" and data["version"]["version"]["number"] == "9.6.0"
    assert data["initial_cluster"] == data["cleared_cluster"]
    assert data["initial_index"] == data["cleared_index"]
    initial = data["initial_cluster"]["defaults"]
    log = initial["elasticsearch"]["querylog"]
    assert log["enabled"] == "false" and log["threshold"] == "-1"
    watch = initial["search"]["task_watchdog"]
    assert watch["enabled"] == "false" and watch["coordinator_threshold"] == watch["data_node_threshold"] == "3s"
    current = data["enabled_cluster"]["persistent"]
    assert current["elasticsearch"]["querylog"] == {"enabled": "true", "threshold": "2s"}
    assert current["search"]["task_watchdog"]["enabled"] == "true"
    for stage in ("initial", "enabled", "cleared"):
        explicit = stage == "enabled"
        config = data[stage+"_index"]["load"]["settings" if explicit else "defaults"]
        assert config["index"]["search"]["slowlog"]["threshold"]["query"]["warn"] == ("5s" if explicit else "-1")
        result = data[stage+"_search"]
        assert result["hits"]["total"] == {"value": 1, "relation": "eq"}
        assert not result["timed_out"] and not result["_shards"]["failed"]
    print(path.name, "querylog threshold", log["threshold"], "-> 2s -> -1")
    return [(r["method"], r["route"], r["body"]) for r in rows]


config_root = Path(sys.argv[2]) if len(sys.argv) > 2 else here / "settings"
assert settings(config_root / "run1.jsonl") == settings(config_root / "run2.jsonl")
