"""Recheck the two saved runs, including differences outside the injected events."""
import json
from contextlib import redirect_stdout
from io import StringIO

from compare import HERE, H, T, verify


def observed(run):
    data = json.loads((HERE / f"run{run}.json").read_text())
    with redirect_stdout(StringIO()):
        verify(data, run)
    ranks = []
    records = {}
    for _, _, _, tag, _, response in data["calls"]:
        if tag == "rank":
            hits = response["hits"]["hits"]
            ranks.append([(hit["_source"]["rank"], hit["_score"]) for hit in hits])
        elif tag:
            records[tag] = sorted(
                ((row["timestamp"] - T) / H, row["actual"], row["record_score"])
                for row in response["records"]
            )
    baseline = [(i, 31-i) for i in range(1, 31)]
    top = baseline[:10]
    assert ranks == [baseline, top, [(15, 66)] + top[:9], top, top]
    # The plan predicts the two injected hours only. Check neighboring records
    # against the observations separately, without treating them as predictions.
    observed_hours = {"reference": [144, 145, 146, 160], "custom": [145, 146, 160],
                      "schedule": [160, 161, 162], "restored": [144, 145, 146, 160]}
    for job, hours in observed_hours.items():
        assert [row[0] for row in records[job]] == hours
        for hour, actual, _ in records[job]:
            assert actual == [data["input"]["signal"][int(hour)]["v"]]
    assert records["reference"] == records["restored"]
    return ranks, records


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    assert observed(1) == observed(2)
    print("Same top hits, record times, actual values and final scores in both runs")
