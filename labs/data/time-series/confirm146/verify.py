"""Offline-only checks. Uses the standard library and saved synthetic observations."""
import gzip
import json
import math
import random
import re
from collections import defaultdict
from datetime import datetime, timedelta
from hashlib import sha256
from itertools import islice

from protocol import (CLUSTER, FS, HERE, IMAGE, LIC, MODES, NAMES, NODE, PAST, PHASES,
                      SETTINGS, STATS, USAGE, digest, during_merge, environment, iso, provenance, stamp)

ROOT = HERE / "captures"
if not __debug__:
    raise SystemExit("Run with assertions enabled.")


def read(p):
    return json.loads(p.read_bytes())


def one(seq):
    value, = seq
    return value


def rows(folder):
    with gzip.open(folder / "raw.jsonl.gz", "rt", encoding="utf-8") as src:
        for i, line in enumerate(src, 1):
            n, when, tag, method, path, body, h, status, reply = json.loads(line)
            assert n == i and datetime.fromisoformat(when).utcoffset() == timedelta()
            assert status in (200, 201) or (status == 404 and method == "DELETE")
            assert not reply.get("timed_out") and not reply.get("is_partial")
            if "_shards" in reply:
                assert reply["_shards"]["failed"] == 0
            if "acknowledged" in reply:
                assert reply["acknowledged"] is True
            if "/_bulk" not in path:
                assert h == sha256((json.dumps(body) if body is not None else "").encode()).hexdigest()
            yield tag, method, path, body, h, status, reply


def point(t, h="h1", cpu=0.5, counter=100):
    return {"@timestamp": iso(t), "host": {"name": h}, "metric": {"name": "system"},
            "cpu": {"pct": cpu}, "net": {"bytes": counter}}


def fixture(start, steps):
    rng = random.Random(3)
    counters = [rng.randint(0, 10**9) for _ in range(200)]
    for step in range(steps):
        for host in range(200):
            counters[host] += rng.randint(1000, 50000)
            yield point(start + timedelta(seconds=10 * step), f"host-{host:04d}",
                        round(rng.random(), 3), counters[host])


def single_h(doc, custom=False):
    meta = {"create": {"_id": "my-fingerprint"} if custom else {}}
    return sha256((json.dumps(meta) + "\n" + json.dumps(doc) + "\n").encode()).hexdigest()


def get_index(data):
    return {**data.get("defaults", {}), **data["settings"]}


def hits(data, n):
    assert data["hits"]["total"] == {"value": n, "relation": "eq"}
    docs = data["hits"]["hits"]
    assert len(docs) == n and len({(r["_index"], r["_id"]) for r in docs}) == n
    return docs


def check_small(folder, phase, clock, entries):
    def at(tag, path):
        return one(row[-1] for row in entries if row[0] == tag and row[2] == path)
    info = {}
    if phase == "A":
        spec = [("range", "without_failure_store", [0, -3600, -10800, 3600], [201, 201, 400, 400]),
                ("range-fs", "with_failure_store", [0, -3600, -10800, 3600], [201] * 4)]
        summary = read(folder / "exp_a_time_range.json")
        fields = ["now", "minus_1h", "minus_3h", "plus_1h"]
    elif phase == "B":
        spec = [("dup", "", [0, 0, 1, 2], [201, 409, 201, 400])]
        summary = read(folder / "exp_b_duplicates.json")
        fields = ["first", "same_dims_same_time_other_value", "same_dims_next_second", "custom_id"]
    else:
        spec = [("past", "", [-18000, -18000, -17940, -2592000], [400, 201, 201, 201])]
        summary = read(folder / "exp_c_past_index.json")
        fields = ["setting_off_minus_5h", "setting_on_minus_5h",
                  "setting_on_minus_5h_again", "setting_on_minus_30d"]
    for slug, section, shifts, codes in spec:
        name = NAMES[slug]
        path = "/" + name
        data = summary[section] if section else summary
        bulk = [r for r in entries if r[0] == "original" and r[2] == path + "/_bulk?refresh=true"]
        assert len(bulk) == 4
        docs, items = [], []
        for i, (row, delta, code) in enumerate(zip(bulk, shifts, codes, strict=True)):
            doc = point(clock + timedelta(seconds=delta), cpu=0.9 if phase == "B" and i == 1 else 0.5)
            docs.append(doc)
            assert row[4] == single_h(doc, phase == "B" and i == 3)
            item = one(row[-1]["items"])["create"]
            items.append(item)
            assert item["status"] == code and row[-1]["errors"] == (code >= 400)
            reason = (item.get("error") or {}).get("reason", "")
            assert data[fields[i]] == {"status": code, "failure_store": item.get("failure_store"),
                                       "error": reason[:160] or None}
            if code == 201:
                assert not item.get("error") and item["_shards"]["failed"] == 0
            elif phase != "B":
                assert "outside of ranges" in reason
        saved = hits(at("points", path + "/_search"), 3 if phase == "C" else 2)
        check_ids = [0, 1] if phase == "A" else [0, 2] if phase == "B" else [1, 2, 3]
        by_id = {(h["_index"], h["_id"]): h["_source"] for h in saved}
        for i in check_ids:
            assert by_id[items[i]["_index"], items[i]["_id"]] == docs[i]
        stream, = at("stream", "/_data_stream/" + name)["data_streams"]
        settings = at("settings", path + SETTINGS)
        assert set(settings) == {v["index_name"] for v in stream["indices"]}
        assert all(get_index(v)["index.mode"] == "time_series" for v in settings.values())
        for record in at("mapping", path + "/_mapping").values():
            props = record["mappings"]["properties"]
            assert all(props[k]["properties"]["name"]["time_series_dimension"] for k in ("host", "metric"))
        info[slug] = {"codes": codes, "stored": len(saved)}
        if phase == "A":
            observed = one(at("original", "/_data_stream/" + name)["data_streams"])
            assert observed["time_series"] == data["time_series_ranges"]
            first = one(observed["time_series"]["temporal_ranges"])
            idx = get_index(one(settings.values()))
            begin, end = (stamp(first[k]) for k in ("start", "end"))
            created = int(idx["index.creation_date"]) // 1000
            assert abs(created - begin - 7200) <= 3 and abs(end - created - 540) <= 3
            assert end - begin == 7740
            if "index.look_ahead_time" in idx:
                assert idx["index.look_ahead_time"] in ("9m", "540s", "540000ms")
            assert [begin <= stamp(d["@timestamp"]) < end for d in docs] == [True, True, False, False]
            info[slug].update(window=first, look_ahead=idx.get("index.look_ahead_time"),
                              look_back=idx.get("index.look_back_time"))
            if section == "with_failure_store":
                assert all(t.get("failure_store") == "used" and t["_index"].startswith(".fs-")
                           for t in items[2:])
                failed = hits(at("failures", path + "::failures/_search"), 2)
                assert {h["_source"]["document"]["source"]["@timestamp"] for h in failed} == {
                    d["@timestamp"] for d in docs[2:]}
                assert all(h["_source"]["error"]["type"] for h in failed)
            else:
                bounds = one(at("bounds.before", "/_data_stream/" + name)["data_streams"])["time_series"]
                assert bounds == one(at("bounds.after", "/_data_stream/" + name)["data_streams"])["time_series"]
                for edge, wanted in (("start", 201), ("end", 400)):
                    record = one(r for r in entries if r[0] == "bounds." + edge)
                    p = point(clock, "edge")
                    p["@timestamp"] = one(bounds["temporal_ranges"])[edge]
                    assert record[4] == single_h(p)
                    assert one(record[-1]["items"])["create"]["status"] == wanted
                extra = hits(at("bounds.points", path + "/_search"), 3)
                assert one(d["_source"]["@timestamp"] for d in extra if
                           d["_source"]["host"]["name"] == "edge") == one(bounds["temporal_ranges"])["start"]
        if phase == "B":
            assert items[1]["error"]["type"] == "version_conflict_engine_exception"
            assert items[0]["_id"] == items[1]["_id"] != items[2]["_id"]
            why = json.dumps(items[3]["error"])
            assert "my-fingerprint" in why and "_id" in why
            assert data["docs"] == at("original", path + "/_count")["count"] == 2
        if phase == "C":
            assert len(settings) == 3 and set(settings) == set(data["backing_indices"])
            assert data["time_series_ranges"] == stream["time_series"]
            probe = one(r[-1] for r in entries if r[2].startswith(path + "/_settings?filter_path="))
            assert data["index_settings"] == probe
            assert items[1]["_index"] == items[2]["_index"] != items[3]["_index"]
            for i in (1, 3):
                idx = get_index(settings[items[i]["_index"]])
                begin, end = (stamp(idx["index.time_series." + k + "_time"]) for k in ("start", "end"))
                assert end - begin == 86400 and begin <= stamp(docs[i]["@timestamp"]) < end
                assert str(idx["index.lifecycle.indexing_complete"]).lower() == "true"
                assert int(idx["index.lifecycle.origination_date"]) == end * 1000
    return info


def summary_values(docs, buckets, expected):
    observed = {}
    for h in hits(docs, expected):
        src = h["_source"]
        key = src["host"]["name"], stamp(src["@timestamp"])
        assert key not in observed and key in buckets and src["metric"]["name"] == "system"
        nums = buckets[key]
        gauge = src["cpu"]["pct"]
        assert gauge["value_count"] == len(nums) == src["_doc_count"]
        for metric, wanted in (("min", min(nums)), ("max", max(nums)), ("sum", math.fsum(nums))):
            assert math.isclose(gauge[metric], wanted, rel_tol=1e-9, abs_tol=1e-8), (key, metric)
        observed[key] = src
    assert set(observed) == set(buckets) and sum(x["_doc_count"] for x in observed.values()) == 72000
    return observed


def check_sizes(folder, phase, tier, clock, entries, digests, buckets):
    def select(tag, path):
        return one(r[-1] for r in entries if r[0] == tag and r[2] == path)

    def sizes(index, count, saved):
        prefix = "/" + index
        direct = select("original", prefix + "/_stats/store,docs")["_all"]["primaries"]
        first = direct["store"]["size_in_bytes"]
        assert direct["docs"]["count"] == saved["docs"] == count
        assert first == saved["store_bytes"]
        assert select("original", prefix + "/_forcemerge?max_num_segments=1")["_shards"]["successful"] == 1
        assert select("size.flush", prefix + "/_flush?force=true")["_shards"]["successful"] == 1
        assert select("size.count", prefix + "/_count")["count"] == count
        idx = get_index(one(select("size.settings", prefix + SETTINGS).values()))
        assert int(idx["index.number_of_shards"]) == 1
        disk = one(v["store_size_in_bytes"] for k, v in select("size.usage", prefix + USAGE).items()
                   if k != "_shards")
        samples = [r[-1]["_all"]["primaries"] for r in entries
                   if r[0] == "size.poll" and r[2] == prefix + STATS]
        assert 3 <= len(samples) <= 20 and disk > 0
        assert all(s["docs"]["count"] == count for s in samples)
        assert all(s["store"]["size_in_bytes"] == disk and s["segments"]["count"] == 1 and
                   s["merges"]["current"] == 0 for s in samples[-3:]), ("unstable bytes", index)
        return {"docs": count, "initial_bytes": first, "settled_bytes": disk,
                "initial_minus_settled": first - disk, "settled_B_doc": round(disk / count, 3),
                "polls": len(samples), "source_setting": idx.get("index.mapping.source.mode", "unreported"),
                "mode": idx.get("index.mode", "standard")}

    if phase == "D":
        data = read(folder / f"exp_d_size_{tier}.json")
        assert data["license"] == tier == select("original", "/_license")["license"]["type"]
        assert len(digests) == 3 and all(d == digests[0] for d in digests)
        report = {}
        for mode in MODES:
            name = NAMES["size" + mode.replace("_", "")]
            saved = data[mode]
            assert saved["indexed"] == 120000 and saved["bytes_per_doc"] == round(saved["store_bytes"]/120000, 1)
            report[mode] = sizes(name, 120000, saved)
            assert report[mode]["mode"] == mode
        return report

    expected = 2600 if phase == "E100" else 2400
    assert len(digests) == 1 and len(buckets) == expected
    data = read(folder / "exp_e_downsample.json")
    source = data["source"]["index"]
    target = source + "-ds-5m"
    assert data["target"]["index"] == target
    stream = one(select("original", "/_data_stream/" + NAMES["ds"])["data_streams"])
    assert data["backing_indices"] == [v["index_name"] for v in stream["indices"]]
    assert source == data["backing_indices"][0]
    idx = get_index(select("block.settings", "/" + source + SETTINGS)[source])
    assert str(idx["index.blocks.write"]).lower() == "true"
    down = one(row for row in entries if row[2] == "/" + source + "/_downsample/" + target)
    assert down[3] == {"fixed_interval": "5m"} and down[5] == data["downsample_status"] == 200
    assert down[-1]["acknowledged"] and data["downsample_error"] is None
    gathered = summary_values(select("summary.all", "/" + target + "/_search"), buckets, expected)
    sample = one(select("original", "/" + target + "/_search")["hits"]["hits"])["_source"]
    assert sample == data["target_sample_source"] and sample["host"]["name"] == "host-0001"
    assert gathered["host-0001", stamp(sample["@timestamp"])] == sample
    return {"source": sizes(source, 72000, data["source"]), "target": sizes(target, expected, data["target"]),
            "earliest_host_0001": gathered["host-0001", min(t for _, t in gathered)]}


def verify_phase(folder, tier, phase, node_info, clocks):
    time = read(folder / "clock.json")
    clock = datetime.fromisoformat(time["reference"])
    key = "ABC" if phase in ("A", "B", "C") else phase
    assert clocks.setdefault(key, clock) == clock
    if phase == "D":
        assert datetime.fromisoformat(time["utc"]) - clock < timedelta(minutes=9)
    if phase.startswith("E"):
        assert stamp(time["reference"]) % 300 == int(phase[1:])
    env = read(folder / "environment.json")
    entries, digests = [], []
    buckets = defaultdict(list)
    streams = ([NAMES["size" + m.replace("_", "")] for m in MODES] if phase == "D"
               else [NAMES["ds"]] if phase.startswith("E") else [])
    pending = {}
    ids = set()
    for tag, method, path, body, h, status, reply in rows(folder):
        if streams and path.endswith("/_bulk"):
            name = path.split("/")[1]
            if name not in pending:
                assert name == streams[len(pending)]
                steps, delta = (600, 110) if phase == "D" else (360, 480)
                remaining = fixture(clock - timedelta(minutes=delta), steps)
                pending[name] = remaining
                digests.append([])
                ids.clear()
            assert name == streams[len(pending)-1]
            docs = list(islice(remaining, 5000))
            assert docs and len(docs) == len(reply["items"]) and reply["errors"] is False
            checksum = sha256()
            for op, doc in zip(reply["items"], docs, strict=True):
                item = op["create"]
                assert item["status"] == 201 and item["result"] == "created"
                assert not item.get("error") and item.get("failure_store") != "used"
                assert item["_shards"]["failed"] == 0 and item["_index"].startswith(".ds-" + name + "-")
                assert item["_id"] and item["_id"] not in ids
                ids.add(item["_id"])
                checksum.update(b'{"create":{}}\n')
                checksum.update(json.dumps(doc, separators=(",", ":")).encode() + b"\n")
                if phase.startswith("E"):
                    t = stamp(doc["@timestamp"])
                    buckets[doc["host"]["name"], t - t % 300].append(doc["cpu"]["pct"])
            assert h == checksum.hexdigest()
            digests[-1].append(h)
            continue
        entries.append((tag, method, path, body, h, status, reply))
    assert list(pending) == streams and all(next(gen, None) is None for gen in pending.values())
    if phase in ("A", "B", "C"):
        assert len([r for r in entries if "/_bulk" in r[2]]) == (10 if phase == "A" else 4)
    elif phase.startswith("E"):
        assert all(row[5] == 200 for row in entries if row[1] == "POST" and "/_downsample/" in row[2])
    if streams:
        assert all(len(v) == (24 if phase == "D" else 15) for v in digests)
    usage = []
    for when in ("before", "after"):
        snapshot = env[when]
        for kind, path in [("version", "/"), ("license", LIC), ("node", NODE), ("fs", FS),
                           ("settings", CLUSTER)]:
            assert snapshot[kind] == one(r[-1] for r in entries if r[0] == when + "." + kind and r[2] == path)
        info = environment(snapshot, tier)
        node_info.append(info[:3])
        usage.append(info[3:])
    changes = [r for r in entries if r[1:3] == ("PUT", "/_cluster/settings")]
    back = [r[-1] for r in entries if r[0] == "override"]
    wanted = [False, True, None] if phase == "C" else [True, None] if phase.startswith("E") else []
    for row, found, value in zip(changes, back, wanted, strict=True):
        assert row[3] == {"persistent": {PAST: value}}
        assert not found["transient"]
        if value is None:
            assert not found["persistent"]
        else:
            assert set(found["persistent"]) == {PAST}
            assert str(found["persistent"][PAST]).lower() == str(value).lower()
    filesystems = [r[-1] for r in entries if r[0] == "merge.fs"]
    snapshots = [r[-1] for r in entries if r[0] == "merge.settings"]
    assert len(snapshots) == (3 if phase == "D" else 2 if phase.startswith("E") else 0)
    for fs, settings in zip(filesystems, snapshots, strict=True):
        during_merge(env["before"], fs, settings, phase, tier)
    for r in entries:
        if r[1] == "DELETE" and r[5] == 404:
            assert r[2].startswith("/_data_stream/")
        if r[2].startswith("/_data_stream/") and r[1] == "PUT":
            assert [e[5] for e in entries if e[1] == "DELETE" and e[2] == r[2]] == [404, 200]
    result = (check_small(folder, phase, clock, entries) if not streams else
              check_sizes(folder, phase, tier, clock, entries, digests, buckets))
    print(folder.parent.name, phase, "used/unavailable % before/after", usage,
          json.dumps(result, ensure_ascii=False), flush=True)
    return result


def main():
    protocol = provenance()
    manifest = read(ROOT / "manifest.json")["sha256"]
    actual = {p.relative_to(ROOT).as_posix(): digest(p) for p in sorted(ROOT.rglob("*"))
              if p.is_file() and p != ROOT / "manifest.json"}
    assert actual == manifest
    start = read(ROOT / "start.json")
    assert start["tag"] == IMAGE and re.fullmatch("sha256:[0-9a-f]{64}", start["image"])
    assert start["protocol"] == protocol
    clusters, nodes, clocks = set(), set(), {}
    results = {}
    for i in (1, 2):
        for tier, phases in PHASES.items():
            path = ROOT / f"{tier}{i}"
            node = read(path / "node.json")
            assert node["image"] == start["image"] and node["tier"] == tier and node["run"] == i
            assert node["protocol"] == protocol
            assert "--pull=never" in node["opts"] and "127.0.0.1::9200" in node["opts"]
            state = []
            for phase in phases:
                results[tier, phase, i] = verify_phase(path / phase, tier, phase, state, clocks)
            assert all(s == state[0] for s in state)
            nodes.add(state[0][0])
            clusters.add(state[0][1])
            print(path.name, "observed defaults", state[0][2])
    assert len(nodes) == len(clusters) == 4
    assert clocks["E100"] - clocks["E0"] == timedelta(seconds=100)
    for tier in PHASES:
        for phase, keys in [("D", MODES), ("E100", ("source", "target")), ("E0", ("source", "target"))]:
            if phase not in PHASES[tier]:
                continue
            for key in keys:
                for field in ("initial_bytes", "settled_bytes"):
                    values = [results[tier, phase, run][key][field] for run in (1, 2)]
                    print(tier, phase, key, field, values, "range", max(values) - min(values))
    print("Four distinct clusters. Two repeats per tier. Each base and boundary case matched.")


if __name__ == "__main__":
    main()
