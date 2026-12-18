import json
import re
import time
from datetime import UTC, datetime
from pathlib import Path

from lab import api, save

from objects import k

idx = "notes-96-ua-lat"


def now():
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def setup():
    api(
        idx,
        {
            "settings": {"number_of_replicas": 0},
            "mappings": {
                "properties": {
                    "@timestamp": {"type": "date"},
                    "service.name": {"type": "keyword"},
                    "latency_ms": {"type": "long"},
                }
            },
        },
        "PUT",
    )
    path = Path("../detection/universal-alerting")
    k(
        "workflows/workflow",
        json.loads(next(path.glob("03-*")).read_text().split("\n", 1)[1]),
    )
    for method, url, body in re.findall(
        r"(PUT|POST) kbn:/api/(\S+)\n(\{.*?\n\})",
        next(path.glob("02-*")).read_text(),
        re.DOTALL,
    ):
        obj = json.loads(body)
        print(url)
        if method == "POST":
            k(url, obj)
            obj["name"] = "replay active one"
            obj["alert_delay"]["active"] = 1
            k("alerting/rule/replay-active-one", obj)
        else:
            k(url, obj, method)


def sample():
    data = {}
    for index, cols in [
        (".rule-events", ["@timestamp", "group_hash", "rule.id", "status"]),
        (".alert-actions", ["@timestamp", "action_type", "reason", "group_hash"]),
        ("notes-96-ua-notify", ["executed_at", "policy_id"]),
        (
            ".alerts-stack.alerts-default",
            [
                "@timestamp",
                "kibana.alert.start",
                "kibana.alert.end",
                "kibana.alert.rule.name",
                "kibana.alert.status",
                "kibana.alert.instance.id",
            ],
        ),
        (
            ".kibana-event-log-*",
            [
                "@timestamp",
                "event.action",
                "event.outcome",
                "kibana.alerting.instance_id",
                "rule.name",
                "kibana.alert.rule.execution.metrics.number_of_new_alerts",
            ],
        ),
    ]:
        body = {"size": 500, "_source": cols}
        if "event-log" in index:
            body["query"] = {
                "bool": {
                    "filter": [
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
                        {
                            "terms": {
                                "rule.name": [
                                    "notes-96 classic esql latency",
                                    "replay active one",
                                ]
                            }
                        },
                    ]
                }
            }
        hits = api(index + "/_search?ignore_unavailable=true", body)["hits"]["hits"]
        data[index] = [h["_source"] for h in hits]
    print(now(), [len(x) for x in data.values()])
    save("results/notifications.json", data)


if __name__ == "__main__":
    setup()
    trial = []
    for r in [1, 2]:
        for phase, ms, duration in [("high", 5000, 153), ("clear", 100, 160)]:
            end = time.monotonic() + duration
            while time.monotonic() < end:
                src = {
                    "@timestamp": now(),
                    "service.name": "app" + str(r),
                    "latency_ms": ms,
                }
                api(idx + "/_doc", src)
                trial.append(src)
                save("results/signal-input.json", trial)
                if len(trial) % 3 == 0:
                    try:
                        sample()
                    except ValueError as e:
                        print(e)
                time.sleep(10)
    sample()
    time.sleep(100)
    sample()
