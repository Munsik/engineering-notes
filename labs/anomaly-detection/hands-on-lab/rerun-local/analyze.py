"""Judge PLAN.md expectations for results/run1 and run2. Writes results/summary.json."""

import json
from pathlib import Path

R = Path(__file__).resolve().parent / "results"
H = 1800100800000  # 2027-01-16T12:00Z
TOP3 = [(99.62449295210544, 1, H), (98.80882399074758, 0, H), (97.24162, 2, 1799150400000)]


def load(run, name):
    return json.loads((R / run / (name + ".json")).read_text())


def judge(run):
    c = {}
    a0 = load(run, "a0-input")
    c["A0 sample matches 12-18 (span, 3/1001/448, 14074)"] = a0["ok"]
    c["A0 install-day offset ms"] = -a0["delta_ms"]
    c["A2 aligned to 12-18 min/max"] = a0["aligned_ok"]
    e1 = load(run, "e1-replay")
    c["1 processed 14074 and 1461 buckets (3 jobs)"] = all(
        r["stats"]["data_counts"]["processed_record_count"] == 14074 and r["stats"]["data_counts"]["bucket_count"] == 1461
        for r in e1.values())
    adv = e1["advanced"]
    top = [(x["record_score"], x["detector_index"], x["timestamp"]) for x in adv["records"][:5]]
    c["2 advanced 118 records"] = adv["count"] == 118 == len(adv["records"])
    c["2 top-3 within 0.005"] = [all((abs(t[0] - e[0]) <= 0.005, t[1:] == e[1:])) for t, e in zip(top, TOP3)]
    c["2 top-5 observed"] = top
    pop, low = e1["population"], e1["low"]
    c["3 population top 99.62 same bucket, 101 records"] = abs(pop["records"][0]["record_score"] - 99.62449) < 0.005 and \
        pop["records"][0]["timestamp"] == H and pop["count"] == 101
    c["3 low top 95.21 @1799150400000, 5 records"] = abs(low["records"][0]["record_score"] - 95.20772) < 0.005 and \
        low["records"][0]["timestamp"] == 1799150400000 and low["count"] == 5
    c["4 forecasts 672/168/400"] = (adv["forecast"].get("count"), low["forecast"].get("count"), pop["forecast"]["status"]) == (672, 168, 400) \
        and "Forecast is not supported for population analysis" in json.dumps(pop["forecast"]["response"])
    c["5 record_score>=80 count"] = adv["count_80"]
    c["6 snapshots, before/after revert, after reset"] = [adv["snapshots"]["count"], adv["before_revert"], adv["after_revert"], adv["after_reset"]]
    c["6 snapshot latest_record_time_stamp"] = adv["snapshots"]["model_snapshots"][0]["latest_record_time_stamp"]
    c["6 reset leaves 0 (3 jobs)"] = all(r["after_reset"] == 0 for r in e1.values())
    c["model_bytes (advanced, low, population)"] = [r["stats"]["model_size_stats"]["model_bytes"] for r in e1.values()]
    e2 = load(run, "e2-lab2")
    c["7 lab2 processed 14074, memory ok"] = e2["stats"]["data_counts"]["processed_record_count"] == 14074 and \
        e2["stats"]["model_size_stats"]["memory_status"] == "ok"
    c["7 estimate"] = e2["estimate"]["model_memory_estimate"]
    e3 = load(run, "e3-results")
    c["E3 paged records == count"] = len(e3["records"]) == e3["count"]
    hr = [x for x in e3["records"] if x["timestamp"] == H]
    d1 = max((x for x in hr if x["detector_index"] == 1), key=lambda x: x["record_score"])
    d0 = [x for x in hr if x["detector_index"] == 0 and x.get("partition_field_value") == "404"][0]
    ag = e3["hour"]["aggregations"]
    ip = d1["over_field_value"]
    ipb = [b for b in ag["ips"]["buckets"] if b["key"] == ip][0]
    c["8 d1 actual = distinct URLs of that IP = 88"] = d1["causes"][0]["actual"] == [88.0] and ipb["urls"]["value"] == 88
    c["8 d0 actual = 404 count = 101"] = d0["actual"] == [101.0] and ag["e404"]["doc_count"] == 101
    c["9 scores >= 95"] = d1["record_score"] >= 95 and d0["record_score"] >= 95
    c["9 typicals (d1, d0)"] = [d1["causes"][0]["typical"][0], d0["typical"][0]]
    infl = e3["influencers"]["influencers"][:2]
    c["9 top influencers"] = [(i["influencer_field_value"], round(i["influencer_score"], 2), i["timestamp"] == H) for i in infl]
    c["9 no detector 2 record in that bucket"] = all(x["detector_index"] != 2 for x in hr)
    c["9 hour total vs hourly median"] = [e3["hour"]["hits"]["total"]["value"], e3["hourly_median"]]
    c["9 404s by IP in that hour"] = [(b["key"], b["doc_count"]) for b in ag["e404"]["ips"]["buckets"]]
    e4 = load(run, "e4-sample-jobs")
    jobs = {j["job_id"]: j for j in e4["jobs"]["jobs"]}
    c["10 module setup 200, 3 jobs"] = e4["setup"]["status"] == 200 and len(jobs) == 3
    c["10 only low_request_rate has summary_count_field_name"] = {
        k: v["analysis_config"].get("summary_count_field_name") for k, v in jobs.items()}
    c["10 processed"] = {k: v["data_counts"]["processed_record_count"] for k, v in e4["stats"].items()}
    o = [e4["overall"][str(n)]["count"] for n in (1, 2, 3)]
    c["11 overall buckets >=50 for top_n 1,2,3"] = o
    c["11 non-increasing"] = o[0] >= o[1] >= o[2]
    f = e4["forecast"]
    c["12 low_request_rate 168, url_scanning 400"] = f["low_request_rate"].get("count") == 168 and f["url_scanning"]["status"] == 400
    bd = adv["forecast"]["breakdown"]["d"]["buckets"]
    c["13 advanced forecast by detector/partition"] = {b["key"]: {p["key"]: p["doc_count"] for p in b["p"]["buckets"]} for b in bd}
    return c


out = {r: judge(r) for r in ("run1", "run2")}
(R / "summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
for k, v in out.items():
    print(k)
    for x, y in v.items():
        print("  ", x, y)
