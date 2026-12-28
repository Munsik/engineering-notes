"""Match each successful synthetic request to its allowlisted authorization events."""
from pathlib import Path
import json

from cases import exercise

if not __debug__:
    raise RuntimeError("Keep assertions enabled")

for n in (1, 2):
    path = Path(__file__).with_name(f"run{n}.ndjson")
    rows = [json.loads(s) for s in path.read_text().splitlines()]
    assert rows[0][5]["version"]["number"] == "9.6.0"
    assert rows[1][5]["license"]["type"] == "trial"
    assert rows[2][5]["number_of_nodes"] == 1 and not rows[2][5]["timed_out"]
    it = iter(rows[3:])

    def read(method, route, data=None, *, user=None, status=200, private=False):
        row = next(it)
        if private:
            data = {"roles": data["roles"]}
        assert row[:5] == [method, route, data, user, status]
        result = row[5]
        assert not result.get("timed_out") and not result.get("_shards", {}).get("failed")
        return result

    exercise(read)
    assert next(it, None) is None and len(rows) == 22
    events = json.loads(path.with_suffix(".events.json").read_text())
    requests = {f"review-{j}": r for j, r in enumerate(rows, 1) if r[3]}
    assert all(e["opaque_id"] in requests and e["user.name"] == "lab-forwarder"
               and e["event.action"] == "access_granted" for e in events)
    for key, row in requests.items():
        found = [e for e in events if e["opaque_id"] == key]
        assert all(e.get("request.id") for e in found)
        if key == "review-20":
            assert sorted(e["action"] for e in found) == [
                "indices:data/read/search", "indices:data/read/search[phase/query]"
            ]
            assert len({e["request.id"] for e in found}) == 1
            assert [hit["_id"] for hit in row[5]["hits"]["hits"]] == ["2"]
        if key == "review-15":
            assert found == []
        elif key in ("review-14", "review-19"):
            assert [(e["action"], e.get("indices")) for e in found] == [("indices:data/write/bulk", None)]
        else:
            prefix = "indices:data/read/" if row[0] == "POST" else "indices:data/write/"
            assert any(e["action"].startswith(prefix) and e.get("indices") == [row[1].split("/")[0]]
                       for e in found), key
    print(n, len(rows), "HTTP responses,", len(requests), "tagged operations,", len(events), "grant events")
