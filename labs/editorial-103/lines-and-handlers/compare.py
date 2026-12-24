"""Compare aggregation keys and failure handler scope in fresh offline nodes."""
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "forecast-and-limits"))
import trial

trial.DATA = [{"ts": trial.START + minute * 60000, "service.name": "mes-core",
               "transaction.name": "TrackOut", "line": line}
              for minute in range(15) for line in ("L1", "L2")]
docs = [{"_source": {"message": m}} for m in ("user=Kim", "broken")]


def sequence(req, run):
    req("GET", "?filter_path=version.number")
    req("GET", "_license?filter_path=license.type,license.status")
    fields = {key: {"type": "keyword"} for key in ["service.name", "transaction.name", "line"]}
    fields["ts"] = {"type": "date"}
    sources = [{"minute": {"date_histogram": {"field": "ts", "fixed_interval": "1m"}}},
               {"service": {"terms": {"field": "service.name"}}},
               {"transaction": {"terms": {"field": "transaction.name"}}}]
    for index in ["both", "shifted"]:
        req("PUT", index, {"settings": {"number_of_replicas": 0}, "mappings": {"properties": fields}})
        rows = trial.DATA if index == "both" else [dict(row, line="L1") for row in trial.DATA]
        body = "".join('{"index":{}}\n' + json.dumps(row) + "\n" for row in rows)
        req("POST", index + "/_bulk?refresh=true&filter_path=errors", body)
        req("POST", index + "/_search?filter_path=aggregations,_shards.failed,timed_out", {
            "size": 0, "aggs": {
                "minutes": {"composite": {"size": 50, "sources": sources}},
                "lines": {"terms": {"field": "line", "size": 2}}}}, index)
    for scope in ("processor", "pipeline"):
        parse = {"field": "message", "patterns": ["^user=%{WORD:username}$"]}
        pipe = {"processors": [{"grok": parse}, {"set": {"field": "continued", "value": True}}]}
        (parse if scope == "processor" else pipe)["on_failure"] = [
            {"set": {"field": "parse_failed", "value": True}}]
        req("POST", "_ingest/pipeline/_simulate?filter_path=docs.doc._source,docs.error",
            {"pipeline": pipe, "docs": docs}, scope)


def check(data, run):
    assert data["run"] == run and data["input"] == trial.DATA
    calls = iter(data["calls"])
    def replay(method, url, body=None, tag=None):
        row = next(calls)
        assert row[:5] == [method, url, body, tag, 200]
        res = row[-1]
        if "version" in res:
            assert res["version"]["number"] == "9.6.0"
        if "license" in res:
            assert res["license"] == {"type": "trial", "status": "active"}
        if "_bulk" in url:
            assert res["errors"] is False
        if tag in ("both", "shifted"):
            assert not res["timed_out"] and res["_shards"]["failed"] == 0
            aggs = res["aggregations"]
            mins = aggs["minutes"]["buckets"]
            assert [b["key"]["minute"] for b in mins] == sorted(set(r["ts"] for r in trial.DATA))
            assert all(b["doc_count"] == 2 for b in mins)
            lines = {b["key"]: b["doc_count"] for b in aggs["lines"]["buckets"]}
            assert lines == ({"L1": 15, "L2": 15} if tag == "both" else {"L1": 30})
            print(run, tag, lines)
        if tag in ("processor", "pipeline"):
            good, bad = [v["doc"]["_source"] for v in res["docs"]]
            assert good == {"message": "user=Kim", "username": "Kim", "continued": True}
            expected = {"message": "broken", "parse_failed": True}
            if tag == "processor":
                expected["continued"] = True
            assert bad == expected
            print(run, tag, bad)
    sequence(replay, run)
    assert next(calls, None) is None


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B compare.py [--capture]")
    trial.sequence = sequence
    for n in (1, 2):
        path = here / f"run{n}.json"
        if sys.argv[1:]:
            data = trial.capture(n)
            with path.open("x") as f:
                print(json.dumps(data, indent=2), file=f)
        check(json.loads(path.read_text()), n)
