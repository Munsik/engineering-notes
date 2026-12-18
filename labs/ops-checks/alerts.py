"""Only run against the disposable local Kibana. No external actions."""

import datetime
import json
import time
from pathlib import Path

import requests
from kibana import kb
from lab import api, pw

from cluster import save


def k(path, body=None, method=None):
    r = requests.request(
        method or ("GET" if body is None else "POST"),
        kb + "/api/" + path,
        json=body,
        auth=("elastic", pw),
        headers={"kbn-xsrf": "test"},
        timeout=65,
    )
    if not r.ok:
        raise RuntimeError(path, r.status_code, r.text[:450])
    return r.json() if r.text else {}


def iso(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.UTC).strftime(
        "%Y-%m-%dT%H:%M:%S.000Z"
    )


def send():
    for key in ["west", "east"]:
        api(
            "notes-96-ua2-lat/_doc",
            {"@timestamp": iso(time.time()), "service.name": key, "latency_ms": 5000},
        )


def setup():
    api(
        "notes-96-ua2-lat",
        {
            "mappings": {
                "properties": {
                    "@timestamp": {"type": "date"},
                    "service.name": {"type": "keyword"},
                    "latency_ms": {"type": "long"},
                }
            }
        },
        "PUT",
    )
    send()
    src = Path("../detection/silencing/02-setup.console").read_text()
    for path in [
        "workflows/workflow",
        "alerting/v2/rules/notes-96-ua2-main",
        "alerting/v2/action_policies/notes-96-ua2-rep1",
    ]:
        obj = json.JSONDecoder().raw_decode(src.split("kbn:/api/" + path + "\n")[1])[0]
        print(path)
        k(path, obj, "POST" if path.startswith("workflows") else "PUT")


def sample():
    rows = {}
    for idx, cols, filter_ in [
        (
            ".rule-events",
            ["@timestamp", "group_hash", "status", "episode.status"],
            {"term": {"rule.id": "notes-96-ua2-main"}},
        ),
        (
            ".alert-actions",
            ["@timestamp", "group_hash", "action_type", "reason"],
            {"match_all": {}},
        ),
        (
            "notes-96-ua2-notify",
            ["executed_at", "policy_id", "group_key"],
            {"match_all": {}},
        ),
    ]:
        res = api(
            idx + "/_search?ignore_unavailable=true",
            {"size": 500, "_source": cols, "query": filter_},
        )
        rows[idx] = [h["_source"] for h in res["hits"]["hits"]]
    return rows


def windows():
    t = int(time.time())
    windows = []
    for n, off in enumerate([120, 360]):
        obj = {
            "title": "unscoped-" + str(n),
            "enabled": True,
            "schedule": {"custom": {"start": iso(t + off), "duration": "2m"}},
        }
        res = k("maintenance_window", obj)
        print(obj, res.get("scope"))
        windows.append({**obj, "returned_scope": res.get("scope")})
    save("windows", windows)
    for i in range(43):
        send()
        if i % 3 == 0:
            raw = sample()
            print(iso(time.time()), [len(r) for r in raw.values()])
            # finish.py captures the final sample after the last window.
        time.sleep(14)


if __name__ == "__main__":
    setup()
    windows()
