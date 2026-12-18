"""Two independent batches in one data stream, two passes over the same closed DLQ."""

import json
import subprocess
import time
from pathlib import Path

from lab import api, docker, net, pw, rm, run, tmp, wait

out = Path("results")


def save(name, data):
    (out / (name + ".json")).write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    )


idx = "logs-ops.dlq-default"
esout = 'hosts=>["http://es:9200"] user=>"elastic" password=>"${PASS}" data_stream=>true data_stream_auto_routing=>false data_stream_dataset=>"ops.dlq" data_stream_namespace=>"default"'


def logs():
    return subprocess.run(
        ["docker", "logs", net + "ls"], check=True, capture_output=True, text=True
    ).stdout


def capture(stage):
    api(idx + "/_refresh", method="POST")
    hits = api(idx + "/_search", {"size": 30, "_source": ["qty", "code", "message"]})[
        "hits"
    ]["hits"]
    return {
        "stage": stage,
        "hits": sorted(
            [
                {"key": h["_id"] if len(h["_id"]) == 64 else "auto", **h["_source"]}
                for h in hits
            ],
            key=lambda x: x["message"],
        ),
        "dlq_events": [x for x in logs().splitlines() if x.startswith("TRACE ")],
        "stdout_400_matches": sum(
            "status=>400" in line or 'status"=>400' in line
            for line in logs().splitlines()
        ),
        "stdout_409_matches": sum(
            "status=>409" in line or 'status"=>409' in line
            for line in logs().splitlines()
        ),
    }


def launch(config, stage):
    p = tmp / "conf"
    p.mkdir(exist_ok=True)
    (p / "main.conf").write_text(config)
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
        "PIPELINE_WORKERS=1",
        "-e",
        "DEAD_LETTER_QUEUE_ENABLE=true",
        "-v",
        str(p) + ":/usr/share/logstash/pipeline:ro",
        "-v",
        net + "dlq:/usr/share/logstash/data",
        cmd=("logstash", "--pipeline.id", stage),
    )
    wait(lambda: "Pipelines running" in logs())
    time.sleep(12)
    result = capture(stage)
    print(
        stage,
        len(result["hits"]),
        result["stdout_400_matches"],
        result["stdout_409_matches"],
        len(result["dlq_events"]),
    )
    save("dlq-" + stage, result)
    docker("stop", "-t", "30", net + "ls")
    rm("ls")


def replay(stage):
    return """
input { dead_letter_queue {
 path => "/usr/share/logstash/data/dead_letter_queue"
 pipeline_id => "main"
 commit_offsets => true
 clean_consumed => false
 sincedb_path => "/usr/share/logstash/data/READER.sincedb"
} }
filter {
 if [@metadata][dead_letter_queue][reason] =~ /cannot be changed from type/ {
   mutate { add_field => { "[@metadata][old]" => "match" } }
 } else { mutate { add_field => { "[@metadata][old]" => "miss" } } }
 if [@metadata][dead_letter_queue][reason] =~ /failed to parse field .qty./ and [qty] =~ /^[0-9]+ units$/ {
   mutate { gsub => ["qty"," units$",""] }
   mutate { convert => {"qty"=>"integer"} add_field => { "[@metadata][fixed]" => "yes" } }
   fingerprint {source=>["message","[host][name]","@timestamp"] concatenate_sources=>true method=>"SHA256" target=>"[@metadata][replay_id]"}
 }
}
output {
 stdout { codec=>line { format=>"TRACE %{message} %{[@metadata][old]} %{qty} %{[@metadata][dead_letter_queue][reason]}" } }
 if [@metadata][fixed] {elasticsearch { ESOUT document_id=>"%{[@metadata][replay_id]}" }}
}""".replace("READER", stage).replace("ESOUT", esout)


def perform(strict):
    assert net + "dlq" not in docker("volume", "ls", "-q").splitlines()
    api(
        "_index_template/ops-dlq",
        {
            "index_patterns": [idx],
            "priority": 555,
            "data_stream": {},
            "template": {
                "settings": {
                    "number_of_replicas": 0,
                    **({"index.mapping.ignore_malformed": False} if strict else {}),
                },
                "mappings": {
                    "properties": {
                        "qty": {"type": "integer"},
                        "code": {"type": "integer"},
                    }
                },
            },
        },
        "PUT",
    )
    api("_data_stream/" + idx, method="PUT")
    docs = [
        {"message": str(i) + "-" + key, "host": {"name": "app"}, "qty": q, "code": c}
        for i in (1, 2)
        for key, q, c in [
            ("ok", 1, 200),
            ("a", "3 units", 200),
            ("b", "4 units", 200),
            ("other", 2, "bad"),
        ]
    ]
    lines = ",".join("'" + json.dumps(x) + "'" for x in docs)
    launch(
        "input {generator { count=>1 lines=>["
        + lines
        + "] codec=>json }} output {elasticsearch { "
        + esout
        + " }}",
        "main",
    )
    for name in ["retry1", "retry2"]:
        launch(replay(name), name)
