import json
import time
from datetime import UTC, datetime
from pathlib import Path

from lab import api, save

from objects import k

rows = []


def run(r):
    data = json.loads(Path(f"results/kql{r}.json").read_text())
    idx = "audit-transfer-" + str(r)
    api(
        idx,
        {
            "settings": {"number_of_replicas": 0},
            "mappings": {
                "properties": {
                    "@timestamp": {"type": "date"},
                    "source_id": {"type": "keyword"},
                    **{
                        "transfer." + x: {"type": "keyword"}
                        for x in [
                            "classification",
                            "scope",
                            "result",
                            "destination_policy",
                        ]
                    },
                }
            },
        },
        "PUT",
    )
    stamp = datetime.now(UTC).isoformat()
    for key, doc in data["input"].items():
        api(
            idx + "/_doc/" + key,
            {"@timestamp": stamp, "transfer": doc, "source_id": key},
            "PUT",
        )
    api(idx + "/_refresh", method="POST")
    for i, q in enumerate(data["rows"]):
        rule = {
            "type": "query",
            "name": f"Replay {r}-{i}",
            "description": "Synthetic test, no actions",
            "index": [idx],
            "interval": "1m",
            "from": "now-15m",
            "risk_score": 21,
            "severity": "low",
            "language": "kuery",
            "query": q["query"],
            "enabled": True,
            "actions": [],
        }
        resp = k("detection_engine/rules", rule)
        rows.append(
            {"input": stamp, "rule": rule, "id": resp["id"], "expected": q["ids"]}
        )
        print("created", rule["name"])


if __name__ == "__main__":
    for r in [1, 2]:
        run(r)
    for _ in range(18):
        time.sleep(12)
        for row in rows:
            res = api(
                ".alerts-security.alerts-default/_search?ignore_unavailable=true",
                {
                    "query": {"term": {"kibana.alert.rule.uuid": row["id"]}},
                    "size": 50,
                    "_source": ["source_id", "@timestamp", "kibana.alert.ancestors"],
                },
            )
            row["hits"] = [
                {
                    "time": v["_source"]["@timestamp"],
                    "id": v["_source"].get("source_id")
                    or v["_source"]["kibana.alert.ancestors"][0]["id"],
                }
                for v in res["hits"]["hits"]
            ]
        save("results/siem.json", rows)
        print([len(row["hits"]) for row in rows])
        if all(sorted(v["id"] for v in row["hits"]) == row["expected"] for row in rows):
            break
    for row in rows:
        k("detection_engine/rules?id=" + row["id"], method="DELETE")
