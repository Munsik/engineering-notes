"""Validate the two recorded trials without running Elasticsearch."""
from copy import deepcopy
import json
from pathlib import Path
import sys


def review(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(rows) == 17 and all(row["status"] == 200 for row in rows)
    steps = {row["step"]: row for row in rows}
    assert len(steps) == len(rows)
    assert steps["version"]["result"]["version"]["number"] == "9.6.0"
    assert steps["license"]["result"]["license"]["type"] == "basic"

    def component(label):
        entry, = steps[label]["result"]["component_templates"]
        assert entry["name"] == "logs@settings"
        return {key: entry["component_template"][key] for key in ("template", "_meta", "version")}

    baseline = component("baseline")
    assert baseline["version"] == 24 and baseline["_meta"]["managed"] is True
    changed = deepcopy(baseline)
    index = changed["template"]["settings"]["index"]
    assert "refresh_interval" not in index
    index["refresh_interval"] = "37s"
    assert changed == steps["change"]["body"] == component("read-change")
    assert baseline == steps["restore"]["body"] == component("read-restored")

    hook = "logs-demo.access@custom"
    transform = [{"set": {"field": "reviewed", "value": True}}]
    assert steps["hook"]["body"]["processors"] == transform
    for stage, active in [("connected", True), ("removed", False), ("reconnected", True)]:
        expected = [{"set": {"field": "parsed", "value": True}}]
        source = {"message": "sample", "parsed": True}
        if active:
            expected.append({"pipeline": {"name": hook}})
            source["reviewed"] = True
        assert steps[stage]["body"]["processors"] == expected
        assert steps[stage + "-hook"]["result"][hook]["processors"] == transform
        output = steps[stage + "-output"]
        assert output["body"] == {"docs": [{"_source": {"message": "sample"}}]}
        result, = output["result"]["docs"]
        assert result["doc"]["_source"] == source
    return [(r["step"], r["method"], r["route"], r["body"]) for r in rows]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions must be enabled")
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "raw")
    assert review(folder / "run1.jsonl") == review(folder / "run2.jsonl")
    print("Two matching request sequences. Both restore version 24 and show reviewed present, absent, present.")
