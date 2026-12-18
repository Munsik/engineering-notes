import json
import math
from pathlib import Path


def read(name):
    return json.loads(Path("results/" + name + ".json").read_text())


def pressure():
    for x in read("water"):
        assert (
            [x[k][0] for k in ["before", "during", "after"]] == [200, 429, 200]
            or x["before"][0] == 201
            and x["during"][0] == 429
            and x["after"][0] == 200
        )
        y = x["rise"][-1]
        print(
            "water",
            100 * (1 - y["available"] / y["total"]),
            y["seconds"],
            x["fall"][-1]["seconds"],
        )
    for x in read("load"):
        a, b = x["before"], x["after"]
        t = x["seconds"]
        rows = x["raw"]
        ok = sorted(row[2] for row in rows if row[1] == 200)
        bad = sum(row[1] == 429 for row in rows)
        print(
            "load",
            x["workers"],
            len(rows),
            bad,
            round(100 * bad / len(rows), 2),
            "p95",
            ok[math.ceil(len(ok) * 0.95) - 1],
            "cpu",
            round((b["cpu_ms"] - a["cpu_ms"]) / 10 / t, 2),
            "gc",
            sum(b["gc"][k][1] - v[1] for k, v in a["gc"].items()),
            "queue",
            max(r[1]["queue"] for r in x["polls"]),
            "rejected",
            b["pool"]["rejected"] - a["pool"]["rejected"],
        )


def summarize_windows():
    from collections import Counter
    from datetime import UTC, datetime

    def stamp(s):
        return datetime.fromisoformat(s).timestamp()

    a = read("alerts")
    for w in read("windows") + read("explicit"):
        schedule = w["schedule"]["custom"]
        start = stamp(schedule["start"])
        duration = {"2m": 120, "90s": 90}[schedule["duration"]]

        def offset(x, start=start):
            if "executed_at" in x:
                marker = datetime.strptime(
                    x["executed_at"][:24], "%a %b %d %Y %H:%M:%S"
                )
                return marker.replace(tzinfo=UTC).timestamp() - start
            return stamp(x["@timestamp"]) - start

        rows = [
            (round(offset(x), 2), x.get("action_type", x.get("status", "marker")))
            for group in a.values()
            for x in group
            if 0 <= offset(x) < duration
        ]
        totals = Counter(k for _, k in rows)
        assert totals["marker"] == totals["notified"] == totals["fire"]
        den = totals["fire"] + totals["suppress"]
        assert den > 0
        print(
            w["title"],
            totals,
            "suppressed %",
            100 * totals["suppress"] / den,
            sorted(rows),
        )


def validate():
    from collections import Counter

    for key, n in {
        "water": 2,
        "offline": 2,
        "partition": 2,
        "exit": 4,
        "load": 4,
        "windows": 2,
        "explicit": 2,
        "inventory": 2,
    }.items():
        assert len(read(key)) == n, key
    for x in read("load"):
        assert x["after"]["pool"]["rejected"] - x["before"]["pool"]["rejected"] == sum(
            row[1] == 429 for row in x["raw"]
        )
    for x in read("water"):
        assert x["during"][1] == "cluster_block_exception"
        assert x["rise"][-1]["block"] == "true" and x["fall"][-1]["block"] != "true"
    for x in read("offline"):
        assert len(x["status"]) == 37
        assert [s for s in x["status"] if not s.endswith(" 200")] == [
            "allocation_explain 400"
        ]
        assert all(x["bytes"][s.split()[0] + ".txt"] > 0 for s in x["status"])
        print("offline", x["seconds"], x["os_lines"])
    for x in read("partition"):
        assert x["loss"][0]["status"] == "green" and x["loss"][0]["single"] == "timeout"
        assert all(t["paired"] == 200 for t in x["loss"])
        assert (
            x["state"] == "running"
            and x["loss"][-1]["single"] == 503
            and x["join"][-1]["single"] == 200
        )
        print(
            "partition",
            len(x["loss"]),
            x["loss"][-1]["seconds"],
            x["join"][-1]["seconds"],
        )
    print(
        "exit",
        Counter((x["case"], x["ExitCode"], x["OOMKilled"]) for x in read("exit")),
    )
    for i in (1, 2):
        x = read("counter" + str(i))
        assert x["original"]["values"] == x["guarded"]["values"]
        for key in ["original", "guarded"]:
            assert x[key]["is_partial"] is False
            assert [r[:4] + r[5:] for r in x[key]["values"]] == [
                [3, 2, 1, 100, "mixed", 3],
                [0, 4, 0, 0, "retry", None],
            ]
        prefix = f"dlq-{i}/"
        assert (
            sum(bool(h.get("_ignored")) for h in read(prefix + "ignored")["hits"]) == 6
        )
        for stage in ["main", "retry1", "retry2"]:
            default = read(prefix + "default-" + stage)
            assert len(default["hits"]) == 8 and not default["dlq_events"]
        assert len(read(prefix + "dlq-main")["hits"]) == 2
        a, b = [read(prefix + "dlq-" + s) for s in ["retry1", "retry2"]]
        assert len(a["hits"]) == 6 and a["hits"] == b["hits"]
        assert len({h["key"] for h in a["hits"] if h["key"] != "auto"}) == 4
        for result in [a, b]:
            assert len(result["dlq_events"]) == 6
            assert all(
                "status: 400" in event and " miss " in event
                for event in result["dlq_events"]
            )
        print(
            "matrix",
            i,
            "took",
            x["original"]["took"],
            x["guarded"]["took"],
            "replayed",
            len(a["hits"]) - 2,
        )
    for x in read("inventory"):
        assert x["exit"] == 0 and len(x["fleet_check"]) == 3
        for v, n in Counter(x["fleet_check"]).items():
            assert f"- {v}: {n}대" in x["report"]
        print("inventory", x["seconds"], x["fleet_check"])
    for name in ["es-only", "roles", "token-on"]:
        rows = read(name)
        assert len(rows) == 8
        changes = [x["after"] - x["before"] for x in rows]
        assert changes == ([int(name == "token-on"), 0, 1] * 2 + [0, 0])
        assert changes == [int(x["execution"]["status"] == "completed") for x in rows]
        print(name, changes)
    assert read("token-off")["error"]["type"] == "feature_not_enabled_exception"


if __name__ == "__main__":
    pressure()
    summarize_windows()
    validate()
