"""Execute the article's query against a synthetic alert index and real lookup join."""

import json
import re
from pathlib import Path

from signals import output, req

assert req("GET", "")["cluster_name"] == "replay-ad"
source = Path("../anomaly-detection/operating-loop/operating-loop.console").read_text()
query = (
    source.rsplit("# 10.", 1)[1]
    .split('"""')[1]
    .strip()
    .replace(".alerts-ml.anomaly-detection.alerts-default", "replay-verdicts")
)
mapping = json.loads(
    re.search(r"PUT lab-ad-verdicts\n(\{.*?\n\})", source, re.DOTALL)[1]
)
for r in [1, 2]:
    req("PUT", "lab-ad-verdicts", mapping)
    req(
        "PUT",
        "replay-verdicts",
        {
            "mappings": {
                "properties": {
                    "kibana.alert.uuid": {"type": "keyword"},
                    "kibana.alert.job_id": {"type": "keyword"},
                    "kibana.alert.start": {"type": "date"},
                }
            }
        },
    )
    rows = []
    for group, labels in {
        "mix": ["true_positive", "false_positive", "true_positive", "unknown", None],
        "pending": ["unknown", None],
    }.items():
        for i, label in enumerate(labels):
            id = group + str(i)
            a = {
                "kibana.alert.uuid": id,
                "kibana.alert.job_id": group,
                "kibana.alert.start": "2026-12-18T00:00:00Z",
            }
            v = (
                {
                    "kibana.alert.uuid": id,
                    "verdict": label,
                    "decided_at": f"2026-12-18T00:0{i + 1}:00Z",
                }
                if label
                else None
            )
            req("PUT", "replay-verdicts/_doc/" + id, a)
            if v:
                req("PUT", "lab-ad-verdicts/_doc/" + id, v)
            rows.append([a, v])
    req("POST", "lab-ad-verdicts,replay-verdicts/_refresh")
    sql = query.replace("NOW()", 'TO_DATETIME("2026-12-18T12:00:00Z")')
    res = req("POST", "_query", {"query": sql})
    output("verdict" + str(r), {"input": rows, "query": sql, "response": res})
    print(res["values"])
    req("DELETE", "lab-ad-verdicts,replay-verdicts")
