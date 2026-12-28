"""Read-only verification. No cluster or third-party dependency required."""
from pathlib import Path
from collections import Counter
import json, gzip, hashlib

BASE = Path(__file__).resolve().parent
if not __debug__:
    raise SystemExit("Assertions must be enabled")


def paths(properties, prefix=""):
    for name, field in properties.items():
        path = prefix + name
        yield path
        for kind in ("properties", "fields"):
            yield from paths(field.get(kind, {}), path + ".")


def digest(obj):
    return hashlib.sha256(json.dumps(obj).encode()).hexdigest()


def check(folder):
    def read(name):
        return json.loads((folder / (name + ".json")).read_text())

    def stat(reply):
        node, = reply["nodes"].values()
        return node["indices"]["mappings"]["total_estimated_overhead_in_bytes"]

    with gzip.open(folder / "raw.jsonl.gz") as stream:
        records = [json.loads(line) for line in stream]
    replies = [r[-1] for r in records]
    env = read("environment")
    assert [env[key] for key in ("cluster", "license", "node")] == replies[:3]
    assert replies[0]["version"]["number"] == "9.5.5"
    assert replies[1]["license"] == {"status": "active", "type": "basic"}
    node, = replies[2]["nodes"].values()
    assert node["os"]["allocated_processors"] == 1
    assert node["jvm"]["mem"]["heap_max_in_bytes"] == 2**30
    for method, path, body, status, reply in records:
        if method != "DELETE" and not path.startswith("/lab-limit-standard/_doc"):
            assert status in (200, 201), path
        assert not reply.get("timed_out", False) and not reply.get("is_partial", False)
        if "_shards" in reply:
            assert reply["_shards"]["failed"] == 0
    a = read("exp_a_field_count")
    assert [r["fields"] for r in a] == [100, 1000, 5000, 20000, 50000]
    for i, row in enumerate(a):
        j = 6 + 10 * i
        n = row["fields"]
        idx = "lab-fields-" + str(n)
        assert replies[j+1]["_id"] != replies[j+2]["_id"]
        assert records[j+1][2] == records[j+2][2]
        assert len(replies[j+4][idx]["mappings"]["properties"]) == n + 1
        assert len(json.dumps(replies[j+4])) == row["mapping_json_bytes"]
        assert stat(replies[j+3])-stat(replies[j]) == row["estimated_overhead_delta_bytes"]
        before, after = (next(iter(replies[k]["nodes"].values()))["indices"]["mappings"]["total_count"] for k in (j, j+3))
        assert 1024*(after-before) == row["estimated_overhead_delta_bytes"]
        if n == 50000:
            print(folder.name, "node counts", before, after, "delta KiB", after-before)
    assert [records[i][3] for i in (56, 60, 68)] == [400, 201, 201]
    assert len({records[i][2] for i in (56, 60, 68)}) == 1
    assert "Limit of total fields [1000]" in replies[56]["error"]["reason"]
    idx = "lab-limit-logsdb"
    limits = replies[63][idx]["defaults"]["index"]["mapping"]["total_fields"]
    assert limits == {"limit": "1000", "ignore_dynamic_beyond_limit": "true"}
    mapped = list(paths(replies[64][idx]["mappings"]["properties"]))
    expected = {"@timestamp", "attr", "message", "message.keyword"}
    expected.update(f"attr.k{i:04d}{s}" for i in range(498) for s in ("", ".keyword"))
    assert mapped == read(idx+"-paths") and set(mapped) == expected and len(mapped) == 1000
    hit, = replies[62]["hits"]["hits"]
    assert hit["_id"] == replies[60]["_id"]
    assert set(hit["_ignored"]) == {f"attr.k{i:04d}" for i in range(498, 1200)}
    assert len(hit["_ignored"]) == 702 and replies[61]["count"] == 0
    assert replies[68]["failure_store"] == "used" and replies[68]["_index"].startswith(".fs-lab-limit-fs-")
    assert replies[70]["values"][0][0] == "document_parsing_exception"
    assert len({records[i][2] for i in (81, 90, 101)}) == 1
    for j, tail, accepted, match in [(81, "object-default-limit", 123, 0),
                                     (90, "object-logsdb", 2000, 0), (101, "flattened", 2000, 1)]:
        idx = "lab-uuid-" + tail
        data = read(idx)
        items = [item["create"] for item in replies[j]["items"]]
        assert len(items) == 2000 and all(t["_index"] == idx for t in items)
        assert len({t["_id"] for t in items}) == 2000
        assert Counter(t["status"] for t in items) == Counter({201: accepted, 400: 2000-accepted})
        assert all(t["_shards"]["failed"] == 0 if t["status"] == 201 else
                   "Limit of total fields [1000]" in t["error"]["reason"] for t in items)
        assert items[-1] == data["last"]
        k = j+1 if accepted == 123 else j+3
        assert list(paths(replies[k][idx]["mappings"]["properties"])) == read(idx+"-paths")
        assert [replies[k+i]["count"] for i in (1, 2)] == [1, match]
        if accepted == 123:
            assert items[-1]["status"] == 400
            continue
        key = "60fa86a0-2a1a-5cd0-b989-5415e76c808b"
        by_id = {"ids": {"values": [items[-1]["_id"]]}}
        term = {"term": {"monitoring.dataset."+key+".events": 570}}
        for delta, q, tag, count in [(1, by_id, "id", 1),
                                     (2, {"bool": {"filter": [by_id, term]}}, "id_and_term", match)]:
            assert records[j+delta][2] == digest({"query": q, "fields": ["_ignored"], "size": 1})
            hits = replies[j+delta]["hits"]
            assert hits == data[tag] and hits["total"] == {"value": count, "relation": "eq"}
            assert [h["_id"] for h in hits["hits"]] == [items[-1]["_id"]]*count
        last = data["id"]["hits"][0]
        assert last["_source"]["monitoring"]["dataset"][key]["events"] == 570
        if tail == "object-logsdb":
            assert {"monitoring.dataset."+k for k in last["_source"]["monitoring"]["dataset"]} == set(last["_ignored"])
    for i, suffix, n in [(113, "default", 37), (121, "subobjects-false", 30)]:
        idx = "lab-ecs-"+suffix
        fields = list(paths(replies[i][idx]["mappings"]["properties"]))
        assert fields == read(idx+"-paths") and len(fields) == n and replies[i+1]["count"] == 1
    print(folder.name, "A–D verified, 6000 bulk items")
    return replies[0]["cluster_uuid"], env["image"], [r[2] for r in records if "/_search" not in r[1]]


if __name__ == "__main__":
    first, second = [check(BASE / name) for name in ("run1", "run2")]
    assert first[0] != second[0] and first[1:] == second[1:]
    print("Two independent clusters, same image and inputs except returned-ID queries.")
