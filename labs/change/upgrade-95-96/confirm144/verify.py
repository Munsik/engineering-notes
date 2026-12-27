"""Offline checks of the two same-volume upgrades. No data is sent."""
from pathlib import Path
from collections import defaultdict
import json, re

if not __debug__:
    raise SystemExit("Keep assertions on")
base = Path(__file__).resolve().parent
ILM, DSL, NONE = "Index Lifecycle Management", "Data stream lifecycle", "Unmanaged"


def commands(text):
    data = defaultdict(list)
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("### "):
            req = line[4:].split("?")[0]
            reply = lines[i+1]
            if reply.startswith("{"):
                data[req].append(json.loads(reply))
            else:
                data[req].append(reply)
    return dict(data)


def streams(reply):
    return {s["name"]: ([i["managed_by"] for i in s["indices"]], s["next_generation_managed_by"])
            for s in reply["data_streams"]}


def environment(text, version):
    image, bodies = text.split("\n", 1)
    assert re.fullmatch(r"sha256:[a-f0-9]{64}", image)
    values = []
    while bodies.strip():
        bodies = bodies.lstrip()
        value, end = json.JSONDecoder().raw_decode(bodies)
        values.append(value)
        bodies = bodies[end:]
    info, license, nodes = values
    assert info["version"]["number"] == version
    assert license["license"] == {"status": "active", "type": "basic"}
    node, = nodes["nodes"].values()
    assert node["os"]["allocated_processors"] == 1
    assert node["jvm"]["mem"]["heap_max_in_bytes"] == 2**30
    assert all(node["settings"]["xpack"][k]["enabled"] == "false" for k in ("security", "ml"))
    return info["cluster_uuid"], image


def verify(folder):
    def text(name):
        return (folder/name).read_text()

    def read(name):
        return json.loads(text(name+".json"))

    def get(name):
        return commands(text(name+".txt"))

    uuid, old = environment(text("9.5.7-env.txt"), "9.5.7")
    same, new = environment(text("9.6.0-env.txt"), "9.6.0")
    assert uuid == same and old != new
    fixture = get("957-fixtures")
    assert fixture["PUT /_ingest/pipeline/notes-big"] == ["200"]
    for values in fixture.values():
        for v in values:
            if isinstance(v, dict):
                assert "error" not in v and not v.get("_shards", {}).get("failed", 0)
    report = text("957-precheck.txt")
    for key in ("notes-tsds-metrics", "notes-tsds-ilmpinned", "notes-tsds-unmanaged",
                "notes-tsds-preferfalse", "notes-lookup:", "notes-lookup2:", "notes-big:", "notes-vec:"):
        assert key in report
    a, b, c = get("957-state"), get("960-state"), get("960-after")
    for phase in (a, b):
        check, = phase["GET /_migration/deprecations"]
        assert check == dict(cluster_settings=[], node_settings=[], templates={},
                             index_settings={}, data_streams={}, ilm_policies={})
    pre = streams(read("before"))
    post = streams(read("upgraded"))
    custom = "notes-tsds-preferfalse"
    default = "notes-tsds-metrics"
    pinned = "notes-tsds-ilmpinned"
    unmanaged = "notes-tsds-unmanaged"
    assert pre == {default: ([ILM], ILM), pinned: ([ILM], ILM), custom: ([ILM], ILM),
                   unmanaged: ([NONE], NONE), "notes-ds-standard": ([NONE], NONE)}
    assert post == {**pre, default: ([ILM], DSL), custom: ([DSL], DSL), unmanaged: ([DSL], DSL)}
    for name in pre:
        def first(stage):
            stream, = (v for v in read(stage)["data_streams"] if v["name"] == name)
            return stream["indices"][0]["index_name"]
        assert first("before") == first("upgraded")
    first = streams(c["GET /_data_stream/notes-tsds-metrics,notes-tsds-ilmpinned"][0])
    assert first == {default: ([ILM, DSL], DSL), pinned: ([ILM, ILM], ILM)}
    for setting in get("957-preferfalse")["PUT /_cluster/settings"]:
        assert setting["status"] == 400 and "not recognized" in setting["error"]["reason"]
    for key in ("disable", "reenable", "reset"):
        assert read(key)["acknowledged"] is True
    assert streams(read("disabled"))[custom] == ([ILM], ILM)
    assert streams(read("restored")) == streams(read("reenabled"))
    assert streams(read("reenabled"))[custom] == ([DSL], DSL)
    assert streams(read("reenabled"))[default] == ([ILM, DSL, ILM], DSL)
    assert a["POST /_ilm/move/notes-lookup"] == [{"acknowledged": True}]
    assert text("move.log").strip().split()[-1] == "404"
    ttl = "GET /notes-lookup2,notes-plain-ttl/_ilm/explain"
    for key in ("notes-lookup2", "notes-plain-ttl"):
        assert get("957-ttl")[ttl][0]["indices"][key]["managed"] is True
        assert b[ttl][0]["indices"][key]["managed"] == (key == "notes-plain-ttl")
    for req in ("POST /notes-lookup2/_ilm/retry", "POST /_ilm/move/notes-lookup2"):
        err, = c[req]
        assert err["status"] == 400 and "lookup index" in err["error"]["reason"]
    rows = [tuple(map(int, s.split())) for s in text("poll.log").splitlines()]
    assert rows[0][0] < 720 <= rows[-1][0] <= 900
    assert all(x[0] < y[0] for x, y in zip(rows, rows[1:]))
    assert all(pair[1:] == (200, 200) for pair in rows[:-1])
    assert rows[-1][1:] == (404, 200)
    for stage in (a, b, c):
        assert stage["POST /_ingest/pipeline/notes-big/_simulate"] == [{"docs": [{"doc": {"_source": {"msg": "ok"}}}]}]
    for key in ("notes-big2", "notes-big"):
        err = c["PUT /_ingest/pipeline/"+key][0]
        assert err["status"] == 400 and "request body" in err["error"]["reason"]
    assert c["PUT /_ingest/pipeline/notes-big"][1]["acknowledged"]
    assert text("counts.txt").split() == ["23", "18"]
    assert all(v["acknowledged"] for v in c["PUT /_cluster/settings"])
    err, = c["PUT /_ingest/pipeline/notes-new"]
    assert err["status"] == 400 and "maximum number of pipelines [23]" in err["error"]["reason"]
    assert c["PUT /_ingest/pipeline/notes-small"][0]["acknowledged"]
    binary = "P4AAAEAAAABAQAAA"
    vector = [1., 2., 3.]
    for stage, expected in [(a, {"1": [binary], "2": vector}), (b, {"1": vector, "2": vector}),
                            (c, {"1": [binary], "2": [binary]})]:
        hits = stage["POST /notes-vec/_search"][0]["hits"]["hits"]
        assert len(hits) == 2 and {h["_id"]: h["fields"]["v"] for h in hits} == expected
    assert {h["_id"]: h["_source"]["v"] for h in hits} == {"1": binary, "2": vector}
    print(folder.name, "last 200 and first 404 for regular index (seconds)", rows[-2][0], rows[-1][0])
    return uuid, old, new


if __name__ == "__main__":
    one, two = [verify(base/name) for name in ("run1", "run2")]
    assert one[0] != two[0] and one[1:] == two[1:]
    print("Two independent upgrade paths verified")
