"""Verify observations, not the cause of any production outage."""
import json
from pathlib import Path
import sys
from collections import Counter

here = Path(__file__).resolve().parent
raw = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "raw"
archive = here.parents[1] / "ops-checks/results/partition.json"


def spread(label, values):
    print(label, values, "range (seconds)", round(max(values)-min(values), 3))


old = json.loads(archive.read_text())
assert len(old) == 2
for row in old:
    loss = row["loss"]
    assert row["state"] == "running" and row["initial"]["single"] == row["initial"]["paired"] == 200
    assert len(loss) == 28 and all(v["paired"] == 200 for v in loss)
    assert [v["single"] for v in loss] == ["timeout"]*26 + [502, 503]
    assert all(v["status"] == "green" for v in loss[:-1])
    assert loss[-1]["status"] == "red" and loss[-1]["number_of_nodes"] == 2
    assert row["join"][-1]["status"] == "green" and row["join"][-1]["number_of_nodes"] == 3
    print("archive single", Counter(v["single"] for v in loss), "paired 28/28")
for phase in ("loss", "join"):
    spread("archive " + phase, [r[phase][-1]["seconds"] for r in old])

elapsed = {"pause": [], "kill": []}
inputs = []
for run in (1, 2):
    events = list(map(json.loads, (raw / f"run{run}.jsonl").read_text().splitlines()))
    calls = [v for v in events if "route" in v]
    inputs.append([(v["method"], v["route"], v["body"]) for v in calls])
    rows = {v["step"]: v for v in events if v["step"] != "log"}
    def response(name):
        return rows[name]["result"]
    for call in calls:
        expected = {"write_reject": 400, "write_accept": 201}.get(call["step"], 200)
        assert call["status"] == expected
        if isinstance(call["result"], dict):
            assert not call["result"].get("timed_out")
    assert response("version")["version"]["number"] == "9.6.0"
    assert response("license")["license"]["type"] == "basic"
    assert response("master") == [{"node": "lead"}]
    config = response("defaults")["defaults"]["cluster"]
    assert config["no_master_block"] == "write"
    assert config["publish"]["timeout"] == "30000ms" and config["follower_lag"]["timeout"] == "90000ms"
    assert config["fault_detection"]["follower_check"] == {
        "interval": "1000ms", "timeout": "10000ms", "retry_count": "3"}
    assert rows["write_reject"]["body"] == rows["write_accept"]["body"] == {"seq": 1, "extra": 42}
    assert response("write_reject")["error"]["type"] == "document_parsing_exception"
    assert "Limit of total fields" in str(response("write_reject"))
    assert not response("read_reject")["hits"]["hits"]
    hit, = response("read_accept")["hits"]["hits"]
    assert hit["_source"]["extra"] == 42 and hit["_ignored"] == ["extra"]
    assert response("term_accept")["hits"]["total"]["value"] == 0
    assert set(response("caps")["fields"]) == {"seq"}
    for action, state in [("pause", "paused"), ("kill", "exited")]:
        assert response(action)["number_of_nodes"] == 1
        assert response(action+"_return")["number_of_nodes"] == 2
        assert response(action+"_return")["status"] == "green"
        assert rows[action+"_time"]["state"] == state
        elapsed[action].append(rows[action+"_time"]["seconds"])
    logs = [json.loads(v["line"])["message"] for v in events if v["step"] == "log"]
    departures = [m for m in logs if m.startswith("node-left: [{peer}")]
    returns = [m for m in logs if m.startswith("node-join: [{peer}") and "removed [" in m]
    assert len(departures) == len(returns) == 2
    assert "followers check retry count exceeded [timeouts=3, failures=0]" in departures[0]
    assert "joining after restart" not in returns[0]
    assert "reason [disconnected]" in departures[1] and "joining after restart" in returns[1]
    print("new", run, "mapping 400/201, ignored extra, pause/checks, kill/disconnected")
assert inputs[0] == inputs[1]
for phase, values in elapsed.items():
    spread(phase, values)
