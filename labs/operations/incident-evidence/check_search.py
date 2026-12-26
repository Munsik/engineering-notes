"""Compare both size=2 responses with the previous size=0 requests and the fixture's document IDs."""
import json
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("Enable assertions")
here = Path(__file__).resolve().parent
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "hits"


def read(directory, n):
    return [json.loads(line) for line in (directory / f"run{n}.jsonl").read_text().splitlines()]


for n in (1, 2):
    rows = read(folder, n)
    old = read(here.parents[1] / "editorial-103/readiness", n)
    assert len(rows) == len(old) == 43
    for previous, now in zip(old, rows, strict=True):
        for field in ("step", "method", "route", "status"):
            assert previous[field] == now[field]
        body = previous["body"]
        if "_search" in now["route"]:
            assert body["size"] == 0 and previous["result"].get("hits", {}).get("hits", []) == []
            body = dict(body, size=2)
        assert now["body"] == body
    data = {r["step"]: r["result"] for r in rows}
    assert data["version"]["version"]["number"] == "9.6.0"
    assert data["license"]["license"]["type"] == "basic"
    assert data["primary-health"]["unassigned_shards"] == 1
    assert "missing shards" in data["primary-false"]["error"]["caused_by"]["reason"]
    assert data["restored-health"]["status"] == "green"
    for phase in ("baseline", "replica", "primary", "restored", "complete"):
        expected = {("auditread-a", "1")}
        if phase == "complete":
            expected.add(("auditread-b", "2"))
        for option in ("true", "false"):
            if phase == "primary" and option == "false":
                continue
            result = data[phase + "-" + option]
            assert not result["timed_out"] and result["_shards"]["failed"] == int(phase == "primary")
            assert result["hits"]["total"] == {"value": len(expected), "relation": "eq"}
            assert {(h["_index"], h["_id"]) for h in result["hits"]["hits"]} == expected
    print("Run", n, "partial: ID 1 / strict: 503 / green: ID 1 / after second write: IDs 1 and 2")
