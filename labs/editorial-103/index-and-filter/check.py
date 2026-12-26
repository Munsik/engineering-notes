"""Exercise ES|QL identity and ML configuration on fresh local nodes."""
from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / 'forecast-and-limits'))
import trial

trial.DATA = {"logs-a": ["cart", "payment failed"], "logs-b": ["payment", "request handled"]}
refs = {"control": "batch-control", "shared": "batch-control", "isolated": "batch-test"}
filters = "_ml/filters/"
jobs = "_ml/anomaly_detectors/"


def sequence(send, run):
    send("GET", "")
    send("GET", "_license?filter_path=license.type,license.status")
    for index, (service, message) in trial.DATA.items():
        send("PUT", index, {"settings": {"number_of_replicas": 0, "number_of_shards": 1},
                            "mappings": {"properties": {"service.name": {"type": "keyword"},
                                                        "message": {"type": "text"}}}})
        send("PUT", index + "/_doc/42?refresh=true", {"message": message, "service": {"name": service}})
    original = 'MATCH(message, "payment")'
    for condition in (original, 'service.name == "payment"', original):
        query = 'FROM logs-a,logs-b METADATA _index, _id | WHERE ' + condition + ' | KEEP _index, _id'
        send("POST", "_query", {"query": query})
    for name in sorted(set(refs.values())):
        send("PUT", filters + name, {"items": ["batch"]})
    for job, name in refs.items():
        rule = dict(actions=["skip_result"], scope={"host": dict(filter_id=name, filter_type="include")},
                    conditions=[dict(applies_to="actual", operator="gt", value=120)])
        detector = dict(function="high_mean", field_name="ms", partition_field_name="host", custom_rules=[rule])
        send("PUT", jobs + job + "?filter_path=job_id", dict(
            analysis_config=dict(bucket_span="15m", detectors=[detector]),
            data_description={"time_field": "time", "time_format": "epoch_ms"}))

    def snapshot(stage):
        send("GET", jobs + "_all?filter_path=jobs.job_id,jobs.analysis_config.detectors.custom_rules", None, stage)
        send("GET", "_ml/filters", None, stage)

    snapshot("before")
    for name in ("batch-control", "batch-test"):
        for action in ("add_items", "remove_items"):
            send("POST", filters + name + "/_update", {action: ["orders"]})
            snapshot(name + "/" + action)


def verify(data, run):
    assert data["input"] == trial.DATA and data["run"] == run
    calls = iter(data["calls"])
    docs, states = [], []

    def replay(method, route, body=None, tag=None):
        row = next(calls)
        assert row[:4] == [method, route, body, tag] and row[4] in (200, 201)
        v = row[-1]
        if not route:
            assert v["version"]["number"] == "9.6.0"
        elif route.startswith("_license"):
            assert v["license"] == {"type": "trial", "status": "active"}
        elif route == "_query":
            assert v["is_partial"] is False and [c["name"] for c in v["columns"]] == ["_index", "_id"]
            docs.append(v["values"])
        elif tag and route.startswith(jobs):
            for job in v["jobs"]:
                rule, = job["analysis_config"]["detectors"][0]["custom_rules"]
                assert rule["actions"] == ["skip_result"] and rule["scope"]["host"]["filter_type"] == "include"
                assert rule["conditions"] == [dict(applies_to="actual", operator="gt", value=120)]
            found = {j["job_id"]: j["analysis_config"]["detectors"][0]["custom_rules"][0]["scope"]["host"]["filter_id"]
                     for j in v["jobs"]}
            assert found == refs
        elif tag and route == "_ml/filters":
            items = {f["filter_id"]: sorted(f["items"]) for f in v["filters"]}
            assert all("batch" in v and set(v) <= {"batch", "orders"} for v in items.values())
            states.append([job for job, name in refs.items() if "orders" in items[name]])
    sequence(replay, run)
    assert next(calls, None) is None
    print(run, docs, states)
    assert docs == [[[s, "42"]] for s in ("logs-a", "logs-b", "logs-a")]
    assert states == [[], ["control", "shared"], [], ["isolated"], []]


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B check.py [--capture]")
    trial.sequence = sequence
    for run in (1, 2):
        p = root / f"run{run}.json"
        if sys.argv[1:]:
            with p.open("x") as f:
                json.dump(trial.capture(run), f, indent=2)
                f.write("\n")
        verify(json.loads(p.read_text()), run)
