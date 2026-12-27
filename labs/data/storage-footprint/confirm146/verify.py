"""Offline verification. Generates no requests and never edits captured files."""
from collections import Counter
from itertools import islice
from pathlib import Path
from statistics import median
import argparse
import gzip
import json
import re

from inputs import (BASIC, BOUNDARIES, CONFIG, DATA, DOC, FID, LAB, LIMIT, PROPS, QUERIES,
                    SHARDS, SIZES, VERSIONS, generator, order, require, sha, sources, template)


def load(path):
    return json.loads(path.read_text())


def lines(folder, key):
    with gzip.open(folder / (key + ".jsonl.gz"), "rt") as f:
        for line in f:
            row = json.loads(line)
            tag = row["label"]
            data = row["response"]
            allowed = tag.startswith(("license-", "built-in-")) or tag in ("hidden", "original-auto", "original-on") or (
                tag.startswith("bound-") and tag.split("-")[-1].isdigit())
            require(row["status"] in (200, 201) or (allowed and row["status"] in (400, 404, 503)), tag)
            require(row["ns"] > 0, tag)
            if "_shards" in data:
                require(data["_shards"]["failed"] == 0, tag)
            require(not data.get("timed_out", False) and data.get("acknowledged", True) is True, tag)
            if tag != "phrase-bulk" and not tag.startswith("bulk-"):
                body = row["body"]
                expected = json.dumps(body).encode() if body is not None else b""
                require((len(expected), sha(expected)) == (row["length"], row["sha256"]), tag)
            yield row


def rows(folder, key):
    raw = list(lines(folder, key))
    index = {r["label"]: r for r in raw}
    require(len(raw) == len(index), "repeated label")
    return index


def env(folder, tier, version):
    info = load(folder / "environment.json")
    require(info["tier"] == tier and info["version"] == version, info)
    require(info["docker_cpu"] == "1000000000" and info["docker_mem"] == "3221225472", info)
    require(load(folder / "removed.json")["removed"] is True, "cleanup")
    log = rows(folder, "node")
    meta = log["identity"]["response"]
    require(meta["version"]["number"] == version and meta["cluster_uuid"] not in ("", "_na_"), meta)
    licenses = [r["response"] for k, r in log.items() if k.startswith("license-")]
    require(licenses[-1]["license"] == {"type": tier, "status": "active"}, licenses)
    cluster = log["cluster"]["response"]
    require(cluster["number_of_nodes"] == 1 and cluster["status"] in ("yellow", "green"), cluster)
    jvm, = log["jvm"]["response"]["nodes"].values()
    require(jvm["jvm"]["mem"]["heap_max_in_bytes"] == 1024**3, jvm)
    return {"cluster": meta["cluster_uuid"], "image_id": info["image_id"], "build": meta["version"],
            "runtime": jvm, "client": info["client"], "license_checks": len(licenses)}


def effective(log, key, idx=None):
    entry = log[key + "-settings"]["response"]
    index, = entry
    require(idx is None or idx == index, key)
    return {**entry[index].get("defaults", {}), **entry[index]["settings"]}


def source_mode(values):
    return values["index.mapping.source.mode"].lower()


def detect_host(mapping):
    props = mapping.get("properties", {})
    return props.get("host.name", props.get("host", {}).get("properties", {}).get("name", {})).get("type")


def checks(folder, tier, version):
    log = rows(folder, "checks")
    result = {}
    for cfg in FID:
        key = "plain-" + cfg
        create = log[key]
        require(create["body"] == {"settings": {**SHARDS, **({} if cfg == "std" else CONFIG[cfg])},
                                    "mappings": {"properties": PROPS}}, key)
        require(create["status"] == 200 and create["response"]["acknowledged"], key)
        settings = effective(log, key, key)
        require(settings["index.mode"] == CONFIG[cfg]["index.mode"], key)
        mode = source_mode(settings)
        require(log[key + "-write"]["body"] == BASIC and log[key + "-write"]["status"] == 201, key)
        doc = log[key + "-get"]["response"]
        if tier == "basic":
            require(not create["warnings"], create["warnings"])
            require(mode == ("columnar_stored" if cfg == "columnar" else "stored"), (key, mode))
            if cfg == "columnar":
                require(doc["route"] == BASIC["route"] and doc["service.name"] == "red" and "service" not in doc, doc)
            else:
                require(doc == BASIC, doc)
        else:
            require(mode == ("stored" if cfg == "std" else "synthetic"), (key, mode))
        result[key] = {"mode": mode, "source": doc, "warning": create["warnings"]}
    for key in ("direct-control", "template-index", "template-ds", "logs-footprint-default"):
        st = effective(log, key)
        mapping, = log[key + "-mappings"]["response"].values()
        host = detect_host(mapping["mappings"])
        stream = key in ("template-ds", "logs-footprint-default")
        require(st["index.mode"] == "logsdb", key)
        require(st["index.sort.field"] == (["host.name", "@timestamp"] if stream else ["@timestamp"]), (key, st["index.sort.field"]))
        if stream:
            require(st["index.sort.order"] == ["asc", "desc"], key)
        require(host == (None if key == "template-index" else "keyword"), (key, host))
        result[key] = {"host": host, "sort": st["index.sort.field"], "order": st["index.sort.order"]}
    if tier == "trial":
        old = load(LAB / "results" / version / "fidelity.json")
        require(old["input"] == DOC, "fidelity fixture")
        for cfg in FID:
            key = "fid-" + cfg
            require(log[key + "-write"]["body"] == DOC and log[key + "-write"]["status"] == 201, key)
            require(effective(log, key)["index.mode"] == CONFIG[cfg]["index.mode"], key)
            hit, = log[key + "-search"]["response"]["hits"]["hits"]
            require(hit["_id"] == log[key + "-write"]["response"]["_id"], key)
            raw = hit["_source"]
            require(raw == old[cfg] and list(raw) == list(old[cfg]), (key, raw))
            result[key] = {"top_keys": list(raw), "matches_previous": True}
    return result


def console(folder):
    log = rows(folder, "console")

    def data(k):
        return log[k]["response"]

    def defaults(key, field):
        head, = data(key).values()
        mapping, = head["mappings"][field]["mapping"].values()
        return mapping

    def row(key):
        result = data(key)
        record, = result["values"]
        return dict(zip([c["name"] for c in result["columns"]], record, strict=True))

    for mode in ("columnar", "standard"):
        definition = defaults(mode + "-defaults", "message")
        require(definition["index_options"] == ("docs" if mode == "columnar" else "positions"), definition)
        require(data(mode + "-term")["hits"]["total"]["value"] == int(mode == "columnar"), mode)
        typed = row(mode + "-query")
        require(typed["n"] is None, typed)
        if mode == "columnar":
            require(typed["tag"] == "abcdefghijklmnopqrstuvwxyz" and definition["norms"] is False, typed)
        else:
            require(typed["tag"] is None and sorted(typed["_ignored"]) == ["n", "tag"], typed)
    require(log["hidden"]["status"] == 400 and "n._on_failure" in str(data("hidden")), "hidden column")
    require("_on_failure" not in str(data("mapping")), "internal mapping")
    hit, = data("fields")["hits"]["hits"]
    require(not hit.get("fields"), hit)
    expected = {"original-auto": 201, "original-on": 400}
    for k, status in expected.items():
        require(log[k]["status"] == status and log[k]["body"]["tag"] == "x" * 33000, (k, log[k]["status"]))
    require(data("original-count")["count"] == 0, "indexed oversize count")
    details = data("phrase-bulk")
    require(details["errors"] is False and [x["index"]["status"] for x in details["items"]] == [201, 201], details)
    require(data("phrase-get")["_source"]["n"] == "not-a-number", "malformed source")
    for field in ("message", "raw"):
        d = defaults("phrase-defaults", field)
        require(d["norms"] is False and d["index_options"] == "docs" and d["index"] == (field == "message"), d)
        item, = data("phrase-" + field)["hits"]["hits"]
        require(item["_id"] == "1", item)
        if field == "raw":
            require(item["_score"] == 1, item)
    require(data("raw-term")["hits"]["total"]["value"] == 2, "raw term")
    require(row("phrase-query")["_id"] == "1", "phrase ES|QL")
    statuses = {}
    for flag, expected_mapping in BOUNDARIES.items():
        key = "bound-" + flag
        require(log[key]["body"]["mappings"]["properties"]["tag"] == expected_mapping, key)
        codes = []
        for n in SIZES:
            one = log[f"{key}-{n}"]
            require(one["body"] == {"tag": "x" * n}, key)
            status = one["status"]
            require(status in (201, 400), key)
            if status == 400:
                reason = str(one["response"]["error"])
                require("32766" in reason or "immense term" in reason.lower(), (key, reason[:300]))
            if flag.startswith("on-"):
                require(status == (201 if n <= 32766 else 400), (key, n, status))
            codes.append(status)
        require(data(key + "-count")["count"] == codes.count(201), key)
        statuses[flag] = codes
    return {"status_by_bytes": statuses, "sizes": SIZES, "old_requests": expected,
            "auto_equals_off": {k: statuses["auto-" + k] == statuses["off-" + k] for k in ("ten", "none")}}



def expectations(ds):
    """Regenerate with the original generator. Do not use the capture serializer."""
    it = generator().gen(seed=42, **DATA[ds])
    chunks, hosts, errors, payments, timeouts = [], Counter(), set(), 0, 0
    pool = set()
    doc_bytes = message_bytes = 0
    while True:
        group = list(islice(it, LIMIT))
        if not group:
            break
        require(len(group) == LIMIT, ds)
        parts = []
        for obj in group:
            wire = json.dumps(obj, separators=(",", ":"))
            parts.extend(['{"create":{}}', wire])
            doc_bytes += len(wire.encode())
            message_bytes += len(obj["message"].encode())
            pool.add(obj["host"]["name"])
            payments += int(obj["service"]["name"] == "payment")
            timeouts += int(obj["message"].startswith("timeout "))
            if obj["log"]["level"] == "ERROR":
                errors.add(obj["trace"]["id"])
            if obj["@timestamp"] >= "2026-11-01T00:30:00.000Z":
                hosts[obj["host"]["name"]] += 1
        encoded = ("\n".join(parts) + "\n").encode()
        chunks.append((len(encoded), sha(encoded)))
    require(sum(hosts.values()) == max(0, DATA[ds]["n"] - 180_000), ds)
    return dict(chunks=chunks, term_count=payments, match_message=timeouts, errors=errors,
                host_total=len(pool), message_bytes=message_bytes, doc_bytes=doc_bytes,
                range_docs=sum(hosts.values()), top=sorted(hosts.items(), key=lambda x: (-x[1], x[0]))[:10])


def check_search(r, name, expected):
    d = r["response"]
    require(r["body"] == QUERIES[name] and r["path"].endswith("/_search?request_cache=false"), name)
    require(d["timed_out"] is False and d["_shards"]["successful"] == 1 and d["took"] >= 0, name)
    if name in ("term_count", "match_message"):
        require(d["hits"]["total"] == {"value": expected[name], "relation": "eq"}, (name, d["hits"]["total"]))
    elif name == "range_terms_agg":
        agg = d["aggregations"]["h"]
        buckets = [(b["key"], b["doc_count"]) for b in agg["buckets"]]
        require(buckets == expected["top"] and sum(n for _, n in buckets) + agg["sum_other_doc_count"] == expected["range_docs"], buckets)
    else:
        ids = set()
        for hit in d["hits"]["hits"]:
            src = hit["_source"]
            require(src.get("log.level", src.get("log", {}).get("level")) == "ERROR", "wrong level")
            ids.add(src.get("trace.id", src.get("trace", {}).get("id")))
        require(len(d["hits"]["hits"]) == len(ids) == 100 and ids <= expected["errors"], name)
    return r["ns"] / 1_000_000, d["took"]


def stats(values):
    return {"min": min(values), "median": median(values), "max": max(values)}


def matrix(folder, key, run, ds, cfg, spec, elapsed, old):
    stream = f"sf-{cfg}-{ds}-r{run}"
    labels = ["template", "stream", "stream-lookup", "active-settings", "active-mappings", "start-cpu"]
    labels += [f"bulk-{i}" for i in range(len(spec["chunks"]))]
    labels += ["refresh", "end-cpu", "before-flush", "before", "merge", "after-flush", "after", "disk"]
    labels += [f"{q}-{i}" for q in QUERIES for i in range(18)] + ["drop", "drop-template"]
    log, times, accepted = {}, {name: [] for name in QUERIES}, 0
    for label, r in zip(labels, lines(folder, key), strict=True):
        require(label == r["label"], (key, label, r["label"]))
        if label == "stream-lookup":
            entry, = r["response"]["data_streams"]
            idx, = entry["indices"]
            index = idx["index_name"]
            require(entry["name"] == stream and index.startswith(".ds-" + stream + "-"), key)
        if label.startswith("bulk-"):
            data = r["response"]
            require(r["path"].startswith("/" + stream + "/_bulk?"), label)
            require((r["length"], r["sha256"]) == spec["chunks"][int(label.split("-")[1])], (key, label))
            require(data["errors"] is False and len(data["items"]) == LIMIT, label)
            for item in data["items"]:
                result = item["create"]
                require(result["status"] == 201 and result["result"] == "created" and result["_index"] == index and
                        result["_shards"]["failed"] == 0 and "error" not in result, (key, label, result))
                accepted += 1
        elif label.rsplit("-", 1)[0] in QUERIES:
            query = label.rsplit("-", 1)[0]
            require(r["path"].startswith("/" + stream + "/"), label)
            times[query].append(check_search(r, query, spec))
        else:
            log[label] = r
    n = DATA[ds]["n"]
    require(accepted == n == old["docs"] and elapsed > 0, key)
    require(log["template"]["body"] == template(ds, cfg, stream), key)
    for x in ("stream", "template", "drop", "drop-template"):
        require(log[x]["response"]["acknowledged"] is True, x)
    for x in ("before-flush", "after-flush", "refresh", "merge", "disk"):
        require(log[x]["response"]["_shards"]["successful"] == 1, x)
    require(log["merge"]["path"] == "/" + index + "/_forcemerge?max_num_segments=1", key)
    st = effective(log, "active", index)
    require([st[k] for k in SHARDS] == ["1", "0"] and st["index.refresh_interval"] == "30s", key)
    for field, expected in old["effective"].items():
        require(str(st[field]).lower() == str(expected).lower(), (key, field, st[field], expected))
    before, after = (log[x]["response"]["indices"][index]["primaries"] for x in ("before", "after"))
    require(before["docs"]["count"] == after["docs"]["count"] == n, key)
    require(before["segments"]["count"] >= 1 and after["segments"]["count"] == 1, key)
    store = after["store"]["size_in_bytes"]
    disk = log["disk"]["response"][index]
    require(store == disk["store_size_in_bytes"] and store > 0, key)
    structures = Counter()
    by_field = {}
    for field, values in disk["fields"].items():
        by_field[field] = values["total_in_bytes"]
        structures["inverted_index"] += values["inverted_index"]["total_in_bytes"]
        for attr in ("stored_fields", "doc_values", "points", "norms"):
            structures[attr] += values.get(attr + "_in_bytes", 0)
    cpus = [next(iter(log[x + "-cpu"]["response"]["nodes"].values()))["process"]["cpu"]["total_in_millis"]
            for x in ("start", "end")]
    cpu = cpus[1] - cpus[0]
    require(cpu > 0, key)
    return dict(docs=n, before=before["store"]["size_in_bytes"], after=store, bytes_per_doc=store/n,
                before_segments=before["segments"]["count"], cpu_ms_1k=cpu*1000/n, docs_s=n*1e9/elapsed,
                structures=dict(structures), top_fields=sorted(by_field.items(), key=lambda x: -x[1])[:8],
                query_ms={q: {"client": stats([t for t, _ in values[3:]]), "server": stats([t for _, t in values[3:]])}
                          for q, values in times.items()})


def archive(dest):
    start = load(dest / "start.json")
    require(start["sources"] == sources(), "different plan or inputs")
    raw = load(dest / "complete.json")
    actual = {str(p.relative_to(dest)): sha(p.read_bytes()) for p in dest.rglob("*")
              if p.is_file() and p != dest / "complete.json"}
    require(actual == raw["files"], "artifact changed")
    return start


def percent(num, den):
    return 100 * (num / den - 1)


def pair_matrix(dest, version):
    pair, drift, warn, counts = {}, {}, [], {}
    old = []
    for run in (1, 2):
        path = LAB / "results" / version / f"raw_run{run}.jsonl"
        lines_ = [json.loads(line) for line in path.read_text().splitlines()]
        old.append({(r["dataset"], r["config"]): r for r in lines_})
        require(len(lines_) == len(old[-1]) == 20, path.name)
    elapsed = [load(folder / "ingest-ns.json") for folder in dest]
    for i, wall in enumerate(elapsed, 1):
        require(list(wall) == [d + "-" + c for d, c in order(i)], "execution order")
    for ds in DATA:
        exp = expectations(ds)
        counts[ds] = {k: v for k, v in exp.items() if k not in ("chunks", "errors")}
        counts[ds]["error_docs"] = len(exp["errors"])
        counts[ds]["payload_bytes"] = sum(n for n, _ in exp["chunks"])
        if ds == "hicard" and exp["host_total"] != 49884:
            warn.append([ds, "observed host cardinality differs from article"])
        for cfg in CONFIG:
            key = ds + "-" + cfg
            both = pair[key] = [matrix(folder / "trial", key, i+1, ds, cfg, exp, elapsed[i][key], old[i][ds, cfg])
                                for i, folder in enumerate(dest)]
            new = [x["after"] for x in both]
            prior = [x[ds, cfg]["store_after_fm"] for x in old]
            change = drift[key] = {"round2_vs_1_pct": percent(new[1], new[0]),
                                   "vs_old_round_pct": [percent(a, b) for a, b in zip(new, prior)],
                                   "old_bytes": prior}
            if any(abs(v) > 1 for v in (change["round2_vs_1_pct"], *change["vs_old_round_pct"])):
                warn.append([key, "withdraw within-1% repeatability"])
    budget, ordering = {}, {}
    for ds in DATA:
        logs = pair[ds + "-logsdb"]
        for cfg in ("std", "std-bc"):
            base = pair[ds + "-" + cfg]
            key = ds + "-vs-" + cfg
            budget[key] = [{"saving_pct": -percent(a["after"], b["after"]),
                            "double_ratio": 2 * a["after"] / b["after"]} for a, b in zip(logs, base)]
            if ds == "base" and version == "9.6.0" and any(
                b["double_ratio"] >= 1 if cfg == "std" else b["double_ratio"] <= 1 for b in budget[key]):
                warn.append([key, "withdraw doubled retention conclusion"])
        if any(a["saving_pct"] <= b["saving_pct"] for a, b in zip(budget[ds+"-vs-std"], budget[ds+"-vs-std-bc"])):
            warn.append([ds, "withdraw baseline ranking"])
        for cfg in ("std-bc", "std-syn", "logsdb", "columnar"):
            for metric in ("cpu_ms_1k", "docs_s", *QUERIES):
                def value(r):
                    return r[metric] if metric in r else r["query_ms"][metric]["client"]["median"]
                diffs = [value(a)-value(b) for a, b in zip(pair[ds+"-"+cfg], pair[ds+"-std"])]
                key = f"{ds}/{cfg}/{metric}"
                ordering[key] = {"candidate_minus_std": diffs, "tie_or_reversal": diffs[0] * diffs[1] <= 0}
    return {"expected": counts, "per_round": pair, "drift": drift, "baseline_comparison": budget,
            "order_check": ordering, "review": warn}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    args = parser.parse_args()
    dest = [args.first, args.second]
    left, right = map(archive, dest)
    phase, version = left["phase"], left["version"]
    require(version in VERSIONS and phase in ("checks", "matrix"), left)
    require((left["run"], right["run"], right["phase"], right["version"]) == (1, 2, phase, version), right)
    tiers = ("basic", "trial") if phase == "checks" else ("trial",)
    result = {"version": version, "phase": phase, "environment": {}}
    clusters = set()
    for tier in tiers:
        pair = [env(folder / tier, tier, version) for folder in dest]
        for x in pair:
            require(x["cluster"] not in clusters, "cluster reused")
            clusters.add(x["cluster"])
        for key in ("image_id", "build", "client", "runtime"):
            require(pair[0][key] == pair[1][key], (tier, key))
        result["environment"][tier] = pair
    if phase == "checks":
        for tier in tiers:
            pair = [checks(folder / tier, tier, version) for folder in dest]
            require(pair[0] == pair[1], (tier, "rounds differ"))
            result[tier] = pair[0]
        if version == "9.6.0":
            pair = [console(folder / "trial") for folder in dest]
            require(pair[0] == pair[1], "console rounds differ")
            result["console"] = pair[0]
    else:
        result["matrix"] = pair_matrix(dest, version)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
