"""Validate the reconciliation fixtures against both complete request sequences."""
from pathlib import Path
import hashlib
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
        if route.startswith("_bulk?"):
            payload = "".join(json.dumps(item) + "\n" for item in data)
            data = {"lines": len(data), "sha256": hashlib.sha256(payload.encode()).hexdigest()}
        assert row[:5] == [method, route, data, None, status]
        result = row[5]
        assert not result.get("is_partial") and not result.get("timed_out") and not result.get("_shards", {}).get("failed")
        return result

    exercise(read)
    assert next(it, None) is None
    print(n, len(rows), "requests verified")
