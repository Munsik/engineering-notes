"""Independently score the archived Search 12 lists with NIST trec_eval.
Use the binary built from usnistgov/trec_eval at 5a3423cf19024371c2ca8c666ac70d83b4a36b71.
"""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

if not __debug__:
    raise ValueError("Keep assertions enabled")
base = Path(__file__).resolve().parents[1] / "search"
inputs = json.loads((base / "retrieval-layer/corpus.json").read_text())["queries"]
assert len(inputs) == 36
summary = json.loads((base / "context-metrics/measured.json").read_text())
metrics = {"P": "precision", "recall": "recall", "map_cut": "ap", "ndcg_cut": "ndcg"}
cuts = [1, 3, 5, 10]
with TemporaryDirectory() as tmp:
    qrels = Path(tmp) / "qrels"
    run = Path(tmp) / "run"
    qrels.write_text("".join(f"s{i:02} 0 {key} 1\n" for i, q in enumerate(inputs, 1) for key in q["relevant"]))
    for n, label in enumerate(["first", "second"], 1):
        ranks = json.loads((base / f"context-metrics/run{n}.json").read_text())["rankings"]
        if n == 1:
            first = ranks
        elif summary[label] == "same rankings":
            assert first == ranks and not summary["changed"]
            label = "first"
        for m, method in enumerate(["bm25", "dense", "rrf", "rerank"]):
            # Preserve original order with strictly descending synthetic scores.
            run.write_text("".join(f"s{i:02} Q0 {key} {j} {100-j} {method}\n"
                for i in range(1, 37) for j, key in enumerate(ranks[f"s{i:02}"][m], 1)))
            cmd = [sys.argv[1], "-c", "-m", "num_q"]
            for key in metrics:
                cmd.extend(["-m", key + ".1,3,5,10"])
            raw = subprocess.check_output(cmd + [qrels, run], text=True)
            values = {key: float(v) for key, q, v in map(str.split, raw.splitlines()) if q == "all"}
            assert values["num_q"] == 36
            for k in cuts:
                for metric, key in metrics.items():
                    actual = values[f"{metric}_{k}"]
                    stored = summary[label]["summary"][method]["search"][str(k)][key]
                    assert abs(actual - stored) <= 0.000051, (method, k, key, actual, stored)
            print(n, method, "36 queries, 16 checks", "MAP@3", values["map_cut_3"])
