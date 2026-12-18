"""Bounded UDP test on a private bridge, synthetic sequence numbers only."""

import base64
import json
import subprocess
import sys
import time
import zlib

if not __debug__:
    raise SystemExit("These throwaway labs require assertions. Run without -O.")

import requests
from lab import api, docker, net, pw, rm, run, save, tmp, wait

clock = time.monotonic


def up():
    p = tmp / "udp-ls"
    p.mkdir(exist_ok=True)
    (p / "main.conf").write_text(
        'input { beats { port=>5044 ssl_enabled=>false } } output { elasticsearch { hosts=>["http://es:9200"] user=>"elastic" password=>"${PASS}" index=>"%{[tagid]}" ilm_enabled=>false data_stream=>false manage_template=>false } }'
    )
    for name in ["u1", "u2"]:
        run(
            name,
            "docker.elastic.co/logstash/logstash:9.5.5",
            "-e",
            "PASS=" + pw,
            "-e",
            "LS_JAVA_OPTS=-Xms384m -Xmx384m",
            "-e",
            "XPACK_MONITORING_ENABLED=false",
            "-e",
            "PIPELINE_WORKERS=1",
            "-v",
            str(p) + ":/usr/share/logstash/pipeline:ro",
        )
    run("send", "python:3.12-alpine", cmd=("sleep", "2400"))


def health(n):
    return (
        "Pipelines running"
        in subprocess.run(
            ["docker", "logs", net + n],
            text=True,
            capture_output=True,
            check=False,
        ).stdout
    )


def receiver(tag, direct, read_buffer="256KiB"):
    cfg = {
        "filebeat.inputs": [
            {
                "type": "udp",
                "id": "rx",
                "host": "0.0.0.0:5514",
                "fields": {"tagid": tag},
                "fields_under_root": True,
                "read_buffer": read_buffer,
            }
        ],
        "http.enabled": True,
        "http.host": "0.0.0.0",
        "setup.ilm.enabled": False,
        "setup.template.enabled": False,
        "queue.mem.events": 3200,
        "queue.mem.flush.timeout": "250ms",
    }
    if direct:
        cfg["output.elasticsearch"] = {
            "hosts": ["http://es:9200"],
            "username": "elastic",
            "password": pw,
            "index": tag,
        }
    else:
        cfg["output.logstash"] = {
            "hosts": ["u1:5044", "u2:5044"],
            "loadbalance": True,
            "timeout": 3,
            "backoff.init": "1s",
            "backoff.max": "2s",
        }
    save(tmp / "fb.yml", cfg)
    run(
        "rx",
        "docker.elastic.co/beats/filebeat:9.5.5",
        "--user",
        "0",
        "-p",
        "127.0.0.1:19506:5066",
        "-v",
        str(tmp / "fb.yml") + ":/usr/share/filebeat/filebeat.yml:ro",
        cmd=("filebeat", "-e", "--strict.perms=false"),
    )
    wait(lambda: requests.get("http://127.0.0.1:19506/inputs/", timeout=2).ok, 35)
    time.sleep(2)


def stats():
    base = "http://127.0.0.1:19506/"
    inp = requests.get(base + "inputs/", timeout=3).json()
    st = requests.get(base + "stats", timeout=3).json()
    return {
        "in": {k: v for k, v in inp[0].items() if isinstance(v, (int, float))},
        "out": st["libbeat"]["output"]["events"],
        "fb": st["filebeat"]["events"],
    }


sender = """import socket,time,json
s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
addr=(socket.gethostbyname('rx'),5514)
rate=RATE
n=rate*8
err=[]
t=time.monotonic()
for i in range(n):
 if i%10==0:
  delta=i/rate-(time.monotonic()-t)
  if delta>0:time.sleep(delta)
 try:s.sendto(('%08d'%i+'x'*248).encode(),addr)
 except OSError:err.append(i)
print(json.dumps(dict(n=n,errors=err,seconds=time.monotonic()-t)))"""


def seq(tag):
    data = api(
        tag + "/_search?scroll=1m",
        {"size": 5000, "sort": ["_doc"], "_source": ["message"]},
    )
    ids = []
    while data["hits"]["hits"]:
        ids.extend(int(h["_source"]["message"][:8]) for h in data["hits"]["hits"])
        data = api("_search/scroll", {"scroll": "1m", "scroll_id": data["_scroll_id"]})
    api("_search/scroll", {"scroll_id": [data["_scroll_id"]]}, "DELETE")
    return sorted(ids)


def trial(r, mode, rate):
    tag = f"udp-{r}-{mode}-{rate}"
    print(tag)
    api(
        tag,
        {
            "settings": {"number_of_replicas": 0, "refresh_interval": "1s"},
            "mappings": {"dynamic": False},
        },
        "PUT",
    )
    receiver(tag, mode == "direct")
    steps = []
    t = clock()
    proc = subprocess.Popen(
        [
            "docker",
            "exec",
            net + "send",
            "python",
            "-c",
            sender.replace("RATE", str(rate)),
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    stop = None
    for i in range(26):
        if i == 2 and mode == "stop":
            stop = subprocess.Popen(
                ["docker", "stop", "-t", "25", net + "u1"], stdout=subprocess.DEVNULL
            )
        a = stats()
        seen = api(tag + "/_count")["count"]
        steps.append([round(clock() - t, 3), seen, a])
        if (
            i >= 12
            and all(x[1] == seen for x in steps[-4:])
            and a["out"].get("active", 0) == 0
        ):
            break
        time.sleep(1)
    sent = json.loads(proc.communicate(timeout=15)[0])
    if stop:
        assert stop.wait(timeout=35) == 0
    rm("rx")
    api(tag + "/_refresh", method="POST")
    ids = seq(tag)
    result = {
        "tag": tag,
        "sent": sent,
        "stored": len(ids),
        "distinct": len(set(ids)),
        "samples": steps,
        "ids": base64.b64encode(zlib.compress(json.dumps(ids).encode())).decode(),
    }
    save("results/" + tag + ".json", result)
    print(sent, len(ids), len(set(ids)), steps[-1])
    api(tag, method="DELETE")
    if stop:
        docker("start", net + "u1")
        time.sleep(18)
        wait(lambda: health("u1"), 85)


if __name__ == "__main__":
    if "setup" in sys.argv:
        up()
    for r in [1, 2]:
        for mode in (
            ["direct", "pair", "stop"] if r == 1 else ["stop", "pair", "direct"]
        ):
            for rate in [500, 8000]:
                trial(r, mode, rate)
    rm("u1", "u2", "send")
