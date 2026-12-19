"""Validate every recorded request and response, including per-run PIT IDs."""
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
    assert next(it, None) is None
    for pos in (6, 10, 14, 18):
        response = rows[pos][5]
        job, = rows[pos + 1][5]["jobs"]
        if pos == 18:
            assert "no ML nodes" in response["error"]["reason"] and job["state"] == "closed"
        else:
            assert response["opened"] and response["node"] == ""
            assert job["state"] == "opening" and "assignment" in job["assignment_explanation"]
    print(n, len(rows), "requests verified")
