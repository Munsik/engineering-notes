import sys
import json
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

trial.DATA = [["doc", 0.8, 0.7], ["base", 0.9, 0.8], ["doc", 0.95, 0.9]]
cap = "xpack.ml.max_model_memory_limit"


def sequence(req, run):
    req("GET", "?filter_path=version.number")
    req("GET", "_license?filter_path=license.status,license.type")
    req("PUT", "scores", {"settings": {"number_of_replicas": 0}, "mappings": {"properties": {
        "@timestamp": {"type": "date"}, "variant": {"type": "keyword"},
        "correctness": {"type": "double"}, "attribution": {"type": "double"}}}})
    for i, (name, a, b) in enumerate(trial.DATA):
        req("PUT", f"scores/_doc/{i}?refresh=true", {"@timestamp": 1767225600000+i*60000,
            "variant": name, "correctness": a, "attribution": b})
        for scope in ("", ' | WHERE variant == "doc"'):
            req("POST", "_query", {"query": "FROM scores" + scope +
                " | SORT @timestamp DESC | LIMIT 1 | WHERE correctness < 0.9 OR attribution < 0.8"
                " | KEEP variant, correctness, attribution"})
    path = "_ml/anomaly_detectors/"
    for limit, jobs in [("64mb", [("auto", None), ("exact", "64mb"), ("over", "65mb")]),
                        ("32mb", [("newjob", None)])]:
        req("PUT", "_cluster/settings", {"persistent": {cap: limit}})
        for name, size in jobs:
            body = {"data_description": {"time_field": "ts"}, "analysis_config": {"bucket_span": "15m", "detectors": [{"function": "count"}]}}
            if size:
                body["analysis_limits"] = {"model_memory_limit": size}
            try:
                req("PUT", path + name + "?filter_path=job_id,analysis_limits,error,status", body)
            except RuntimeError:
                if name != "over":
                    raise
        req("GET", path + "_all?filter_path=jobs.job_id,jobs.analysis_limits")
    req("PUT", "_cluster/settings", {"persistent": {cap: None}})


trial.sequence = sequence


def verify(result, n):
    assert result["run"] == n and result["input"] == trial.DATA
    calls = iter(result["calls"])
    rows, limits = [], []

    def replay(method, path, body=None):
        m, url, payload, _, code, r = next(calls)
        assert [m, url, payload] == [method, path, body]
        if "/over?" in path:
            assert code == 400 and "64mb" in str(r["error"]) and "65mb" in str(r["error"])
            raise RuntimeError("expected rejection")
        assert 200 <= code < 300
        if path == "_query":
            assert not r.get("is_partial", False)
            rows.append(r["values"])
        if "/_all?" in path:
            limits.append({j["job_id"]: j["analysis_limits"]["model_memory_limit"] for j in r["jobs"]})
        return r

    sequence(replay, n)
    assert next(calls, None) is None
    print(n, rows, limits)
    low = [["doc", 0.8, 0.7]]
    assert rows == [low, low, [], low, [], []]
    first = {"auto": "64mb", "exact": "64mb"}
    assert limits == [first, dict(first, newjob="32mb")]
    return rows, limits


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B check.py [--capture]")
    if sys.argv[1:]:
        for n in (1, 2):
            with (root / f"run{n}.json").open("x") as out:
                print(json.dumps(trial.capture(n), indent=2), file=out)
    assert verify(json.loads((root / "run1.json").read_text()), 1) == verify(
        json.loads((root / "run2.json").read_text()), 2)
