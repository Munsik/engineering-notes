"""Compare the two ECH observations offline. This does not reconstruct lost spans."""
import json
from datetime import datetime
from pathlib import Path

root = Path(__file__).parent / "results"
saved = json.loads((root / "ech-9.6.0.json").read_text())["rules"]
observed = json.loads((root / "recheck-9.6.0.json").read_text())
assert observed["version"] == "9.6.0"
gaps = {"notes-96-tool-fail": 987, "notes-96-conv-tokens": 1001}
assert sorted(row["rule"] for row in observed["rules"]) == sorted(gaps)
for row in observed["rules"]:
    name = row["rule"]
    early = row["first_window"]
    original = saved["first_5_runs"]
    for new, old in (("runs", "execute"), ("created", "new-instance"), ("active", "active-instance")):
        assert early[new] == original[old], (name, new)
    alert, events = row["alert"], row["events"]
    prior = saved["recovery"][name]
    assert events["active"] == prior["active-instance"]
    assert events["created"] == events["recovered"] == 1
    assert alert["status"] == "recovered"
    assert alert["start"] == prior["start"] and alert["end"] == prior["recovered"]
    def utc(timestamp):
        return datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    delta = utc(events["last_seen"]) - utc(alert["end"])
    assert round(delta.total_seconds() * 1000) == gaps[name]
    print(name, events["active"], "active events,", gaps[name], "ms between end and event")
assert [row["n"] for row in observed["log_groups"]] == [1, 1, 4, 14]
assert sum(row["n"] for row in observed["log_groups"]) == 20
