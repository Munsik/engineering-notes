"""Render tab-separated comparison rows from both verified matrix summaries."""
import argparse
import csv
import json
import sys
from pathlib import Path


def records(folder, kind):
    for version in ("9.5.5", "9.6.0"):
        report = json.loads((folder / f"{version}-summary.json").read_text())
        if report["version"] != version or report["phase"] != "matrix":
            raise ValueError(version)
        m = report["matrix"]
        for key, pair in m["per_round"].items():
            dataset, config = key.split("-", 1)
            if len(pair) != 2:
                raise ValueError(key)
            if kind == "storage":
                change = m["drift"][key]
                delta = change["round2_vs_1_pct"]
                for i, result in enumerate(pair):
                    prior = change["old_bytes"][i]
                    old_change = change["vs_old_round_pct"][i]
                    yield dict(version=version, dataset=dataset, config=config, run=i + 1,
                               docs=result["docs"], segments_before=result["before_segments"],
                               bytes_before=result["before"], bytes_after=result["after"],
                               bytes_per_doc=result["bytes_per_doc"], old_bytes_after=prior,
                               vs_old_run_pct=old_change, run2_vs_1_pct=delta,
                               within_one_pct=max(abs(delta), *map(abs, change["vs_old_round_pct"])) <= 1)
            elif kind == "retention" and config in ("std", "std-bc"):
                for i, ratio in enumerate(m["baseline_comparison"][key.replace("-", "-vs-", 1)]):
                    yield dict(version=version, dataset=dataset, baseline=config, run=i + 1,
                               logsdb_saving_pct=ratio["saving_pct"],
                               double_logsdb_pct=ratio["double_ratio"] * 100)
            elif kind == "timing":
                queries = list(pair[0]["query_ms"])
                for metric in ["cpu_ms_1k", "docs_s", *queries]:
                    for clock in (["client", "server"] if metric in queries else ["ingest"]):
                        def measurements(row):
                            if clock == "ingest":
                                return dict(value=row[metric])
                            return row["query_ms"][metric][clock]

                        base = m["per_round"][dataset + "-std"]
                        mid = "value" if clock == "ingest" else "median"
                        diff = [measurements(a)[mid] - measurements(b)[mid] for a, b in zip(pair, base)]
                        empty = metric == "range_terms_agg" and not m["expected"][dataset]["range_docs"]
                        if empty:
                            flag = "empty"
                        elif config == "std":
                            flag = "reference"
                        elif diff[0] * diff[1] <= 0:
                            flag = "tie_or_reversal"
                        else:
                            flag = "same_sign"
                        for i, row in enumerate(pair):
                            v = measurements(row)
                            yield dict(version=version, dataset=dataset, config=config, run=i + 1,
                                       metric=metric, clock=clock, minimum=v.get("min"),
                                       value_or_median=v[mid], maximum=v.get("max"),
                                       difference_from_std=diff[i], order=flag)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["storage", "retention", "timing"])
    args = parser.parse_args()
    rows = list(records(Path(__file__).parent / "matrix", args.kind))
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
