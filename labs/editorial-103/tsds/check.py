"""Replay the archived TSDS bulk responses, or run on disposable offline nodes."""
from datetime import datetime
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
STREAM = "notes-disk-probe"
EXPECTED = [201, 409, 409, 201, 201, 400]


def requests(start):
    fields = {"@timestamp": {"type": "date"},
              "host": {"type": "keyword", "time_series_dimension": True},
              "device": {"type": "keyword", "time_series_dimension": True},
              "used": {"type": "long", "time_series_metric": "gauge"}}
    settings = {"index.mode": "time_series", "index.routing_path": ["host", "device"],
                "index.number_of_replicas": 0, "index.number_of_shards": 1}
    template = {"data_stream": {}, "index_patterns": [STREAM], "priority": 501,
                "template": {"mappings": {"properties": fields}, "settings": settings}}
    bulk = []
    for device, delta, value, custom in [
        ("a", 0, 10, False), ("a", 0, 10, False), ("a", 0, 25, False),
        ("b", 0, 25, False), ("a", 1000, 25, False), ("a", 2000, 25, True)
    ]:
        bulk += [{"create": {"_id": "my-fingerprint"} if custom else {}},
                 {"@timestamp": start + delta, "host": "h", "device": device, "used": value}]
    return [("GET", "?filter_path=version.number", None),
            ("GET", "_license?filter_path=license.type", None),
            ("PUT", "_index_template/" + STREAM, template),
            ("PUT", "_data_stream/" + STREAM, None),
            ("POST", STREAM + "/_bulk?refresh=true", bulk),
            ("GET", STREAM + "/_search?size=10&track_total_hits=true", None)]


def verify(record):
    rows = record["http"]
    t = record["start_ms"]
    assert [(m, path, data) for m, path, data, status, body in rows] == requests(t)
    assert all(row[3] == 200 for row in rows)
    assert rows[0][4]["version"]["number"] == "9.6.0"
    assert rows[1][4]["license"]["type"] == "basic"
    assert all(row[4]["acknowledged"] for row in rows[2:4])
    response = rows[4][4]
    items = [i["create"] for i in response["items"]]
    assert response["errors"] and [i["status"] for i in items] == EXPECTED
    assert len({i["_id"] for i in items[:3]}) == 1
    assert all(i["error"]["type"] == "version_conflict_engine_exception" for i in items[1:3])
    assert "my-fingerprint" in json.dumps(items[-1]["error"])
    result = rows[5][4]
    assert not result["timed_out"] and result["_shards"]["failed"] == 0
    assert result["hits"]["total"] == {"value": 3, "relation": "eq"}
    actual = [hit["_source"] for hit in result["hits"]["hits"]]
    def millis(value):
        if isinstance(value, int):
            return value
        return round(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000)

    assert sorted((r["device"], millis(r["@timestamp"]), r["used"]) for r in actual) == [
        ("a", t, 10), ("a", t + 1000, 25), ("b", t, 25)]


def docker(*args, data=None):
    return subprocess.check_output(["docker", *args], input=data, text=True).strip()


def run(batch=requests):
    image = docker("image", "inspect", "-f", "{{.Id}}", IMAGE)
    cid = docker("run", "--pull=never", "-d", "--network", "none", "--cpus", "1",
                 "--memory", "1800m", "-e", "ES_JAVA_OPTS=-Xms640m -Xmx640m",
                 "-e", "discovery.type=single-node", "-e", "xpack.security.enabled=false",
                 "-e", "xpack.ml.enabled=false", "-e", "ingest.geoip.downloader.enabled=false",
                 IMAGE)
    try:
        url = "http://127.0.0.1:9200/"
        for _ in range(90):
            if docker("exec", cid, "sh", "-c",
                      f"curl -fs '{url}_cluster/health?wait_for_status=yellow' >/dev/null && curl -fs '{url}_license' | grep -q basic && echo up || true"):
                break
            time.sleep(2)
        else:
            raise TimeoutError("node startup")
        t = int(docker("exec", cid, "date", "+%s")) * 1000
        rows = []
        for method, path, payload in batch(t):
            args = ["exec", "-i", cid, "curl", "-sS", "--max-time", "40", "-X", method,
                    "-w", "\\n%{http_code}", url + path]
            data = None
            if payload is not None:
                data = ("".join(json.dumps(x) + "\n" for x in payload)
                        if isinstance(payload, list) else json.dumps(payload))
                args += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
            body, status = docker(*args, data=data).rsplit("\n", 1)
            rows.append([method, path, payload, int(status), json.loads(body)])
        return {"image": image, "platform": platform.machine(), "python": platform.python_version(),
                "start_ms": t, "http": rows}
    finally:
        docker("rm", "-fv", cid)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    for n in (1, 2):
        if sys.argv[1:] == ["--run"]:
            result = run()
            print(json.dumps(result, separators=(",", ":")), flush=True)
        else:
            result = json.loads(Path(__file__).with_name(f"run{n}.json").read_text())
        verify(result)
        print("verified", n, EXPECTED, flush=True)
