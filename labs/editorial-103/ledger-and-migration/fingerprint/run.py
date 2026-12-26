"""Fingerprint IDs on resend, collision and rollover. Logstash 9.5.5 -> Elasticsearch 9.6.0.

Uses only local images, a new internal Docker network and new containers per run.
No published ports, no host mounts, security disabled inside the isolated network.
Usage from an empty directory: python3 -B run.py run1
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ES_IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
LS_IMAGE = "docker.elastic.co/logstash/logstash:9.5.5"
STREAMS = {"a": "logs-lab.fpa-default", "b": "logs-lab.fpb-default"}

PIPELINE = r"""
input { stdin { codec => json_lines } }
filter {
  clone { clones => ["b"] }
  if "b" in [tags] {
    fingerprint {
      source => ["message", "[host][name]", "@timestamp", "seq"]
      concatenate_sources => true
      method => "SHA256"
      target => "[@metadata][_id]"
    }
  } else {
    fingerprint {
      source => ["message", "[host][name]", "@timestamp"]
      concatenate_sources => true
      method => "SHA256"
      target => "[@metadata][_id]"
    }
  }
}
output {
  if "b" in [tags] {
    elasticsearch {
      hosts => ["http://es:9200"]
      data_stream => "true"
      data_stream_auto_routing => false
      data_stream_type => "logs"
      data_stream_dataset => "lab.fpb"
      data_stream_namespace => "default"
      document_id => "%{[@metadata][_id]}"
    }
  } else {
    elasticsearch {
      hosts => ["http://es:9200"]
      data_stream => "true"
      data_stream_auto_routing => false
      data_stream_type => "logs"
      data_stream_dataset => "lab.fpa"
      data_stream_namespace => "default"
      document_id => "%{[@metadata][_id]}"
    }
  }
}
"""


def sh(*args, check=True, timeout=300, stdin=None):
    r = subprocess.run(args, input=stdin, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode:
        raise RuntimeError(f"{args[:4]} -> {r.returncode}\n{r.stderr[-2000:]}")
    return r


def es(name, method, path, body=None):
    cmd = ["docker", "exec", name, "curl", "-s", "-X", method, "-H", "Content-Type: application/json",
           "http://localhost:9200" + path]
    if body is not None:
        cmd += ["-d", json.dumps(body)]
    out = sh(*cmd).stdout
    return json.loads(out) if out.strip() else None


def logstash(net, events, label, folder):
    stdin = "".join(json.dumps(e) + "\n" for e in events)
    start = time.time()
    r = sh("docker", "run", "--rm", "-i", "--network", net, "--memory", "1500m",
           "-e", "LS_JAVA_OPTS=-Xms512m -Xmx512m", "-e", "XPACK_MONITORING_ENABLED=false",
           LS_IMAGE, "-w", "1", "-e", PIPELINE, stdin=stdin, check=False, timeout=600)
    log = r.stdout + r.stderr
    (folder / f"logstash-{label}.log").write_text(log)
    conflicts = [l for l in log.splitlines() if "version_conflict_engine_exception" in l]
    return dict(exit=r.returncode, seconds=round(time.time() - start, 1), conflict_lines=len(conflicts),
                conflict_status_409=sum('"status"=>409' in l or "status=>409" in l or "409" in l for l in conflicts))


def snapshot(name):
    es(name, "POST", "/logs-lab.*/_refresh")
    state = {}
    for key, stream in STREAMS.items():
        hits = es(name, "POST", f"/{stream}/_search",
                  {"size": 100, "sort": [{"seq": "asc"}, {"_index": "asc"}], "_source": ["seq", "event_id"]})
        state[key] = dict(
            count=es(name, "GET", f"/{stream}/_count")["count"],
            docs=[dict(index=h["_index"], id=h["_id"], seq=h["_source"]["seq"], event=h["_source"]["event_id"])
                  for h in hits["hits"]["hits"]])
    return state


def main(label):
    folder = Path.cwd() / label
    folder.mkdir()
    events = json.loads((HERE / "events.json").read_text())
    resend = [e for e in events if e["event_id"] == "e1"]
    net, name = f"fp104-{label}-net", f"fp104-{label}-es"
    record = dict(label=label, started=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                  input_sha256=hashlib.sha256((HERE / "events.json").read_bytes()).hexdigest(),
                  runner_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  images={i: sh("docker", "image", "inspect", "--format", "{{.Id}}", i).stdout.strip()
                          for i in (ES_IMAGE, LS_IMAGE)})
    sh("docker", "network", "create", "--internal", net)
    try:
        sh("docker", "run", "-d", "--name", name, "--hostname", "es", "--network-alias", "es",
           "--network", net, "--memory", "2700m", "-e", "discovery.type=single-node",
           "-e", "xpack.security.enabled=false", "-e", "ES_JAVA_OPTS=-Xms1g -Xmx1g", ES_IMAGE)
        for _ in range(90):
            r = sh("docker", "exec", name, "curl", "-s", "http://localhost:9200/_cluster/health?wait_for_status=yellow&timeout=5s", check=False)
            if '"status"' in r.stdout:
                break
            time.sleep(2)
        else:
            raise RuntimeError("Elasticsearch did not start")
        record["es"] = {k: v for k, v in es(name, "GET", "/").items() if k in ("version", "tagline")}
        steps = []
        for step, batch, rollover in (("1-five-events", events, False), ("2-resend-e1", resend, False),
                                      ("3-rollover-resend-e1", resend, True)):
            if rollover:
                record.setdefault("rollover", {})[step] = {k: es(name, "POST", f"/{s}/_rollover")
                                                           for k, s in STREAMS.items()}
            ls = logstash(net, batch, step, folder)
            steps.append(dict(step=step, sent=[e["event_id"] for e in batch], logstash=ls, state=snapshot(name)))
            print(step, ls, {k: v["count"] for k, v in steps[-1]["state"].items()}, flush=True)
        record["steps"] = steps
        record["data_streams"] = {k: es(name, "GET", f"/_data_stream/{s}") for k, s in STREAMS.items()}
        record["settings"] = {k: es(name, "GET", f"/{s}/_settings/index.mode,index.number_of_shards?flat_settings=true")
                              for k, s in STREAMS.items()}
    finally:
        record["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        (folder / "result.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")
        sh("docker", "rm", "-f", "-v", name, check=False)
        sh("docker", "network", "rm", net, check=False)


if __name__ == "__main__":
    main(sys.argv[1])
