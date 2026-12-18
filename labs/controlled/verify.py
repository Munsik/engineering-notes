"""Recompute the bilingual tables offline. No Elasticsearch or model access."""

import base64
import json
import zlib
from datetime import datetime
from pathlib import Path

base = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Assertions required")


def get(file):
    return json.loads((base / "results" / (file + ".json")).read_text())


def context():
    parts = json.loads((base / "../search/retrieval-layer/corpus.json").read_text())[
        "sections"
    ]
    source = {t["doc_id"] + "#" + str(t["section"]): t["text"] for t in parts}
    rows = []
    cues = ["두 대", "DBGate", "되돌리지", "100GB", "10분", "5영업일", "10분"]
    for r in [1, 2]:
        data = get(f"context{r}")
        assert (
            data["digest"]
            == json.loads((base / "../replay/results/models.json").read_text())[
                "digests"
            ]["gemma4:latest"]
        )
        assert len(data["rows"]) == 24
        scores = {}
        for kind in ["one", "ten", "absent"]:
            items = [x for x in data["rows"] if x["condition"] == kind]
            assert len(items) == 8
            correct = exact = normalized = grounded = abstain = 0
            for i, t in enumerate(items):
                a = json.loads(t["response"])
                if not t["gold"] or kind == "absent":
                    assert t["gold"] not in t["ids"]
                    abstain += (
                        a["answer"] == "근거 없음" and not a["id"] and not a["quote"]
                    )
                    continue
                assert t["gold"] in t["ids"]
                correct += t["expected"].replace(" ", "") in a["answer"].replace(
                    " ", ""
                )
                exact += a["id"] == t["gold"]
                key = a["id"].strip("[]")
                normalized += key == t["gold"]
                grounded += (
                    key == t["gold"]
                    and a["quote"] in source[key]
                    and cues[i] in a["quote"]
                )
            if kind == "absent":
                scores["abstain"] = f"{abstain}/8"
            else:
                assert abstain == 1
                scores[kind] = " · ".join(
                    f"{n}/7" for n in (correct, exact, normalized, grounded)
                )
        rows.append(scores)
    return rows


def anomaly():
    trials = []
    for r in (1, 2):
        profiles = get("anomaly" + str(r))["profiles"]
        assert all(len(p["jobs"]) == 14 for p in profiles.values())
        stats = {}
        for level, p in profiles.items():
            assert (
                p["input_sha256"] == get("anomaly1")["profiles"][level]["input_sha256"]
            )
            scores = {}
            for tag, j in p["jobs"].items():
                assert (
                    j["stats"]["state"] == "closed"
                    and j["stats"]["data_counts"]["processed_record_count"] > 0
                )
                rec = j["records"].get("records", [])
                assert len(rec) == j["records"]["count"]
                focus = 1794528000000 + 492 * 3600000
                value = max(
                    (x["record_score"] for x in rec if x["timestamp"] == focus),
                    default=0,
                )
                other = len(
                    {
                        x["timestamp"]
                        for x in rec
                        if x["timestamp"] != focus and x["record_score"] >= 25
                    }
                )
                assert value == j["score"] and other == j["other25"]
                scores[tag] = (value, other)
            stats[level] = " · ".join(
                f"{scores[t][0]:.2f}" for t in ("06base", "06", "08", "08user")
            )
            stats[level + "Other"] = " / ".join(
                str(scores[t][1]) for t in ("06base", "06")
            )
        trials.append(stats)
    return trials


def sizes():
    rows = get("modes")["rows"]
    assert len(rows) == 12
    results = []
    for r in [1, 2]:
        d = {}
        for x in rows:
            if x["run"] != r:
                continue
            assert len(x["reads"]) >= 3
            for s in x["reads"][-3:]:
                assert (
                    s["docs"] == 120000
                    and s["bytes"] == s["files"] == x["disk"]
                    and s["segments"] == 1
                    and not s["merging"]
                )
            d[x["tier"] + " " + x["mode"]] = f"{x['disk'] / 120000:.2f}"
        assert len(d) == 6
        results.append(d)
    assert len(get("sizes")["rows"]) == 8
    paired = get("settle")["rows"]
    assert len(paired) == 8
    for x in paired:
        first = x["samples"][0]
        assert first["docs"] == 120000 and first["files"] == x["disk"]
        if x["mode"] == "time_series":
            assert x["disk"] == (3053053 if x["early"] else 3052989)
            assert first["bytes"] == (208549 if x["early"] else 3052989)
        if x["early"]:
            assert (
                x["primed"]["bytes"] == first["bytes"] and x["primed"]["docs"] == 5000
            )
        assert all(a["bytes"] == a["files"] == x["disk"] for a in x["samples"][-3:])
    return results


def alerts():
    d = get("events")

    def when(t):
        return datetime.fromisoformat(t).timestamp()

    def records(k):
        return [x["data"] for x in d[k]]

    receipts = records("notes-96-ua-notify")
    assert len({x["id"] for x in d["notes-96-ua-notify"]}) == len(receipts) == 12
    events = records(".rule-events")
    actions = records(".alert-actions")
    ids = set()
    rows = []
    for r in [1, 2]:
        group = "phase" + str(r)
        inputs = [t for t in get("inputs") if t["doc"]["service.name"] == group]
        first = when(inputs[0]["doc"]["@timestamp"])
        assert [when(t["doc"]["@timestamp"]) - first for t in inputs] == [
            i * 10 for i in range(34)
        ]
        assert [t["doc"]["latency_ms"] for t in inputs] == [5000] * 14 + [100] * 20
        starts = []
        for rule in ["replay active one", "notes-96 classic esql latency"]:
            match = [
                v
                for v in records(".kibana-event-log-*")
                if v["rule"]["name"] == rule
                and v["event"]["action"] == "new-instance"
                and v["kibana"]["alerting"]["instance_id"] == group
            ]
            assert len(match) == 1
            starts.append(when(match[0]["@timestamp"]) - first)
        a = {
            "one": f"{starts[0]:.3f}",
            "two": f"{starts[1]:.3f}",
            "gap": f"{starts[1] - starts[0]:.3f}",
        }
        a["jitter"] = (
            f"{1000 * max(abs(when(x['sent']) - when(x['doc']['@timestamp'])) for x in inputs):.0f}"
        )
        hashes = {
            e["group_hash"] for e in events if e["data"].get("service.name") == group
        }
        assert len(hashes) == 1
        for rule in ["notes-96-ua-keep", "paired-zero"]:
            seen = []
            scoped = [
                x for x in actions if x["rule_id"] == rule and x["group_hash"] in hashes
            ]
            for item in receipts:
                p = item["payload"]
                (alert,) = p["alerts"]
                if alert["rule_id"] != rule or alert["group_hash"] not in hashes:
                    continue
                (match,) = [
                    x
                    for x in events
                    if x["rule"]["id"] == rule
                    and x["group_hash"] in hashes
                    and x["@timestamp"][:23] == alert["last_event_timestamp"][:23]
                ]
                assert (
                    match["alert"]["id"] == alert["alert_id"]
                    and match["alert"]["status"] == alert["alert_status"]
                )
                (_fire,) = [
                    x
                    for x in scoped
                    if x["action_type"] == "fire"
                    and x["last_series_event_timestamp"]
                    == alert["last_event_timestamp"]
                ]
                (ack,) = [
                    x
                    for x in scoped
                    if x["action_type"] == "notified"
                    and x["action_group_id"] == p["id"]
                    and x["alert_status"] == alert["alert_status"]
                ]
                assert ack["alert_status"] == alert["alert_status"]
                ids.add((p["id"], alert["alert_status"]))
                seen.append((alert["last_event_timestamp"], alert["alert_status"]))
            assert (
                sum(x["action_type"] == "fire" for x in scoped)
                == sum(x["action_type"] == "notified" for x in scoped)
                == len(seen)
            )
            a[rule] = " → ".join(s for _, s in sorted(seen))
        rows.append(a)
    assert len({v[0] for v in ids}) == 4 and len(ids) == 12
    return rows


def udp():
    result = []
    for r in [1, 2]:
        d = {}
        for mode, buf in [("direct", 256), ("pair", 64), ("pair", 256), ("stop", 256)]:
            x = get(f"path-{r}-{mode}-{buf}")
            values = json.loads(zlib.decompress(base64.b64decode(x["ids"])))
            n = x["sent"]["n"]
            assert n == 64000 and not x["sent"]["errors"]
            assert min(values) >= 0 and max(values) < n and len(values) == x["stored"]
            unique = len(set(values))
            assert unique == x["unique"]
            delta = x["delta"]
            assert all(delta[k] == x["end"][k] - v for k, v in x["start"].items())
            assert delta["socketDrops"] == delta["RcvbufErrors"] == n - unique
            assert x["final"]["in"]["udp_read_buffer_length_gauge"] == buf * 1024
            assert (
                x["final"]["out"]["acked"]
                == x["final"]["in"]["received_events_total"]
                == unique
            )
            assert not any(t["beat"]["in"]["system_packet_drops"] for t in x["samples"])
            d[f"{mode} {buf}"] = (
                f"{n - unique:,} / {delta['RcvbufErrors']:,} / {len(values) - unique:,}"
            )
        result.append(d)
    return result


def format_row(label, values, k):
    return f"| {label} | {values[0][k]} | {values[1][k]} |"


def main():
    runners = {
        "udp": udp,
        "context": context,
        "sizes": sizes,
        "anomaly": anomaly,
        "alerts": alerts,
    }
    tables = {k: fn() for k, fn in runners.items()}
    assert all(row["abstain"] == "8/8" for row in tables["context"])
    assert all(
        row["mildOther"] == "3 / 0" and row["normalOther"] == "2 / 0"
        for row in tables["anomaly"]
    )
    entries = json.loads((base / "articles.json").read_text())
    assert {e["key"] for e in entries} == {
        "data/07",
        "ingest/04",
        "detection/01",
        "detection/02",
        "search/07",
        "ml/anomaly-detection/07",
    }
    for e in entries:
        values = tables[e["runner"]]
        for i, locale in enumerate(["", "en"]):
            (f,) = (base.parent.parent / "src/content/docs" / locale).glob(
                e["key"] + "-*.md"
            )
            content = f.read_text()
            before, after = content.split("/tree/main/labs/controlled)")
            body = before.rsplit("\n## ", 1)[1]
            for k, *labels in e["cols"]:
                expected = format_row(labels[i], values, k)
                assert expected in body.splitlines(), (f, expected)
            for capture in e["files"]:
                name = "/labs/controlled/results" + (
                    "" if capture == "path" else "/" + capture + ".json"
                )
                assert (
                    name + ")" in after.splitlines()[0]
                    and (base.parent.parent / name.lstrip("/")).exists()
                ), (f, name)
        print(e["key"], "verified in both languages")


if __name__ == "__main__":
    main()
