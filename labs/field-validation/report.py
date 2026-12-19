import json
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text())


def check_windows():
    # A full count bounds the completion time. The prior count bounds the other side.
    windows = []
    for kind in ("kafka", "memory"):
        polls = read(f"samples/{kind}-2-0.json")["samples"]
        assert all(row[1] < 16000 for row in polls[:-1])
        assert polls[-1][1] == 16000
        windows.append((polls[-2][0], polls[-1][0]))
    assert windows == [(2.8861, 3.3520), (3.2600, 3.7025)]
    assert windows[1][0] < windows[0][1]
    print("overlapping full-count windows (s)", windows)

    for kind, expected_us, expected_pct in (
        ("balanced", [420825, 380311], [11.2, 16.5]),
        ("throughput", [399024, 363814], [29.0, 26.4]),
    ):
        for r in (1, 2):
            rows = read(f"samples/{kind}-{r}-0.json")["samples"]
            cpu_us = rows[-1][2] - rows[0][2]
            elapsed = rows[-1][0] - rows[0][0]
            assert cpu_us == expected_us[r - 1]
            assert round(cpu_us / 10000 / elapsed, 1) == expected_pct[r - 1]
            print(kind, r, "CPU (ms)", cpu_us / 1000)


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
    counts = []
    for c in data["changes"]:
        # Use the first qualifying poll, not the eventual set of received IDs.
        t, sent, found, _ = next(
            row for row in data["polls"]
            if row[0] >= c["launched"]
            and row[2] > c["sent_before"]
            and row[3]["canary"][1:3] == ["online", c["version"]]
        )
        assert t == c["observed"]
        counts.append((sent, found))
        print(
            c["version"],
            "same ID",
            c["same_id"],
            "observed after",
            round(c["observed"] - c["start"], 3),
        )
    assert counts[0] == (308, 289)
    gaps = [sent - found for sent, found in counts]
    assert gaps == [19, 20, 16, 15]
    print("sent minus searchable at observation", gaps)
    print(Counter(v for n, v in data["received"]))


if __name__ == "__main__":
    check_windows()
    report()
    validate()
