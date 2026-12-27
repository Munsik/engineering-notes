"""Offline checks. No import from the collector and no calls to Elasticsearch."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PREF = "index.routing.allocation.include._tier_preference"
EXCL = "index.routing.allocation.exclude._name"
HOT, FULL, PART = "tier151-hot", "tier151-full", "tier151-part"
RESTORED = "tier151-restored"
NAMES = ",".join([HOT, FULL, PART])
# Independent checklist, fixed before capture. Compare multisets so duplicates fail.
ALL = [(HOT, "h1"), (FULL, "c1"), (PART, "f1"), (PART, "f2")]
SHORT = ALL[:2]
SAME = [(index, doc) for index in ("tier151-fsrc", "tier151-control", PART) for doc in ("f1", "f2")]
PHASES = ("normal", "missing", "retry", "recovered")


def check(ok, note):
    if not ok:
        raise ValueError(note)


def hits(data, expected):
    rows = data["hits"]
    check(rows["total"] == {"value": len(expected), "relation": "eq"}, rows["total"])
    check(data["timed_out"] is False, "search timeout")
    check(Counter((d["_index"], d["_id"], d["_source"]["entry"]) for d in rows["hits"]) ==
          Counter((i, k, k) for i, k in expected), rows)


def query(row, phase, api, mode):
    name = row["label"]
    exclude = {"bool": {"must_not": {"terms": {"_tier": ["data_frozen"]}}}}
    missing = phase in ("missing", "retry")
    allow = "false" if mode == "strict" else "true"
    if api == "dsl":
        path = "/" + NAMES + "/_search?request_cache=false&allow_partial_search_results=" + allow
        body = {"size": 20, "track_total_hits": True}
        if mode == "exclude":
            body["query"] = exclude
    else:
        path = "/_query?allow_partial_results=" + allow
        body = {"query": "FROM " + NAMES + " METADATA _index, _id | KEEP _index, _id, entry | LIMIT 20"}
        if mode == "exclude":
            body["filter"] = exclude
    check((row["method"], row["path"], row["body"]) == ("POST", path, body), name)
    data, status = row["response"], row["status"]
    if missing and mode == "strict":
        error = data.get("error", {})
        check(400 <= status < 600 and isinstance(error, dict) and "type" in error and
              "shard" in json.dumps(error).lower() and not ({"hits", "values"} & data.keys()), (name, data))
        return [status, error["type"], "no result"]
    check(status == 200 and "error" not in data, (name, status))
    partial = missing and mode != "exclude"
    expected = SHORT if missing or mode == "exclude" else ALL
    if api == "dsl":
        hits(data, expected)
        s = data["_shards"]
        check((s["total"], s["successful"], s["failed"]) == (3, 3 - int(partial), int(partial)), (name, s))
        if partial:
            check(len(s["failures"]) == 1 and s["failures"][0]["index"] == PART, (name, s))
        flags = {"failed": s["failed"], "skipped": s["skipped"]}
    else:
        check(data["is_partial"] is partial, (name, data.get("is_partial")))
        fields = [v["name"] for v in data["columns"]]
        check(sorted(fields) == sorted(["_index", "_id", "entry"]), (name, fields))
        positions = [fields.index(k) for k in ("_index", "_id", "entry")]
        check(Counter(tuple(v[i] for i in positions) for v in data["values"]) ==
              Counter((index, key, key) for index, key in expected), (name, data["values"]))
        flags = {"is_partial": partial}
    return [status, flags, len(expected), sorted(set(ALL) - set(expected))]


def verify(path):
    records = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
    labels = [r["label"] for r in records]
    check(labels[0] == "environment" and labels[-2:] == ["end", "removed"], "incomplete capture")
    by = {r["label"]: r for r in records}

    def response(name):
        return by[name]["response"]

    artifact = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                for p in ("capture.py", "verify.py", "input.json", "PLAN.md", "PLAN.ko.md")}
    env = records[0]
    check(env["files"] == artifact, "file mismatch")
    version = env["version"]
    check(version in ("9.5.5", "9.6.0") and env["image"] ==
          "docker.elastic.co/elasticsearch/elasticsearch:" + version, "image")
    check(int(env["cpu"]) == 10**9 and int(env["memory"]) == 3 * 1024**3, "container limits")
    check("xpack.searchable.snapshot.shared_cache.size=1gb" in env["args"], "cache")
    root = response("probe")
    check(root["cluster_uuid"] == response("end")["cluster_uuid"] and root["cluster_uuid"] not in ("_na_", ""),
          "cluster identity")
    check(root["version"]["number"] == response("end")["version"]["number"] == version, "version")
    license_info = response("license")["license"]
    check(license_info["type"] == "trial" and license_info["status"] == "active", "license")
    nodes = list(response("nodes")["nodes"].values())
    check(len(nodes) == 1 and nodes[0]["name"] == "tier151" and nodes[0]["version"] == version and
          nodes[0]["jvm"]["mem"]["heap_max_in_bytes"] == 1024**3 and
          ("data" in nodes[0]["roles"] or {"data_hot", "data_frozen", "data_cold"} <= set(nodes[0]["roles"])),
          "node settings")
    phases = [p + "." + api + "." + mode for p in PHASES
              for mode in ("open", "strict", "exclude") for api in ("dsl", "esql")]
    sequence = ["block.tier151-fsrc", "snapshot", "same.store", "same.docs"]
    for p in PHASES:
        if p == "missing":
            sequence += ["exclude", "close", "open", "explain"]
        if p == "recovered":
            sequence += ["clear", "green." + PART]
        sequence += [p + ".settings", p + ".before"] + [q for q in phases if q.startswith(p + ".")] + [p + ".after"]
    sequence += ["restore", "restored.docs", "blocked.write", "blocked.docs", "unblock",
                 "unblocked.settings", "create.r1", "restored.write", "policy", "stream",
                 "create.i1", "create.i2", "ilm.settings", "ilm.docs"]
    check([name for name in labels if name in sequence] == sequence, "trace order or duplicates")
    for row in records[1:-1]:
        tag = row["label"]
        check(row["start_ns"] <= row["end_ns"], tag)
        if tag in phases or tag in ("probe", "license", "blocked.write"):
            continue
        data = row["response"]
        check(row["status"] in (200, 201) and "non_json" not in data, tag)
        if isinstance(data, dict):
            check(not data.get("timed_out") and data.get("acknowledged", True) and
                  not data.get("_shards", {}).get("failed"), tag)
        if tag.startswith(("ready.", "green.")):
            check(data["status"] == "green", tag)
        if tag.startswith("create."):
            check(data["result"] == "created" and data["_id"] == tag.split(".")[1], tag)
    snap = response("snapshot")["snapshot"]
    check(snap["state"] == "SUCCESS" and sorted(snap["indices"]) == ["tier151-csrc", "tier151-fsrc"] and
          snap["shards"]["successful"] == 2, "snapshot")
    check(by["exclude"]["body"] == {EXCL: "tier151"} and by["clear"]["body"] == {EXCL: None}, "exclusion")
    explain = response("explain")
    check(explain["index"] == PART and explain["current_state"] == "unassigned" and
          any(item["decider"] == "filter" and item["decision"] == "NO"
              for n in explain["node_allocation_decisions"] for item in n["deciders"]), "allocation cause")
    for p in PHASES:
        outage = p in ("missing", "retry")
        for suffix in ("before", "after"):
            rows = response(p + "." + suffix)
            check(sorted((d["index"], str(d["shard"]), d["prirep"], d["state"]) for d in rows) ==
                  sorted((i, "0", "p", "UNASSIGNED" if outage and i == PART else "STARTED")
                         for i in (HOT, FULL, PART)), (p, rows))
        settings = response(p + ".settings")
        check(settings[PART]["settings"].get(EXCL) == ("tier151" if outage else None), p)
        for index, tier in [(HOT, "data_hot"), (FULL, "data_cold"), (PART, "data_frozen")]:
            st = settings[index]["settings"]
            check(st[PREF].split(",")[0] == tier and st["index.number_of_replicas"] == "0", (p, index))
    for name, source in ((FULL, "tier151-csrc"), ("tier151-control", "tier151-fsrc"), (PART, "tier151-fsrc")):
        st = response("normal.settings" if name == FULL else "same.settings")[name]["settings"]
        check(st["index.store.snapshot.index_name"] == source and
              st["index.store.snapshot.snapshot_uuid"] == snap["uuid"] and
              st.get("index.store.snapshot.partial", "false") == ("true" if name == PART else "false"), name)
    hits(response("same.docs"), SAME)
    store = {}
    for index in ("tier151-fsrc", "tier151-control", PART):
        s = response("same.store")["indices"][index]["primaries"]
        check(s["docs"]["count"] == 2 and s["store"]["size_in_bytes"] >= 0, index)
        store[index] = s["store"]["size_in_bytes"]
    for stage in ("cache.start", "cache.end"):
        cache, = response(stage)["nodes"].values()
        check(cache["shared_cache"]["size_in_bytes"] == 1024**3, stage)
    results = {name: query(by[name], *name.split(".")) for name in phases}
    check(by["restore"]["body"]["indices"] == "tier151-fsrc" and
          response("restore")["snapshot"]["shards"]["successful"] == 1, "restore")
    regular = response("restored.settings")[RESTORED]["settings"]
    check(regular[PREF] == "data_hot" and "index.store.snapshot.snapshot_uuid" not in regular, "regular")
    copies = [(i, k) for i in (RESTORED, PART) for k in ("f1", "f2")]
    hits(response("restored.docs"), copies)
    check(by["block.tier151-fsrc"]["body"] == {"index.blocks.write": True} and
          response("same.settings")["tier151-fsrc"]["settings"]["index.blocks.write"] == "true" and
          regular.get("index.blocks.write") == "true", "write block inheritance")
    check(by["blocked.write"]["status"] == 403 and
          response("blocked.write")["error"]["type"] == "cluster_block_exception" and
          all(by["blocked.write"][k] == by["create.r1"][k] for k in ("body", "method", "path")),
          "write blocked before clearing")
    hits(response("blocked.docs"), copies)
    check(by["unblock"]["body"] == {"index.blocks.write": None} and
          response("unblocked.settings")[RESTORED]["settings"].get("index.blocks.write", "false") == "false",
          "block cleared only on the restored index")
    hits(response("restored.write"), copies + [(RESTORED, "r1")])
    check(labels.count("steps") == labels.count("backing") > 0, "ILM polls")
    ds = response("backing")["data_streams"][0]["indices"]
    old = response("create.i1")["_index"]
    frozen = ds[0]["index_name"]
    check(len(ds) == 2 and old == response("create.i2")["_index"] and frozen == "partial-" + old and
          ds[1]["index_name"].endswith("-000002"), "rollover")
    done = response("steps")["indices"][frozen]
    check(done["phase"] == "frozen" and done["step"] == "complete" and done["policy"] == "tier151-ilm" and
          response("ilm.settings")[frozen]["settings"]["index.store.snapshot.partial"] == "true", "ILM")
    hits(response("ilm.docs"), [(frozen, "i1"), (frozen, "i2")])
    times = {n: round((by[n]["end_ns"] - by[n]["start_ns"]) / 1e6, 3) for n in labels
             if n in ("snapshot", "restore") or n.startswith("mount.")}
    times["first_create_to_observed_ilm"] = round((by["backing"]["end_ns"] - by["create.i1"]["start_ns"]) / 1e6, 3)
    return {"file": path.name, "version": version, "cluster_uuid": root["cluster_uuid"],
            "image_id": env["image_id"], "primary_bytes": store, "elapsed_ms": times, "queries": results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("files", type=Path, nargs="+")
    paths = parser.parse_args().files
    results = [verify(path) for path in paths]
    check(len({r["cluster_uuid"] for r in results}) == len(results), "reused cluster")
    print(json.dumps(results, indent=2))
    if len(results) == 1:
        print("Single capture checked. Replication pending.")
        return
    check(Counter(r["version"] for r in results) == {"9.5.5": 2, "9.6.0": 2}, "need two runs per version")
    for version in ("9.5.5", "9.6.0"):
        a, b = [r for r in results if r["version"] == version]
        check(a["image_id"] == b["image_id"], "image drift")
        check(a["queries"] == b["queries"], "response variation, review required")
        diff = {metric: {key: round(b[metric][key] - value, 3) for key, value in a[metric].items()}
                for metric in ("elapsed_ms", "primary_bytes")}
        print(json.dumps({"version": version, "run2_minus_run1": diff}))


if __name__ == "__main__":
    main()
