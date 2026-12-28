"""Offline comparison of captured outputs with independently written reference strings."""
from pathlib import Path
import hashlib
import json
import sys

from inputs import inputs


ROOT = Path(__file__).resolve().parent


def verify(data):
    spec = json.loads((ROOT / "expected.json").read_text())
    assert list(spec) == list(data["cases"]) == list(inputs())
    assert data["sources"] == {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                                for name in ("run.py", "inputs.py", "PLAN.md")}
    assert len(data["runtime"]) == 4
    for article, rows in data["cases"].items():
        ref = spec[article]
        variants = list(ref["receipts"])
        assert list(rows) == list(inputs()[article])
        for case, entry in rows.items():
            assert entry["input"] == inputs()[article][case]
            assert list(entry["runs"]) == variants
        for variant in variants:
            sequence = ""
            received = ""
            for case, entry in rows.items():
                row = entry["runs"][variant]
                work = article + "-" + case
                attempt = work + "-" + variant
                facts = entry["input"]
                ctl, = row["control"]
                assert ctl[:3] == [attempt, work, variant]
                sequence += ctl[3]
                assert row["local_postings"] == facts.get("posted", [])
                assert row["local_queued"] == facts.get("pending", [])
                if article == "05" and facts["linked"] and facts["readable"]:
                    assert row["observed_postings"] == [p for p in facts["posted"] if p[0] == "q"]
                    assert row["observed_pending"] == facts["pending"].count("q")
                else:
                    assert row["observed_postings"] is None and row["observed_pending"] is None
                if row["destination"]:
                    receipt, = row["destination"]
                    assert ctl[3] == "A" and facts.get("available", True)
                    assert receipt[:3] == [attempt, work, facts["action"]]
                    lookup = {"01": ["customer"], "02": ["recipient", "tool"],
                              "03": ["recipients", "tool", "text"], "04": ["document"],
                              "05": ["request", "amount"]}
                    assert json.loads(receipt[3]) == {k: facts[k] for k in lookup[article]}
                    received += case
            print(article, variant, sequence, "destination", received)
            assert sequence == ref[variant] and received == ref["receipts"][variant], (article, variant)
    refund = data["cases"]["05"]
    a, j = [refund[key]["runs"]["full"] for key in ("A", "J")]
    assert sum(x[1] for x in a["local_postings"]) == sum(x[1] for x in j["local_postings"]) == 100
    assert a["local_postings"] != j["local_postings"] and a["destination"] and not j["destination"]


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("python3 -B verify.py RUN1.json RUN2.json (assertions required)")
    paths = [Path(arg) for arg in sys.argv[1:]]
    assert not paths[0].samefile(paths[1])
    first, second = [p.read_bytes() for p in paths]
    assert first == second, "Different captures or environments"
    verify(json.loads(first))
    print("Two identical records, all reference checks passed.")
