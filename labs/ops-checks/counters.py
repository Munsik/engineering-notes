import json
import time
from pathlib import Path

import requests
from lab import api, es, pw

from cluster import save

fields = ["duplicates", "toomany", "dropped", "acked"]
base = "beat.stats.libbeat.output.events."
query = next(
    block.split("```")[0].strip()
    for block in Path("../../src/content/docs/ingest/06-flow-dashboard.md")
    .read_text()
    .split("```sql")
    if block.strip().startswith("TS metrics-elastic_agent.")
    and "dup_pct" in block.split("```")[0]
)


def execute(q):
    r = requests.post(
        es + "/_query", auth=("elastic", pw), json={"query": q}, timeout=40
    )
    data = r.json()
    return {
        k: v
        for k, v in data.items()
        if k in ["columns", "values", "is_partial", "took", "status", "error"]
    }


def trial(i):
    names = [
        "metrics-elastic_agent." + k + "-ops" + str(i)
        for k in ("filebeat", "elastic_agent")
    ]
    mapping = {
        f: {"type": "keyword", "time_series_dimension": True}
        for f in ["agent.name", "component.id"]
    }
    mapping.update(
        {base + f: {"type": "long", "time_series_metric": "counter"} for f in fields}
    )
    api(
        "_index_template/counter" + str(i),
        {
            "index_patterns": names,
            "priority": 720,
            "data_stream": {},
            "template": {
                "settings": {
                    "index.mode": "time_series",
                    "number_of_replicas": 0,
                    "index.routing_path": ["agent.name", "component.id"],
                },
                "mappings": {"properties": mapping},
            },
        },
        "PUT",
    )
    for n in names:
        api("_data_stream/" + n, method="PUT")
    start = int(time.time() - 180) * 1000
    cases = {
        "clean": [0, 0, 0, 100],
        "mixed": [3, 2, 1, 100],
        "retry": [0, 4, 0, 0],
        "monitoring-x": [10, 0, 0, 100],
        "elasticsearch-x": [10, 0, 0, 100],
    }
    bulk = []
    for j, (key, delta) in enumerate(cases.items()):
        for tick in range(3):
            doc = {
                "agent.name": "agent" + str(i),
                "component.id": key,
                "@timestamp": start + tick * 60000,
                **{base + f: 10 + v * tick // 2 for f, v in zip(fields, delta)},
            }
            bulk.extend([{"create": {"_index": names[j % 2]}}, doc])
    r = requests.post(
        es + "/_bulk?refresh=true",
        auth=("elastic", pw),
        data="".join(json.dumps(x) + "\n" for x in bulk),
        headers={"Content-Type": "application/x-ndjson"},
    )
    assert not r.json()["errors"], r.text[:570]
    result = execute(query)
    fixed = execute(
        query.replace(
            "ROUND(dup * 100.0 / acked, 1)",
            "CASE(acked > 0, ROUND(dup * 100.0 / acked, 1), null)",
        )
    )
    print(i, str(result)[:480], str(fixed)[:480])
    save(
        "counter" + str(i),
        {
            "start": start,
            "deltas": cases,
            "query": query,
            "original": result,
            "guarded": fixed,
        },
    )
    for n in names:
        api("_data_stream/" + n, method="DELETE")
    api("_index_template/counter" + str(i), method="DELETE")


if __name__ == "__main__":
    for i in [1, 2]:
        trial(i)
