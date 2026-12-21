"""Check new socket observations and recount prior archives without replay."""
import base64
from collections import Counter
import json
from pathlib import Path
import zlib

if not __debug__:
    raise ValueError("Enable assertions")
here = Path(__file__).resolve().parent
labs = here.parents[1]


def read(path):
    return json.loads(path.read_bytes())


remote = read(labs / "repeat-96/local-remote.json")
hosted = read(labs / "repeat-96/ech-migration.json")
assert len(remote["runs"]) == 2 and len(hosted) == 16
losses = []
for run in (1, 2):
    data = read(here / f"udp{run}.json")
    for size, condition in zip((4096, 262144), data["conditions"], strict=True):
        assert size == condition["requested"] and condition["sent_bytes"] == [512]*64
        received = condition["received_ids"]
        assert set(received) <= set(range(64))
        missing = sorted(set(range(64)) - set(received))
        extra = len(received) - len(set(received))
        print(run, size, condition["effective"], len(missing), extra)
        assert len(missing) == (57 if size == 4096 else 0) and extra == 0

    past = read(labs / f"replay/results/udp-{run}-stop-8000.json")
    ids = Counter(json.loads(zlib.decompress(base64.b64decode(past["ids"]))))
    assert past["sent"]["n"] == 64000 and not past["sent"]["errors"]
    assert ids.keys() <= set(range(64000)) and sum(ids.values()) == past["stored"]
    losses.append(64000 - len(ids))
    print(run, "past", len(ids), past["stored"] - len(ids), losses[-1])

    job = remote["runs"][run - 1]
    assert job["request"]["dest"]["op_type"] == "create"
    assert job["request"]["conflicts"] == "proceed"
    for copy, counts in zip(job["copies"], [(4500, 0), (0, 4500)], strict=True):
        r = copy["response"]
        assert (r["created"], r["version_conflicts"]) == counts
        assert not r["timed_out"] and not r["failures"]
        print(run, counts, r["took"])
    items = hosted[(run-1)*8:run*8]
    assert [items[i]["values"] for i in (2, 5, 7)] == [[[41, 219]], [[41, 317]], [[41, 219]]]
    assert items[4]["version_conflicts"] == 41
    assert items[6]["updated"] == 41

assert losses == [25480, 13937]
print("percentage points", (losses[0] - losses[1]) * 100 / 64000)
