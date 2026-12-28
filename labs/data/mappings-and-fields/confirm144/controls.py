"""Validate the follow-ups using the saved responses. No Elasticsearch required."""
from pathlib import Path
import json

if not __debug__:
    raise SystemExit("Enable assertions")
base = Path(__file__).resolve().parent
uuids = {json.loads((base / f"run{n}/environment.json").read_text())["cluster"]["cluster_uuid"] for n in (1, 2)}
metadata = set("""_routing _doc_count _inference_fields _ignored_source _index _feature
_index_mode _tier _ignored _seq_no _nested_path _field_names _data_stream_timestamp
_source _id _version""".split())


def count(values):
    n = values["total_count"]
    assert values["total_estimated_overhead_in_bytes"] == 1024*n
    return n


def verify(folder, kind):
    def read(name):
        _, _, status, reply = json.loads((folder/(name+".json")).read_text())
        assert status in (200, 201)
        return reply
    version = read("version")
    assert version["version"]["number"] == "9.5.5"
    uuids.add(version["cluster_uuid"])
    assert read("license")["license"] == {"status": "active", "type": "basic"}
    node, = read("node")["nodes"].values()
    assert node["os"]["allocated_processors"] == 1 and node["jvm"]["mem"]["heap_max_in_bytes"] == 2**30
    assert read("create")["acknowledged"]
    if kind == "scope":
        target = "lab-fields-50000"
        assert read("write")["_shards"]["failed"] == 0 and read("remove")["acknowledged"]
        for tag, total in [("baseline", 80), ("before", 80), ("after", 50097), ("removed", 80)]:
            node, = read(tag+"-nodes")["nodes"].values()
            idx = node["indices"]
            counts = {k: count(v["mappings"]) for k, v in idx["indices"].items()}
            assert count(idx["mappings"]) == sum(counts.values()) == total
            assert counts.get(target) == {"before": 0, "baseline": 0, "after": 50017}.get(tag)
            for prefix, n in [(".ds-.logs-elasticsearch.deprecation-", 46), (".ds-ilm-history-", 34)]:
                assert [v for k, v in counts.items() if k.startswith(prefix)] == [n]
    else:
        for i, names in [(1, {"@timestamp", "f1"}), (2, {"@timestamp", "f1", "f2"})]:
            tag = str(i)
            assert read(tag+"-write")["_shards"]["failed"] == 0
            properties = read(tag+"-mapping")["lab-fields-tiny"]["mappings"]["properties"]
            assert set(properties) == names
            assert all(field == {"type": "date" if k == "@timestamp" else "long"} for k, field in properties.items())
            caps = read(tag+"-caps")["fields"]
            assert set(caps) == names | metadata
            for name, versions in caps.items():
                field, = versions.values()
                assert field["metadata_field"] == (name in metadata)
            node, = read(tag+"-node")["nodes"].values()
            assert count(node["indices"]["indices"]["lab-fields-tiny"]["mappings"]) == len(caps) == 17+i
    print(folder.name, "verified")


if __name__ == "__main__":
    for group in ("scope", "metadata"):
        for number in (1, 2):
            verify(base/(group+str(number)), group)
    assert len(uuids) == 6
