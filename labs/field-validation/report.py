import json
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text())


def report():
    for kind in (
        "balanced",
        "throughput",
        "scale",
        "latency",
        "memory",
        "persisted",
        "kafka",
    ):
        for hold in [0] if kind in ("scale", "throughput", "latency") else [0, 10]:
            vals = []
            for r in (1, 2):
                a = read(f"samples/{kind}-{r}-{hold}.json")
                assert (
                    a["total"] == a["unique"] == a["n"] == 16000
                    and not a["missing"]
                    and not a["extra"]
                )
                s = a["samples"]
                t = s[-1][0]
                assert s[-1][1] == 16000
                vals.append(
                    [
                        t,
                        t - a["resume"],
                        16000 / t,
                        (s[-1][2] - s[0][2]) / 10000 / t,
                        max(x[3] for x in s) / 1024,
                        t - s[-2][0],
                    ]
                )
            print(
                kind,
                hold,
                " ".join(
                    f"{k}={a:.3f}/{b:.3f} (Δ {abs(a - b):.3f})"
                    for k, (a, b) in zip(
                        ["s", "post", "eps", "cpu", "rss", "poll"], zip(*vals)
                    )
                ),
            )


def validate():
    from collections import Counter

    data = read("access.json")
    assert len(data["cases"]) == 8
    for row in data["cases"]:
        assert (row["read"], row["write"], row["invalidated"], row["retry"]) == (
            200,
            403,
            True,
            401,
        )
        dls, fls = row["name"][-2:]
        assert sorted(x["ticket"] for x in row["hits"]) == list(
            "02" if dls == "1" else "0123"
        )
        assert all(("contact" in x) == (fls == "0") for x in row["hits"])
        actions = [
            e["event.action"] for e in data["audit"] if e["opaque_id"] == row["name"]
        ]
        assert Counter(actions) == Counter(
            access_granted=2, access_denied=1, anonymous_access_denied=1
        )
    print("review:", len(data["cases"]), "keys,", len(data["audit"]), "events")
    rows = read("policy.json")
    assert len(rows) == 8
    for x in rows:
        t, state = x["polls"][-1]
        other = "control" if x["name"] == "canary" else "canary"
        assert state[x["name"]] == [x["target"], "online", "9.5.4", False]
        assert all(step[other][0] == x["before"][other][0] for _, step in x["polls"])
        print(x["name"], x["logs"], "ack", x["ack"], "observed", t)
    data = read("rollout.json")
    ids = [n for n, v in data["received"]]
    expected = set(range(len(data["send_s"])))
    assert not set(ids) - expected
    print(
        "sent",
        len(expected),
        "received",
        len(ids),
        "missing",
        len(expected - set(ids)),
        "duplicates",
        len(ids) - len(set(ids)),
    )
    assert set(ids) == expected and len(ids) == len(expected)
    assert [c["version"] for c in data["changes"]] == ["9.5.5", "9.5.4"] * 2
    assert all(c["same_id"] for c in data["changes"])
    for c in data["changes"]:
        print(
            c["version"],
            "same ID",
            c["same_id"],
            "observed after",
            round(c["observed"] - c["start"], 3),
        )
    print(Counter(v for n, v in data["received"]))


if __name__ == "__main__":
    report()
    validate()
