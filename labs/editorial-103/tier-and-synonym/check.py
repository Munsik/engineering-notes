"""Inspect search scope and synonym controls on independent test nodes."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / 'forecast-and-limits'))
import trial

trial.DATA = {"a": "navy case", "b": "red case"}
settings = {"number_of_replicas": 0, "number_of_shards": 1}
search = "_search?request_cache=false"


def sequence(send, run):
    send("GET", "")
    send("GET", "_license?filter_path=license.type,license.status")
    send("PUT", "book", {"settings": settings})
    send("PUT", "book/_doc/a?refresh=true", {"item": "entry"})
    for tiers in ["data_hot,data_cold", "data_cold,data_hot", "data_hot,data_cold"]:
        send("PUT", "book/_settings", {"index.routing.allocation.include._tier_preference": tiers})
        send("GET", "book/_search_shards?filter_path=shards.node")
        send("POST", "book/"+search, {"query": {"match_all": {}}}, "all")
        send("POST", "book/"+search, {"query": {"term": {"_tier": "data_hot"}}}, tiers)

    def rules(on):
        rows = [{"id": "base", "synonyms": "grey => gray"}]
        if on:
            rows.append({"id": "color", "synonyms": "blue => navy"})
        send("PUT", "_synonyms/colors", {"synonyms_set": rows})

    rules(False)
    analysis = {
        "filter": {"colors": {"type": "synonym_graph", "synonyms_set": "colors", "updateable": True}},
        "analyzer": {"lookup": {"type": "custom", "tokenizer": "standard", "filter": ["colors"]}}
    }
    field = {"type": "text", "analyzer": "standard", "search_analyzer": "lookup"}
    send("PUT", "cases", {"settings": dict(settings, analysis=analysis),
                          "mappings": {"properties": {"title": field}}})
    for key, value in trial.DATA.items():
        send("PUT", "cases/_doc/"+key+"?refresh=true", {"title": value})
    for stage in ("before", "after", "removed"):
        if stage != "before":
            rules(stage == "after")
        for q in ["blue case", {"query": "blue case", "operator": "and"}]:
            send("POST", "cases/"+search, {"query": {"match": {"title": q}}}, stage)


def verify(data, run):
    assert data["run"] == run and data["input"] == trial.DATA
    calls = iter(data["calls"])
    expected = iter(["a", "a", "a", "", "a", "a", "ab", "", "ab", "a", "ab", ""])
    nodes = []

    def replay(method, path, body=None, tag=None):
        row = next(calls)
        assert row[:4] == [method, path, body, tag] and row[4] in (200, 201)
        v = row[-1]
        if not path:
            assert v["version"]["number"] == "9.6.0"
        elif path.startswith("_license"):
            assert v["license"] == {"type": "trial", "status": "active"}
        elif "_search_shards" in path:
            nodes.append(v["shards"][0][0]["node"])
        elif path.startswith("_synonyms"):
            assert v["reload_analyzers_details"]["_shards"]["failed"] == 0
        elif path.endswith(search):
            ids = sorted(x["_id"] for x in v["hits"]["hits"])
            print(run, tag, ids)
            assert not v["timed_out"] and v["_shards"]["failed"] == 0
            assert ids == list(next(expected)) and v["hits"]["total"] == {"relation": "eq", "value": len(ids)}
    sequence(replay, run)
    assert len(set(nodes)) == 1 and nodes[0]
    assert next(calls, None) is None and next(expected, None) is None

if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B check.py [--capture]")
    trial.sequence = sequence
    for i in (1,2):
        file = root / f"run{i}.json"
        if sys.argv[1:]:
            with file.open("x") as f:
                json.dump(trial.capture(i), f, indent=2)
                f.write("\n")
        verify(json.loads(file.read_text()),i)
