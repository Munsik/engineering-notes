"""Recount archived synthetic responses from the repository root. No network."""
import base64
from collections import Counter
import json
from pathlib import Path
import zlib


def data(path):
    return json.loads(Path("labs", path).read_bytes())


if not __debug__:
    raise RuntimeError("Assertions are required")

counts = data("repeat-96/ech-sequence.json")
ml = data("repeat-96/ech-ml.json")
for run in (1, 2):
    for rate, distinct, extra in ((500, 4000, (0, 130)), (8000, (38520, 50063)[run-1], (1600, 1600))):
        r = data(f"replay/results/udp-{run}-stop-{rate}.json")
        ids = Counter(json.loads(zlib.decompress(base64.b64decode(r["ids"]))))
        n = r["sent"]["n"]
        sample = r["samples"][-1][-1]
        assert n == rate * 8 and not r["sent"]["errors"]
        assert ids.keys() <= set(range(n)) and len(ids) == distinct
        assert sum(ids.values()) == r["stored"] == distinct + extra[run-1]
        if rate == 500:
            assert {i for i in ids if ids[i] > 1} == (set(range(1950, 2080)) if run == 2 else set())
        ack = sample["out"]["acked"]
        assert ack == sample["in"]["received_events_total"]
        print(run, rate, n, ack, len(ids), r["stored"], 100 * len(ids) / n)

    path = Path(f"labs/data/storage-footprint/results/9.6.0/raw_run{run}.jsonl")
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    base = {r["config"]: r["store_after_fm"] / r["docs"] for r in rows if r["dataset"] == "base"}
    for current in ("std", "std-bc"):
        needed = 2 * base["logsdb"] / base[current]
        assert (needed <= 1) == (current == "std")
        print(run, current, round(100 * needed, 4))

    for i, missing in enumerate(({1, 10}, {5, 9})):
        sent = set(range(1, 11))
        observed = sorted(sent - missing) + [4, 4]
        expected = [len(set(observed)), len(observed), 1, len(missing), 2]
        response = counts[10 * (run - 1) + 5 + 2 * i]
        assert not response.get("is_partial") and response["values"] == [expected]
        print(run, sorted(missing), expected)

    records = ml[run-1][1]["records"]
    assert len(records) == 12
    for threshold, expected in ((75, [3, 3]), (90, [3, 2]), (92, [0, 2])):
        totals = [sum(r[field] >= threshold for r in records)
                  for field in ("initial_record_score", "record_score")]
        assert totals == expected
        print(run, threshold, totals)

    order = data(f"search/context-metrics/run{run}.json")["rankings"]["s23"][2][:4]
    labels = set(data("search/retrieval-layer/corpus.json")["queries"][22]["relevant"])
    assert order == [f"db-access#{i}" for i in (3, 4, 1, 2)]
    for budget in (3, 4):
        passed = labels.intersection(order[:budget])
        assert len(passed) == budget - 2 and labels <= set(order)
        print(run, "s23", budget, sorted(passed))
