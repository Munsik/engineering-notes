"""Validate the snapshot increments against both complete request sequences."""
from pathlib import Path
import json

from cases import exercise

if not __debug__:
    raise RuntimeError("Keep assertions enabled")

for n in (1, 2):
    rows = [json.loads(s) for s in Path(__file__).with_name(f"run{n}.ndjson").read_text().splitlines()]
    assert rows[0][5]["version"]["number"] == "9.6.0"
    assert rows[1][5]["license"]["type"] == "trial"
    assert rows[2][5]["number_of_nodes"] == 1 and not rows[2][5]["timed_out"]
    it = iter(rows[3:])

    def read(method, route, data=None, status=200):
        row = next(it)
        assert row[:5] == [method, route, data, None, status]
        result = row[5]
        assert not result.get("is_partial") and not result.get("timed_out") and not result.get("_shards", {}).get("failed")
        return result

    exercise(read)
    assert [row[5]["_all"]["primaries"]["segments"]["count"] for row in rows if "_stats/segments" in row[1]] == [4, 4, 1, 1]
    assert rows[23][5]["snapshots"][0]["stats"]["incremental"]["size_in_bytes"] == 0
    assert next(it, None) is None
    print(n, len(rows), "requests verified")
