"""Check both stored runs against the expectations fixed in ../plan.md. Reads files only."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
# step -> (fpa docs, fpa 409 so far, fpb docs, fpb 409 so far), fixed before the first run
EXPECTED = {"1-five-events": (4, 1, 5, 0), "2-resend-e1": (4, 2, 5, 1), "3-rollover-resend-e1": (5, 2, 6, 1)}


def conflicts(log, stream):
    return sum("status: 409" in line and stream in line for line in log.splitlines())


for run in ("run1", "run2"):
    record = json.loads((HERE / run / "result.json").read_text())
    assert record["es"]["version"]["number"] == "9.6.0"
    seen = {"a": 0, "b": 0}
    for step in record["steps"]:
        log = (HERE / run / f"logstash-{step['step']}.log").read_text()
        seen["a"] += conflicts(log, "logs-lab.fpa-default")
        seen["b"] += conflicts(log, "logs-lab.fpb-default")
        state = step["state"]
        got = (state["a"]["count"], seen["a"], state["b"]["count"], seen["b"])
        assert got == EXPECTED[step["step"]], (run, step["step"], got)
        assert step["logstash"]["exit"] == 0
        events = {k: sorted(d["event"] for d in v["docs"]) for k, v in state.items()}
        if step["step"] == "1-five-events":
            assert events == {"a": ["e1", "e2", "e4", "e5"], "b": ["e1", "e2", "e3", "e4", "e5"]}
        if step["step"] == "3-rollover-resend-e1":
            for k in "ab":
                copies = [d["index"] for d in state[k]["docs"] if d["event"] == "e1"]
                assert len(copies) == 2 and len(set(copies)) == 2, copies
    modes = {i["settings"]["index.mode"] for k in "ab" for i in record["settings"][k].values()}
    assert modes == {"logsdb"}, modes
    print(run, "matches", EXPECTED, "index.mode", modes)
