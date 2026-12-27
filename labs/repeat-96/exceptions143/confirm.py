"""Run two offline, synthetic comparisons, or check the raw records without Docker."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
END = 1797465600000
START = END - 14 * 86400000
T = END - 21600000
ML = "_ml/anomaly_detectors/"
DF = "_ml/datafeeds/"


def docker(*args, data=None):
    return subprocess.check_output(["docker", *args], input=data, timeout=150).decode().strip()


def make_sources(follow):
    sys.path.insert(0, str(HERE.parent))
    import ml
    assert (ml.start, ml.end) == (START, END)
    # Reuse the generator, without executing any of its HTTP helpers.
    if not follow:
        yield "h12", ml.samples(START, END), ml.properties
    for label in (["scope"] if follow else ["console", "scope"]):
        def samples(label=label):
            for i in range(4032):
                for host in (["batch", "orders"] if label == "scope" else [None]):
                    spike = 3960 <= i < 3963 or (host == "batch" and (3996 <= i < 3999 if follow else 3984 <= i < 3987))
                    row = {"@timestamp": START + i*300000, "latency_ms": 50+(7*i)%11+150*spike}
                    if host:
                        row["host.name"] = host
                    else:
                        row["errors"] = 1+25*spike
                    yield row
        fields = {"@timestamp": {"type": "date"}, "latency_ms": {"type": "double"}}
        fields.update({"errors": {"type": "long"}} if label == "console" else {"host.name": {"type": "keyword"}})
        yield label, samples(), fields


def measure(api, n, follow):
    api("GET", "")
    api("GET", "_license?filter_path=license.type,license.status")
    api("PUT", "_ml/filters/planned", {"items": ["batch"]})
    for label, samples, fields in make_sources(follow):
        api("PUT", label, {"settings": {"number_of_shards": 1, "number_of_replicas": 0,
                                        "refresh_interval": "-1"}, "mappings": {"properties": fields}})
        lines = []
        for count, sample in enumerate(samples, 1):
            lines.extend(['{"create":{}}', json.dumps(sample, separators=(",", ":"))])
            if count % 4032 == 0:
                result = api("POST", label + "/_bulk?filter_path=errors,items.*.error", "\n".join(lines)+"\n")
                assert result["errors"] is False
                lines.clear()
        assert not lines and count == {"console": 4032, "scope": 8064, "h12": 201600}[label]
        assert not api("POST", label + "/_refresh")["_shards"]["failed"]
        assert api("GET", label + "/_count")["count"] == count
        variants = ["base", "skip"] + (["host"] if label == "scope" else [])
        if follow:
            variants.append("timed")
        for variant in (variants if n == 1 else reversed(variants)):
            name = label + "-" + variant
            detector = {"function": "high_mean", "field_name": "latency_ms"}
            config = {"bucket_span": "15m", "detectors": [detector]}
            feed = {"job_id": name, "indices": [label], "frequency": "5m"}
            if label == "scope":
                detector["partition_field_name"] = "host.name"
            if label == "h12":
                config["influencers"] = ["service.name"]
                feed["query"] = {"term": {"host.name": "h12"}}
            if variant != "base":
                rule = {"actions": ["skip_result"], "conditions": [{"applies_to": "actual", "operator": "gt", "value": 120}]}
                if variant in ("host", "timed"):
                    rule["scope"] = {"host.name": {"filter_id": "planned", "filter_type": "include"}}
                if variant == "timed":
                    rule["conditions"].extend([
                        {"applies_to": "time", "operator": "gte", "value": T//1000},
                        {"applies_to": "time", "operator": "lt", "value": T//1000+900}])
                detector["custom_rules"] = [rule]
            api("PUT", ML + name, {"analysis_config": config, "analysis_limits": {
                "model_memory_limit": "32mb" if label == "scope" else "16mb"}, "data_description": {"time_field": "@timestamp"}})
            api("PUT", DF + name, feed)
            assert api("POST", ML + name + "/_open")["opened"]
            assert api("POST", DF + name + "/_start", {"start": str(START), "end": str(END)})["started"]
            for _ in range(150):
                stats = api("GET", ML + name + "/_stats?filter_path=jobs.state,jobs.data_counts.processed_record_count,jobs.model_size_stats.memory_status")["jobs"][0]
                if stats["state"] == "closed":
                    break
                if sys.argv[1] in ("capture", "follow"):
                    time.sleep(0.5)
            assert stats["state"] == "closed" and stats["model_size_stats"]["memory_status"] == "ok"
            assert stats["data_counts"]["processed_record_count"] == (8064 if label == "scope" else 4032)
            api("GET", ML + name + "/results/records", {"start": str(T), "end": str(T+(11700000 if follow else 8100000 if label == "scope" else 3600000)),
                                                        "exclude_interim": True, "sort": "timestamp", "page": {"size": 100}})


def fingerprint(body):
    return {"bulk_sha256": hashlib.sha256(body.encode()).hexdigest()} if isinstance(body, str) else body


def capture(n, follow):
    path = HERE / (f"follow{n}.jsonl" if follow else f"run{n}.jsonl")
    with path.open("x") as stream:
        cid = docker("run", "--pull=never", "--network=none", "-d", "--cpus=2", "--memory=3072m",
                     "-e", "ES_JAVA_OPTS=-Xms768m -Xmx768m", "-e", "discovery.type=single-node",
                     "-e", "network.host=127.0.0.1", "-e", "xpack.security.enabled=false",
                     "-e", "xpack.license.self_generated.type=trial", "-e", "ingest.geoip.downloader.enabled=false", IMAGE)
        try:
            print(json.dumps({"image": docker("inspect", "-f", "{{.Image}}", cid)}), file=stream)
            for _ in range(150):
                info = docker("exec", cid, "sh", "-c", "curl -s http://127.0.0.1:9200/_license || echo '{}' ")
                if json.loads(info or "{}").get("license", {}).get("status") == "active":
                    break
                time.sleep(1)
            else:
                raise TimeoutError("license")
            def api(method, path, body=None):
                data = body.encode() if isinstance(body, str) else json.dumps(body).encode() if body else None
                kind = "x-ndjson" if isinstance(body, str) else "json"
                raw = docker("exec", "-i", cid, "curl", "-sS", "--max-time", "120", "-X", method, "-H",
                             "Content-Type: application/"+kind, "-w", "\n%{http_code}",
                             *(["--data-binary", "@-"] if data else []), "http://127.0.0.1:9200/"+path, data=data)
                text, status = raw.rsplit("\n", 1)
                result = json.loads(text)
                print(json.dumps([method, path, fingerprint(body), int(status), result], separators=(",", ":")), file=stream, flush=True)
                assert status in ("200", "201"), (path, status, str(result)[:300])
                return result
            measure(api, n, follow)
        finally:
            docker("rm", "-fv", cid)


def verify(n, follow):
    rows = iter(map(json.loads, (HERE / (f"follow{n}.jsonl" if follow else f"run{n}.jsonl")).read_text().splitlines()))
    image = next(rows)["image"]
    records = {}
    cluster = []
    def check(method, path, body=None):
        m, p, b, status, result = next(rows)
        assert [m, p, b] == [method, path, fingerprint(body)] and status in (200, 201)
        if not p:
            assert result["version"]["number"] == "9.6.0"
            cluster.append(result["cluster_uuid"])
        if p.startswith("_license"):
            assert result["license"] == {"status": "active", "type": "trial"}
        if "/results/" in p:
            items = result["records"]
            assert result["count"] == len(items) < 100
            assert all(not r["is_interim"] and r["timestamp"] in range(int(body["start"]), int(body["end"])) for r in items)
            records[p.split("/")[2]] = sorted(((r["timestamp"]-T)//60000, r.get("partition_field_value", ""), r["record_score"]) for r in items)
        return result
    measure(check, n, follow)
    assert next(rows, None) is None
    if not follow:
        for v, expected in [("base", (4, 1, [0], 4)), ("skip", (3, 2, [15], 0))]:
            sample = records["console-"+v]
            assert (len(sample), sum(s >= 75 for _, _, s in sample), [m for m, _, s in sample if s >= 90], len(records["h12-"+v])) == expected
    minute = 180 if follow else 120
    ledger = {(0, "batch"), (0, "orders"), (minute, "batch")}
    expected = {"base": ledger, "skip": set(), "host": {(0, "orders")}}
    if follow:
        expected["timed"] = {(0, "orders"), (minute, "batch")}
    for v, want in expected.items():
        keys = [(m,h) for m,h,s in records["scope-"+v] if m in (0, minute)]
        assert len(keys) == len(set(keys))
        observed = set(keys)
        print("follow" if follow else "original", n, v, "ledger", sorted(observed & ledger),
              "additional", sorted(observed-ledger), "exact prediction", observed == want)
        assert observed & ledger == want
        if not follow:
            # Freeze the observed mismatch. The first exact-set prediction failed.
            assert observed - ledger == {(120, "orders")}
    return image, cluster, records


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in (["capture"], ["follow"], ["verify"]):
        raise SystemExit("Enable assertions and select capture, follow or verify.")
    if sys.argv[1] in ("capture", "follow"):
        for n in (1, 2):
            capture(n, sys.argv[1] == "follow")
    for follow in ([False, True] if sys.argv[1] == "verify" else [sys.argv[1] == "follow"]):
        runs = [verify(n, follow) for n in (1, 2)]
        assert runs[0][0] == runs[1][0] and runs[0][1] != runs[1][1]
        assert runs[0][2] == runs[1][2], "Report score or membership variation"
