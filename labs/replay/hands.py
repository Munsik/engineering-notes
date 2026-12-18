"""Replay Kibana's public sample on a private Stack, keeping one sample install fixed."""

import json
import re
import time
from pathlib import Path

import requests
from kibana import kb
from lab import api, es, pw, save

idx = "kibana_sample_data_logs"
if requests.head(es + "/" + idx, auth=("elastic", pw)).status_code == 404:
    a = requests.post(
        kb + "/api/sample_data/logs",
        auth=("elastic", pw),
        headers={"kbn-xsrf": "lab", "x-elastic-internal-origin": "Kibana"},
        timeout=180,
    )
    a.raise_for_status()
lab = Path("../anomaly-detection/hands-on-lab.console").read_text()


def config(tag):
    return json.loads(re.search(tag + r"\n(\{.*?\n\})", lab, re.DOTALL)[1])


root = api(idx + "/_search", config("GET kibana_sample_data_logs/_search"))
source = root["aggregations"]
print(source)
for r in [1, 2]:
    data = {"input": source, "jobs": {}}
    for kind in ["advanced", "low", "population"]:
        name = "play-" + kind + "-" + str(r)
        job = "_ml/anomaly_detectors/" + name
        feed = "_ml/datafeeds/" + name
        cfg = config("PUT _ml/anomaly_detectors/lab-weblogs-advanced")
        cfg["results_index_name"] = name
        if kind != "advanced":
            cfg["analysis_config"]["detectors"] = [
                cfg["analysis_config"]["detectors"][2 if kind == "low" else 1]
            ]
        inputs = config("PUT _ml/datafeeds/datafeed-lab-weblogs-advanced")
        inputs["job_id"] = name
        api(job, cfg, "PUT")
        api(feed, inputs, "PUT")
        api(job + "/_open", method="POST")
        api(
            feed + "/_start",
            {
                "start": str(int(source["min_t"]["value"]) - 1),
                "end": str(int(source["max_t"]["value"]) + 3600000),
            },
        )
        for _ in range(120):
            stat = api(
                job
                + "/_stats?filter_path=jobs.state,jobs.model_size_stats.model_bytes,jobs.data_counts.processed_record_count,jobs.data_counts.bucket_count"
            )["jobs"][0]
            if stat["state"] == "closed":
                break
            time.sleep(0.4)
        assert (
            stat["state"] == "closed"
            and stat["data_counts"]["processed_record_count"] > 0
        )
        row = {"config": cfg, "stats": stat, "feed": inputs}
        data["jobs"][kind] = row
        row["top"] = api(
            job
            + "/results/records?filter_path=count,records.timestamp,records.record_score,records.detector_index",
            {"sort": "record_score", "desc": True, "page": {"size": 5}},
        )
        path = job + "/model_snapshots"
        row["snapshots"] = api(
            path
            + "?filter_path=count,model_snapshots.snapshot_id,model_snapshots.timestamp"
        )
        api(job + "/_open", method="POST")
        try:
            fc = api(job + "/_forecast", {"duration": "7d"})
            for _ in range(45):
                time.sleep(0.5)
                status = api(job + "/_stats?filter_path=jobs.forecasts_stats")["jobs"][
                    0
                ]
                if status.get("forecasts_stats", {}).get("status", {}).get("finished"):
                    break
            row["forecast"] = status
            row["predictions"] = api(
                ".ml-anomalies-*/_count",
                {
                    "query": {
                        "bool": {
                            "filter": [
                                {"term": {"forecast_id": fc["forecast_id"]}},
                                {"term": {"result_type": "model_forecast"}},
                            ]
                        }
                    }
                },
            )
        except ValueError as e:
            row["forecast_error"] = e.args
        api(job + "/_close", method="POST")
        if kind == "advanced" and row["snapshots"]["count"]:
            snap = row["snapshots"]["model_snapshots"][0]["snapshot_id"]
            row["revert"] = api(
                path
                + "/"
                + snap
                + "/_revert?filter_path=model.snapshot_id,model.job_id",
                {"delete_intervening_results": True},
            )
        row["reset"] = api(job + "/_reset", method="POST")
        row["after"] = api(
            job + "/results/records?filter_path=count", {"page": {"size": 0}}
        )
        save(f"results/web{r}.json", data)
        print(
            name, stat, row.get("forecast_error", row.get("predictions")), row["after"]
        )
        api(job, method="DELETE")
