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

# Diagnostic counts, a filter result, an alert and delivery have different units.
if not __debug__:
    raise RuntimeError("Keep assertions enabled")
capture = json.loads((root / "ech-9.6.0.json").read_text())
dashboard = capture["dashboard"]
normal = capture["normal_runs_3_days"]
chats = normal["tokens"]["chat_spans"]
assert normal["chat haiku 4.5"] + normal["chat gemini 3.1 flash-lite"] == chats == 462
assert dashboard["llm_requests"] - chats == 25
assert (dashboard["tool_spans"], dashboard["tool_errors"]) == (186, 2)
assert f'{1 - dashboard["tool_errors"] / dashboard["tool_spans"]:.1%}' == "98.9%"
tests = capture["error_tests"]
args = [tests[f"string for integer #{i}"] for i in (1, 2)]
assert [a["tool_span"] for a in args] == ["none", "none"]
assert [a["tokens"] for a in args] == [48859, 117721]
assert [a["tokens"] > 100000 for a in args] == [False, True]
assert max(a["tokens"] for a in args) == normal["per_conversation"]["max_total"] < 256000
assert "execute_tool Error" in tests["missing index x2"]["tool_span"]

configs = [json.loads(line) for line in (root.parent / "rules.console").read_text().splitlines()
           if line.startswith('{"rule_type_id"')]
assert len(configs) == 2
for cfg, clause in zip(configs, ("failures > 0", "total_tokens > 100000")):
    params = cfg["params"]
    assert params["esqlQuery"]["esql"].endswith("WHERE " + clause)
    assert cfg["actions"] == [] and cfg["schedule"]["interval"] == "1m"
    assert (params["groupBy"], params["timeWindowSize"], params["timeWindowUnit"]) == ("row", 1, "h")
for language in ("", "en"):
    article = root.parents[3] / "src/content/docs" / language / "search/11-agent-traces.md"
    text = article.read_text()
    for value in ("failures > 5", "failures > 0", "total_tokens > 100000", "llm_errors > 0",
                  "48,859", "117,721", "98.9%", "186", "462", "487"):
        assert value in text, (article, value)
print("Checked the saved rules, dashboard arithmetic and two localized threshold discussions")
