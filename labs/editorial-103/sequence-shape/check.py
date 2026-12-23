"""Check document-level identity before reconciling groups."""
import json
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial


trial.DATA = [[1, 2], [[1, 2], None], [1, 1], [1, None]]


def sequence(req, run, pause=time.sleep):
    req("GET", "?filter_path=version.number")
    req("GET", "_license?filter_path=license.type,license.status")
    req("PUT", "ledger", {"settings": {"number_of_replicas": 0},
                          "mappings": {"properties": {"labels.seq": {"type": "long"}}}})
    docs = [{"batch": i, "labels": {"seq": v}} for i, values in enumerate(trial.DATA) for v in values]
    bulk = "".join('{"index":{}}\n' + json.dumps(d) + "\n" for d in docs)
    req("POST", "ledger/_bulk?refresh=true&filter_path=errors", bulk)
    for op in ("STATS n = COUNT(*) BY batch, labels.seq | SORT batch, labels.seq NULLS LAST",
               "EVAL c = MV_COUNT(labels.seq) | WHERE c IS NULL OR c != 1 | KEEP batch, c | SORT batch, c NULLS LAST"):
        req("POST", "_query?filter_path=values,is_partial", {"query": "FROM ledger | " + op})


trial.sequence = sequence


def verify(record, run):
    calls = iter(record["calls"])
    results = []

    def replay(method, path, body=None):
        m, p, b, _, code, r = next(calls)
        assert (m, p, b) == (method, path, body) and code in (200, 201)
        results.append(r)

    sequence(replay, run, lambda _: None)
    assert next(calls, None) is None and record["run"] == run
    assert results[0]["version"]["number"] == "9.6.0"
    assert record["input"] == trial.DATA and results[1]["license"]["type"] == "trial"
    assert not results[3]["errors"] and not any(x.get("is_partial") for x in results[4:6])
    groups, flagged = [r["values"] for r in results[4:6]]
    print(run, groups, flagged)
    assert groups == [[1,0,1],[1,0,2],[1,1,1],[1,1,2],[1,1,None],[2,2,1],[1,3,1],[1,3,None]]
    assert flagged == [[1,2],[1,None],[3,None]]


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("use python3 -B check.py [--capture]")
    for run in (1, 2):
        path = root / f"run{run}.json"
        if sys.argv[1:]:
            with path.open("x") as out:
                print(json.dumps(trial.capture(run), indent=2), file=out)
        verify(json.loads(path.read_text()), run)
