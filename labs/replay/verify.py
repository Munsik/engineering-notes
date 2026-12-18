"""Validate the published captures offline. Run from labs/replay, without -O."""

import base64
import json
import zlib
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import median


def get(name):
    return json.loads(Path("results", name + ".json").read_text())


def ts(value):
    return datetime.fromisoformat(value).timestamp()


if not __debug__:
    raise SystemExit("Run without -O")
for f in Path("results").glob("*.json"):
    get(f.stem)
assert len(get("mapping")) == 20
assert all(x["fields"] == x["n"] + 1 for x in get("mapping"))
for x in get("mapping"):
    if x["n"] == 50000:
        print(
            "fields",
            x["run"],
            x["dynamic"],
            round(sum(x["create_first_second_ms"][:2]), 2),
        )
for i, row in enumerate(get("storage")):
    vals = row["exp_d_size_" + ("basic" if i < 2 else "trial") + ".json"]
    sizes = []
    for mode in ["standard", "logsdb", "time_series"]:
        v = vals[mode]
        assert (
            v["docs"] == 120000
            and v["polls"][-3:] == [[120000, v["store_bytes"], 1, 0]] * 3
        )
        sizes.append(round(v["store_bytes"] / 120000, 1))
    assert (
        sizes
        == [
            [59.5, 41.1, 39.5],
            [45.4, 40.9, 48.3],
            [59, 25.7, 25.4],
            [59.1, 25.7, 16.7],
        ][i]
    )
    if i >= 2:
        d = row["exp_e_downsample.json"]
        assert [d[m]["docs"] for m in ["source", "target"]] == [72000, 2400]
        print(
            "5m",
            d["source"]["store_bytes"],
            d["target"]["store_bytes"],
            d["downsample_s"],
        )
q = get("language1")["bool"]
assert len(set(q)) == len(q) == 677
for r in [1, 2]:

    def run(name, r=r):
        return get(name + str(r))

    for mode in ["direct", "pair", "stop"]:
        for rate in [500, 8000]:
            u = get(f"udp-{r}-{mode}-{rate}")
            ids = json.loads(zlib.decompress(base64.b64decode(u["ids"])))
            n = u["sent"]["n"]
            assert not u["sent"]["errors"] and n == rate * 8
            assert min(ids) >= 0 and max(ids) < n and len(ids) == u["stored"]
            unique = len(set(ids))
            last = u["samples"][-1][-1]
            assert (
                unique
                == u["distinct"]
                == last["out"]["acked"]
                == last["in"]["received_events_total"]
            )
            assert not any(x[-1]["in"].get("system_packet_drops") for x in u["samples"])
            print(
                u["tag"],
                unique,
                len(ids) - unique,
                round(100 * (n - unique) / n, 2),
                last["out"]["failed"],
            )
    f = run("failure")
    assert (
        f["sent"] == f["after"]["data_stream_docs"] == 300
        and f["reindex"]["created"] == f["failure_store_used"] == 60
    )
    o = run("objects")
    assert [i["status"] for i in o if i.get("step") == "drift"] == [0, 1, 0]
    assert [i["titles"] for i in o if "titles" in i] == [["replay-events-*"]] * 2
    assert sum("409" in v.get("out", "") for v in o) == 1
    assert list(run("custom")["rows"][-1].values()) == [False, True, False]
    v = run("major")
    assert (
        v["same_uuid"]
        and v["after"]["title"] == v["before"] == "fixture*"
        and v["after"]["seq"] == list(range(12))
    )
    for step in ["snapshot", "restore"]:
        assert v[step]["shards"]["successful"] == 11
    a = run("access")
    assert a["service_key"] == {
        "create": 200,
        "before": 200,
        "delete_with_token": 400,
        "after_delete": 200,
        "after_revoke": 401,
    }
    for i, row in enumerate(a["matrix"]):
        assert len(row["docs"]) == 2 * (i + 1) and all(
            len(doc) == 1 + i for doc in row["docs"].values()
        )
        assert row["after_invalidate"] == 401
        for space in ["rights-v3-" + str(r), "default"]:
            assert set(row[space]["kibana-.kibana"]["space:" + space].values()) == {
                space != "default"
            }
    assert a["expiry"][-1][1] == 401
    m = run("ml")["cases"]
    assert len(m) == 16 and m["08"]["score"] == 0 and len(m["11"]["forecast"]) == 6
    assert [m[x]["other25"] for x in ("06base", "06")] == [3, 0]
    print("scores", [round(v["score"], 2) for v in m.values()])
    w = run("web")["jobs"]
    assert (
        w["advanced"]["top"]["count"] == 118
        and w["advanced"]["revert"]["model"]["snapshot_id"]
        == w["advanced"]["snapshots"]["model_snapshots"][0]["snapshot_id"]
    )
    assert [w[k]["predictions"]["count"] for k in ["advanced", "low"]] == [
        672,
        168,
    ] and w["population"]["forecast_error"][1] == 400
    assert all(
        v["after"]["count"] == 0
        and v["stats"]["data_counts"]["processed_record_count"] == 14074
        for v in w.values()
    )
    assert sorted(run("verdict")["response"]["values"]) == [
        [2, 0, 0, None, "pending", 0, None, 100],
        [5, 3, 2, 2, "mix", 60, 66.7, 40],
    ]
    assert all(ids == q for ids in run("language").values())
    for exp in "abch":
        k = "exp_" + exp + ".json"
        left, right = get("nori1")[k], run("nori")[k]
        if exp == "c":
            print("title bytes", [x["title"] for x in right.pop("size").values()])
            left.pop("size")
        assert left == right
    for x in run("syn"):
        assert ("model" in x["mid"]) == x["refresh"] and "model" in x["after"]
        print("refresh", x["refresh"], round(sum(x["put_ms"]) + x["reload_ms"], 3))
    rank = run("rank")
    for model, v in rank["models"].items():
        hits = [
            sum(bool(set(x["gold"]) & set(x[key][:3])) for x in v["rows"][:36])
            for key in ["lex", "vec", "rrf"]
        ]
        assert hits == ([30, 36, 35] if model.startswith("bge") else [30, 32, 34])
    assert all(step[1] and step[3] == 65 for step in rank["changes"])
    for size in (1, 3, 10, 0):
        rows = [x for x in run("answer") if x["n"] == size]
        assert (
            len(rows) == 8
            and sum(
                x["expected"].replace(" ", "") in x["answer"].replace(" ", "")
                for x in rows
            )
            == 6
        )
        print(
            "context",
            size,
            median(x["in"] for x in rows),
            median(x["ms"] for x in rows),
        )
    assert run("kql")["rows"][0]["tp_fp_fn_tn"] == [8, 1, 2, 9]
    for j, x in enumerate(run("kql")["rows"]):
        rule = get("siem")[(r - 1) * 2 + j]
        assert sorted(i["id"] for i in rule["hits"]) == x["ids"] == rule["expected"]
    t = get("timing")
    job = "timed-" + str(r)
    start = (
        min(x["event"]["ingested"] for x in t[".ml-anomalies-*"] if x["job_id"] == job)
        / 1000
    )
    opened = [
        x
        for x in t[".kibana-event-log-*"]
        if x["event"]["action"] == "new-instance"
        and x["rule"]["id"].startswith(job + "-")
    ]
    assert len(opened) == 1 and opened[0]["rule"]["id"] == job + "-1"
    print("ML delay", round(ts(opened[0]["@timestamp"]) - start, 2))
    data = get("notifications")
    group = "app" + str(r)
    signal = [v for v in get("signal-input") if v["service.name"] == group]
    assert [x["latency_ms"] for x in signal] == [5000] * (16 if r == 1 else 14) + [
        100
    ] * 16
    starts = sorted(
        ts(v["@timestamp"])
        for v in data[".kibana-event-log-*"]
        if v["event"]["action"] == "new-instance"
        and v["kibana"]["alerting"]["instance_id"] == group
    )
    assert len(starts) == 2
    print(
        "classic",
        group,
        [round(y - ts(signal[0]["@timestamp"]), 2) for y in starts],
        round(starts[1] - starts[0], 2),
    )
assert len(data["notes-96-ua-notify"]) == 8
groups = {x["group_hash"] for x in data[".rule-events"]}
assert len(groups) == 2
for group in groups:
    a = Counter(
        x["action_type"] for x in data[".alert-actions"] if x["group_hash"] == group
    )
    assert a == Counter(fire=4, notified=4, suppress=2, unmatched=5)
    for tag, n in [("keep", 2), ("ignore", 1), ("signal", 0)]:
        assert Counter(
            x["status"]
            for x in data[".rule-events"]
            if x["rule"]["id"].endswith(tag) and x["group_hash"] == group
        ) == Counter(breached=4, recovered=n)
print("OK")
