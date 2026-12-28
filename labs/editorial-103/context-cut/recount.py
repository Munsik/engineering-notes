"""Anomaly detection 08. Regroup archived records, without starting new jobs."""
import json
from pathlib import Path

previous = None
for n in (1, 2):
    data = json.loads(Path(f"labs/editorial-103/rank-and-calendar/run{n}.json").read_text())
    signal = data["input"]["signal"]
    assert signal == [{"ts":1767225600000+i*3600000,"v":{144:150,160:100}.get(i,20+i%3)} for i in range(168)]
    results = {}
    for method, path, body, tag, status, response in data["calls"]:
        if not path.endswith("/results/records"):
            continue
        assert method == "POST" and status == 200 and tag not in results
        assert body == {"exclude_interim":True,"page":{"size":500}}
        rows = response["records"]
        assert response["count"] == len(rows) and all(r["is_interim"] is False for r in rows)
        results[tag] = sorted(((r["timestamp"]-signal[0]["ts"])/3600000,r["record_score"]) for r in rows)
        print(n,tag,[h for h,s in results[tag]],[h for h,s in results[tag] if s>=50])
    assert set(results) == {"reference","custom","schedule","restored"}
    assert {k: [h for h, s in rows] for k, rows in results.items()} == {
        "reference": [144,145,146,160], "restored": [144,145,146,160],
        "custom": [145,146,160], "schedule": [160,161,162]}
    for k, rows in results.items():
        assert [h for h, s in rows if s >= 50] == ([144,160] if k in ("reference","restored") else [160])
    if previous is not None:
        print("Same hours and scores:", previous == results)
    previous = results
