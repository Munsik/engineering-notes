"""Check retained identities against the response for every import."""
import hashlib
import json
from pathlib import Path
import sys

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "raw")
sample = (folder / "sample.ndjson").read_bytes()
digest = hashlib.sha256(sample).hexdigest()
print("NDJSON sha256", digest)
for trial in (1, 2):
    rows = [json.loads(line) for line in (folder / f"run{trial}.jsonl").read_text().splitlines()]
    meta, *calls = rows
    assert meta["kibana"] == meta["elasticsearch"] == "9.6.0"
    assert meta["license"]["license"]["type"] == "basic"
    assert len(calls) == 15 and all(x["status"] == 200 for x in calls)
    entries = {x["step"]: x for x in calls}
    assert len(entries) == len(calls)
    export = entries["export"]["result"]
    assert export["id"] == entries["view"]["result"]["data_view"]["id"] == "order-view"
    assert export["attributes"]["title"] == "orders-*"
    if trial == 1:
        assert json.loads(sample) == export
    for space, flag in [("replace", "overwrite=true"), ("copies", "createNewCopies=true")]:
        assert entries[space + "-start"]["result"]["data_view"] == []
        seen = set()
        for i in (1, 2):
            key = space + str(i)
            req = entries[key]
            assert req["route"] == f"/s/{space}/api/saved_objects/_import?{flag}"
            assert req["body"] == {"file_sha256": digest}
            response = req["result"]
            assert response["success"] and response["successCount"] == 1 and not response.get("errors")
            item, = response["successResults"]
            assert item["id"] == "order-view" and item["type"] == "index-pattern"
            target = item["destinationId"]
            repeat = space == "replace" and i == 2
            assert target and target != item["id"] and (target in seen) == repeat
            assert item.get("overwrite", False) == repeat
            seen.add(target)
            read = entries[key + "-views"]
            assert read["route"] == f"/s/{space}/api/data_views"
            views = read["result"]["data_view"]
            assert {v["id"] for v in views} == seen
            assert len(views) == len(seen) == (1 if space == "replace" else i)
            assert all(v["title"] == "orders-*" and v["namespaces"] == [space] for v in views)
            print(trial, key, target, len(views))
