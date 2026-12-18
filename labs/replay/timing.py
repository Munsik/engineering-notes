"""Compare two scheduled ML rules on fresh jobs fed the same historical spike."""

import json
import random
import re
import time
from pathlib import Path

import requests
from kibana import kb
from lab import api, pw, save

from objects import k

rules = next(Path("../anomaly-detection/alert-ingested").glob("03-*")).read_text()
base = json.loads(
    re.search(
        r"POST kbn:/api/alerting/rule/notes-96-ad-rule\n(\{.*?\n\})", rules, re.DOTALL
    )[1]
)


def run():
    end = int(time.time() // 300) * 300 - 300
    rng = random.Random(55)
    idx = "replay-spike"
    api(
        idx,
        {
            "mappings": {
                "properties": {"ts": {"type": "date"}, "latency_ms": {"type": "long"}}
            }
        },
        "PUT",
    )
    samples = [
        {
            "ts": (end - 86400 + i * 60) * 1000,
            "latency_ms": 900 if 1320 <= i < 1335 else 50 + rng.randrange(10),
        }
        for i in range(1440)
    ]
    body = "".join(f"{json.dumps(x)}\n" for s in samples for x in ({"index": {}}, s))
    from lab import es

    res = requests.post(
        es + "/" + idx + "/_bulk?refresh=true",
        data=body,
        headers={"Content-Type": "application/x-ndjson"},
        auth=("elastic", pw),
        timeout=45,
    )
    assert not res.json()["errors"]
    save("results/spike.json", samples)
    ids = []
    jobs = []
    for i in [1, 2]:
        n = "timed-" + str(i)
        j = "_ml/anomaly_detectors/" + n
        d = "_ml/datafeeds/" + n
        api(
            j,
            {
                "analysis_config": {
                    "bucket_span": "5m",
                    "detectors": [
                        {"function": "high_mean", "field_name": "latency_ms"}
                    ],
                },
                "data_description": {"time_field": "ts"},
                "analysis_limits": {"model_memory_limit": "32mb"},
            },
            "PUT",
        )
        api(d, {"job_id": n, "indices": [idx]}, "PUT")
        api(j + "/_open", method="POST")
        jobs.append(n)
    resp = requests.get(
        kb + "/internal/ml/saved_objects/initialize",
        auth=("elastic", pw),
        headers={"kbn-xsrf": "lab", "x-elastic-internal-origin": "Kibana"},
        timeout=45,
    )
    print(resp.status_code, resp.text[:125])
    for n in jobs:
        for delay in [1, 2]:
            id = n + "-" + str(delay)
            base.update(name=id, alert_delay={"active": delay})
            base["params"].update(
                jobSelection={"jobIds": [n], "groupIds": []}, severity=25
            )
            print(k("alerting/rule/" + id, base)["id"])
            ids.append(id)
    time.sleep(13)
    for n in jobs:
        api(
            "_ml/datafeeds/" + n + "/_start",
            {"start": str((end - 86400) * 1000), "end": str(end * 1000)},
        )
    for tick in range(15):
        time.sleep(14)
        out = {}
        for path, q, cols in [
            (
                ".ml-anomalies-*",
                {
                    "bool": {
                        "filter": [
                            {"terms": {"job_id": jobs}},
                            {"term": {"result_type": "bucket"}},
                            {"range": {"anomaly_score": {"gte": 25}}},
                        ]
                    }
                },
                ["job_id", "timestamp", "event.ingested", "anomaly_score"],
            ),
            (
                ".kibana-event-log-*",
                {"terms": {"rule.id": ids}},
                [
                    "rule.id",
                    "event.action",
                    "event.outcome",
                    "error.message",
                    "@timestamp",
                    "kibana.alert.rule.execution.metrics.alert_counts",
                ],
            ),
        ]:
            a = api(path + "/_search", {"size": 100, "query": q, "_source": cols})
            out[path] = [v["_source"] for v in a["hits"]["hits"]]
        save("results/timing.json", out)
        print(
            tick,
            [len(x) for x in out.values()],
            str(out[".kibana-event-log-*"][:1])[:240],
        )
    for id in ids:
        k("alerting/rule/" + id, method="DELETE")


if __name__ == "__main__":
    run()
