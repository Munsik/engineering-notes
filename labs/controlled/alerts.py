"""Start two classic rules and a matched V2 pair, then replay fixed UTC slots."""

import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from lab import api, save, tmp
from notify import idx, setup
from objects import k


def capture():
    out = {}
    for name in [
        ".rule-events",
        ".alert-actions",
        "notes-96-ua-notify",
        ".kibana-event-log-*",
    ]:
        query = {"size": 1000}
        if "event-log" in name:
            query.update(
                query={
                    "bool": {
                        "filter": [
                            {
                                "terms": {
                                    "rule.name": [
                                        "notes-96 classic esql latency",
                                        "replay active one",
                                    ]
                                }
                            },
                            {
                                "terms": {
                                    "event.action": [
                                        "execute",
                                        "new-instance",
                                        "recovered-instance",
                                        "active-instance",
                                    ]
                                }
                            },
                        ]
                    }
                },
                _source=[
                    "rule.name",
                    "event.action",
                    "event.outcome",
                    "@timestamp",
                    "kibana.alerting.instance_id",
                ],
            )
        rows = api(name + "/_search?ignore_unavailable=true", query)["hits"]
        assert len(rows["hits"]) < 1000
        out[name] = [{"id": v["_id"], "data": v["_source"]} for v in rows["hits"]]
    save(tmp / "events.json", out)
    print(datetime.now(UTC), {n: len(v) for n, v in out.items()})


def iso(t):
    return datetime.fromtimestamp(t, UTC).isoformat(timespec="milliseconds")


if __name__ == "__main__":
    if "capture" in sys.argv:
        capture()
        sys.exit()
    setup()
    orig = next(Path("../detection/universal-alerting").glob("02-*")).read_text()
    control = json.loads(orig.split("\n\n")[0].split("\n", 1)[1])
    control["metadata"]["name"] = "paired zero"
    control["state_transition"] = {"pending": {"count": 0}, "recovering": {"count": 0}}
    k("alerting/v2/rules/paired-zero", control, "PUT")
    origin = 60 * (int(time.time()) // 60 + 1) + 8
    print("start", iso(origin))
    inputs = []
    for r in range(2):
        for i in range(34):
            t = origin + 360 * r + 10 * i
            time.sleep(max(0, t - time.time()))
            doc = {
                "@timestamp": iso(t),
                "service.name": "phase" + str(r + 1),
                "latency_ms": 5000 if i < 14 else 100,
            }
            sent = time.time()
            a = api(idx + "/_doc", doc)
            inputs.append(
                {"doc": doc, "sent": iso(sent), "ack": iso(time.time()), "id": a["_id"]}
            )
            save("results/inputs.json", inputs)
            if i % 3 == 2:
                capture()
    time.sleep(64)
    capture()
