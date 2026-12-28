"""Run from the repository root, with an empty scratch directory for each child."""
import hashlib
import json
import math
import platform
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

labs = Path("labs").resolve()
ua = labs / "detection/universal-alerting"
metrics = labs / "search/context-metrics"
inputs = {}


def read(path):
    raw = path.read_bytes()
    inputs[str(path.relative_to(labs.parent))] = hashlib.sha256(raw).hexdigest()
    return raw


clock = """
import datetime, runpy, sys
class Fixed(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, 14, 7, 6, tzinfo=tz)
datetime.datetime = Fixed
source = sys.argv.pop(1)
runpy.run_path(source)
"""


def generate(folder):
    read(ua / "gen.py")
    subprocess.run([sys.executable, "-IB", "-c", clock, str(ua / "gen.py"), "data.console"],
                   cwd=folder, check=True, capture_output=True)
    data = (folder / "data.console").read_bytes()
    docs = [json.loads(line) for line in data.splitlines() if line.startswith(b'{"@timestamp"')]
    counts = Counter(d["service.name"] for d in docs)
    keys = {(d["service.name"], d["@timestamp"]) for d in docs}
    assert len(keys) == len(docs) == 642
    assert counts == {"checkout": 270, "payment": 270, "inventory": 102}
    assert ("inventory", "2026-12-14T07:19:50.000Z") in keys
    assert max(t for s, t in keys if s == "inventory") < "2026-12-14T07:20:00.000Z"
    past = json.loads(read(ua / "results/ech-9.6.0.json"))["_env"]["data"]
    return dict(counts=counts, sha256=hashlib.sha256(data).hexdigest(), archive=past)


def receipts():
    archive = json.loads(read(labs / "controlled/results/events.json"))
    events = Counter()
    for entry in archive[".rule-events"]:
        e = entry["data"]
        if "alert" in e:
            events[e["rule"]["id"], e["group_hash"], e["alert"]["id"],
                   e["alert"]["status"], e["@timestamp"][:23]] += 1
    keys = []
    for item in archive["notes-96-ua-notify"]:
        a, = item["data"]["payload"]["alerts"]
        keys.append((a["rule_id"], a["group_hash"], a["alert_id"],
                     a["alert_status"], a["last_event_timestamp"][:23]))
    assert len(set(keys)) == len(keys) == 12 and all(events[k] == 1 for k in keys)
    per_pair = sorted(Counter(k[:2] for k in keys).values())
    assert per_pair == [2, 2, 4, 4]
    small = len({(k[1], k[3]) for k in keys})
    large = len({(k[0], k[1], k[3]) for k in keys})
    assert (small, large) == (8, 12)
    fired = [(v["data"]["rule_id"], v["data"]["group_hash"],
              v["data"]["last_series_event_timestamp"][:23])
             for v in archive[".alert-actions"] if v["data"]["action_type"] == "fire"]
    expected = {k for k in events if (k[0], k[1], k[-1]) in fired}
    assert len(fired) == len(expected) == 12 and expected == set(keys)
    missing = [len(expected - set(keys[:i] + keys[i+1:])) for i in range(12)]
    assert missing == [1] * 12
    return dict(receipts=len(keys), group_status=small, with_rule=large,
                per_rule_group=per_pair, unknown_after_mask=missing)


def score(folder):
    corpus = json.loads(read(metrics.parent / "retrieval-layer/corpus.json"))
    relevant = corpus["queries"][22]["relevant"]
    grades = {s["doc_id"] + "#" + str(s["section"]): 0 for s in corpus["sections"]}
    grades.update(dict.fromkeys(relevant, 1))
    saved = [json.loads(read(metrics / f"run{i}.json")) for i in (1, 2)]
    assert saved[0] == saved[1]
    order = saved[0]["rankings"]["s23"][2]
    assert len(grades) == 65 and len(relevant) == 2
    assert [i for i, k in enumerate(order[:3], 1) if grades[k]] == [3]
    spec = json.loads(read(metrics / "sample.json"))
    assert (spec["k"], spec["threshold"]) == (3, 2)
    spec["queries"] = [dict(id="s23", grades=grades, order=order)]
    read(metrics / "replay.mjs")
    read(labs.parent / "public/labs/context-metrics/score.mjs")
    results = {}
    for threshold in (2, 1):
        spec["threshold"] = threshold
        (folder / "input.json").write_text(json.dumps(spec))
        p = subprocess.run(["node", str(metrics / "replay.mjs"), "input.json"],
                           cwd=folder, text=True, capture_output=True)
        if threshold == 2:
            assert p.returncode == 1 and "No positive labels" in p.stderr
            result = next(s for s in p.stderr.splitlines() if "Error: No positive labels" in s)
        else:
            assert p.returncode == 0
            result = json.loads(p.stdout)
            assert result["averages"]["recall"] == 0.5
            ideal = 1 + 1 / math.log2(3)
            assert result["averages"]["ndcg"] == round(0.5 / ideal, 6)
        results[str(threshold)] = dict(exit=p.returncode, output=result)
    return dict(order=order, positives=relevant, thresholds=results)


with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    print(json.dumps(dict(python=platform.python_version(),
                          node=subprocess.check_output(["node", "-v"], text=True).strip(),
                          generator=generate(folder), archived_join=receipts(),
                          scorer=score(folder), inputs=inputs), indent=2, ensure_ascii=False))
