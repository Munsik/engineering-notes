"""Recount the saved upgrade and Hosted responses without starting products."""
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable assertions")
labs = Path(__file__).resolve().parents[2]
results = labs / "change/upgrade-95-96/results"
encoded, numeric = ["P4AAAEAAAABAQAAA"], [1, 2, 3]
for name in ("957-state-before", "rerun/957-state", "960-state-after-start", "rerun/960-state"):
    lines = (results / (name + ".txt")).read_text().splitlines()
    [body] = [lines[i+1] for i, line in enumerate(lines) if line.startswith("### POST /notes-vec/_search?")]
    rows = json.loads(body)["hits"]["hits"]
    assert len(rows) == 2
    fields = {x["_id"]: x["fields"]["v"] for x in rows}
    assert fields == {"1": encoded if "957" in name else numeric, "2": numeric}
    print(name, fields)

# Saved response order follows repeat-96/README.md. No job IDs in record rows.
runs = json.loads((labs / "repeat-96/ech-ml.json").read_text())
assert len(runs) == 2
start = 1797444000000
for n, run in enumerate(runs, 1):
    assert len(run) == 6
    for pos, expected in [(2, {0: 94.89, 15: 25.21, 30: 13.12, 45: 5.38}),
                          (4, {15: 94.85, 30: 76.02, 45: 32.00})]:
        rows = run[pos]["records"]
        assert run[pos]["count"] == len(rows) == len(expected)
        assert all(not x["is_interim"] and x["detector_index"] == 0 for x in rows)
        scores = {(x["timestamp"] - start) / 60000: round(x["record_score"], 2) for x in rows}
        assert scores == expected
        high = sorted((x["timestamp"] - start) / 60000 for x in rows if x["record_score"] >= 75)
        assert high == ([0] if pos == 2 else [15, 30])
        print(n, pos, scores, high)
