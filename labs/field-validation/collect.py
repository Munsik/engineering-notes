"""Run after lab.py start. Synthetic fixture plus raw samples, one file per run."""

import subprocess
import sys
import time
from pathlib import Path

import requests

from lab import api, docker, es, net, pw, rm, run, save, tmp, wait

N = 16000
out = Path("samples")
out.mkdir(exist_ok=True)
clock = time.monotonic
idx = "logs-enfv.input-default"


def route(kind):
    if kind == "kafka":
        return {
            "type": "kafka",
            "hosts": ["kafka:9092"],
            "topic": "enfv",
            "required_acks": 1,
        }
    if kind in ("memory", "persisted"):
        return {"type": "logstash", "hosts": ["ls:5044"]}
    return {
        "type": "elasticsearch",
        "hosts": ["http://es:9200"],
        "username": "elastic",
        "password": pw,
        "preset": kind,
    }


def launch(kind):
    cfg = {
        "outputs": {"default": route(kind)},
        "agent.monitoring.enabled": False,
        "inputs": [
            {
                "id": "enfv",
                "type": "filestream",
                "use_output": "default",
                "data_stream.namespace": "default",
                "streams": [
                    {
                        "id": "enfv-file",
                        "data_stream": {"dataset": "enfv.input", "type": "logs"},
                        "paths": ["/fixture/*.log"],
                        "prospector.scanner.check_interval": "1s",
                    }
                ],
            }
        ],
    }
    save(tmp / "elastic-agent.yml", cfg)
    run(
        "agent",
        "docker.elastic.co/elastic-agent/elastic-agent:9.5.5",
        "--user",
        "0",
        "-v",
        str(tmp / "elastic-agent.yml")
        + ":/usr/share/elastic-agent/elastic-agent.yml:ro",
        "-v",
        str(tmp / "input") + ":/fixture:ro",
    )
    wait(
        lambda: (
            "(HEALTHY)"
            in subprocess.getoutput("docker exec " + net + "agent elastic-agent status")
        )
    )
    time.sleep(4)


def sample():
    raw = docker(
        "exec",
        net + "agent",
        "sh",
        "-c",
        """awk '/^usage_usec /{print $2}' /sys/fs/cgroup/cpu.stat; awk '/^VmRSS:/{s+=$2} END{print s}' /proc/[0-9]*/status""",
    )
    return list(map(int, raw.split()))


def test(kind, r, pause):
    tag = f"{kind}-{r}-{pause}"
    path = out / (tag + ".json")
    if path.exists():
        raise FileExistsError(path)
    print(tag, flush=True)
    feed = tmp / "input"
    feed.mkdir(exist_ok=True)
    file = feed / "batch.log"
    file.unlink(missing_ok=True)
    # 512 bytes including newline
    fixture = "".join(f"{tag:<24}|{i:06}|" + ("x" * 479) + "\n" for i in range(N))
    assert len(fixture) == N * 512
    (tmp / "stage").write_text(fixture)
    api(idx + "/_delete_by_query?refresh=true", {"query": {"match_all": {}}})
    launch(kind)
    data = {"kind": kind, "round": r, "hold": pause, "n": N, "samples": []}
    if pause:
        docker("pause", net + "es")
    try:
        first = sample()
        start = clock()
        (tmp / "stage").rename(file)
        data["samples"].append([0, 0, *first])
        if pause:
            while clock() - start < pause:
                time.sleep(0.45)
                data["samples"].append([round(clock() - start, 4), None, *sample()])
    finally:
        if pause:
            docker("unpause", net + "es")
    data["resume"] = round(clock() - start, 4)
    while True:
        c = api(idx + "/_count")["count"]
        t = round(clock() - start, 4)
        data["samples"].append([t, c, *sample()])
        if c >= N:
            break
        if t > 90:
            raise TimeoutError(c)
        time.sleep(0.4)
    time.sleep(3)
    api(idx + "/_refresh", method="POST")
    page = api(
        idx + "/_search?scroll=1m",
        {"sort": ["_doc"], "size": 2000, "_source": ["message"]},
    )
    seq = []
    while page["hits"]["hits"]:
        for hit in page["hits"]["hits"]:
            prefix, i, payload = hit["_source"]["message"].split("|")
            assert prefix.strip() == tag and payload == "x" * 479
            seq.append(int(i))
        page = api("_search/scroll", {"scroll": "1m", "scroll_id": page["_scroll_id"]})
    api("_search/scroll", {"scroll_id": [page["_scroll_id"]]}, "DELETE")
    data.update(
        total=len(seq),
        unique=len(set(seq)),
        missing=sorted(set(range(N)) - set(seq)),
        extra=sorted(set(seq) - set(range(N))),
    )
    save(path, data)
    print(t, len(seq), len(set(seq)), flush=True)
    rm("agent")


def ls(kind):
    src = "elastic_agent { port => 5044 ssl_enabled => false }"
    if kind == "kafka":
        run(
            "kafka",
            "apache/kafka:3.9.1",
            "-e",
            "KAFKA_NODE_ID=1",
            "-e",
            "KAFKA_PROCESS_ROLES=broker,controller",
            "-e",
            "KAFKA_LISTENERS=PLAINTEXT://:9092,CONTROLLER://:9093",
            "-e",
            "KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://kafka:9092",
            "-e",
            "KAFKA_CONTROLLER_LISTENER_NAMES=CONTROLLER",
            "-e",
            "KAFKA_CONTROLLER_QUORUM_VOTERS=1@kafka:9093",
            "-e",
            "KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR=1",
            "-e",
            "KAFKA_HEAP_OPTS=-Xms256m -Xmx256m",
        )
        time.sleep(10)
        docker(
            "exec",
            net + "kafka",
            "/opt/kafka/bin/kafka-topics.sh",
            "--bootstrap-server",
            "kafka:9092",
            "--create",
            "--topic",
            "enfv",
            "--partitions",
            "1",
            "--replication-factor",
            "1",
        )
        src = 'kafka { bootstrap_servers => "kafka:9092" topics => ["enfv"] group_id => "enfv" auto_offset_reset => "earliest" codec => json }'
    (tmp / "pipeline").mkdir(exist_ok=True)
    (tmp / "pipeline/main.conf").write_text(
        "input { "
        + src
        + ' }\noutput { elasticsearch { hosts => ["http://es:9200"] user => "elastic" password => "${PASS}" data_stream => "true" } }'
    )
    run(
        "ls",
        "docker.elastic.co/logstash/logstash:9.5.5",
        "-e",
        "PASS=" + pw,
        "-e",
        "LS_JAVA_OPTS=-Xms512m -Xmx512m",
        "-e",
        "XPACK_MONITORING_ENABLED=false",
        "-e",
        "PIPELINE_WORKERS=2",
        "-e",
        "QUEUE_TYPE=" + ("persisted" if kind == "persisted" else "memory"),
        "-v",
        str(tmp / "pipeline") + ":/usr/share/logstash/pipeline:ro",
    )
    wait(
        lambda: (
            "Pipelines running"
            in subprocess.getoutput("docker logs " + net + "ls 2>&1")
        )
    )
    time.sleep(4)


if __name__ == "__main__":
    if not requests.get(es + "/_data_stream/" + idx, auth=("elastic", pw)).ok:
        api("_data_stream/" + idx, None, "PUT")
    for kind in sys.argv[1:] or [
        "balanced",
        "throughput",
        "scale",
        "latency",
        "memory",
        "persisted",
        "kafka",
    ]:
        relay = kind in ("memory", "persisted", "kafka")
        if relay:
            ls(kind)
        for r in (1, 2):
            for hold in [0, 10] if relay or kind == "balanced" else [0]:
                test(kind, r, hold)
        if relay:
            rm("ls", "kafka")
