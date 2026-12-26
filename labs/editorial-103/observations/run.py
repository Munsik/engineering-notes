"""Run two isolated, disposable 9.6.0 trials. No external cluster endpoint."""
import json
import hashlib
from pathlib import Path
import subprocess
import sys
import time

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
QUERY = {"size": 0, "track_total_hits": True, "query": {"match_all": {}}}


def docker(*args, **opts):
    return subprocess.check_output(["docker", *args], timeout=120, **opts).decode().strip()


HERE = Path(__file__).resolve().parent
CORPUS = json.loads((HERE.parents[1]/"search/retrieval-layer/corpus.json").read_text())
sys.path.insert(0, str(HERE.parent))
from notifications import expand


def mapping(label):
    settings = {"number_of_replicas": 0, "number_of_shards": 1}
    if label == "sections":
        settings["analysis"] = {"analyzer": {"ko": {"type": "custom", "tokenizer": "nori_tokenizer",
                                "filter": ["lowercase", "nori_part_of_speech", "nori_readingform"]}}}
        props = {key: {"type": "text", "analyzer": "ko"} for key in ["title", "heading", "passage"]}
    elif label == "calls":
        props = {key: {"type": "keyword"} for key in ["experiment", "minute", "service", "request"]}
    else:
        props = {"duration_ms": {"type": "long"}, "conversation": {"type": "keyword"}}
    return {"settings": settings, "mappings": {"dynamic": "strict", "properties": props}}


def datasets():
    docs = []
    for s in CORPUS["sections"]:
        docs.extend([{"index": {"_id": s["doc_id"]+"#"+str(s["section"])}},
                     {"title": s["title"], "heading": s["heading"],
                      "passage": s["title"]+" > "+s["heading"]+"\\n"+s["text"]}])
    yield "sections", 65, docs
    path = HERE.parents[1]/"detection/silencing/results/ech-9.6.0.json"
    bins = expand(json.loads(path.read_text())["notifications_by_policy_minute"]["rep1 every_time"])
    docs = []
    for t in [54, 55]:
        events = sorted(bins)+[(s, t) for s in ("alpha", "beta", "gamma", "eps")]
        events += [(s, t+1) for s in ("alpha", "beta", "gamma")]
        for i, (service, minute) in enumerate(events):
            docs.extend([{"index": {"_id": f"{t}-{i}"}}, {"experiment": str(t), "minute": str(minute),
                         "service": service, "request": f"{t}-{i}"}])
    yield "calls", 194, docs
    docs = []
    for i in range(1, 101):
        # The slowest conversation produces 20 spans. Every other one produces one.
        for j in range(20 if i == 100 else 1):
            docs.extend([{"index": {"_id": f"{i}-{j}"}}, {"conversation": str(i), "duration_ms": i*100}])
    yield "spans", 119, docs


def queries(filename):
    for i,q in enumerate(CORPUS["queries"]):
        for boost in ([1,2] if (i+int(filename[3])) % 2 else [2,1]):
            yield f"q{i}-{boost}", "sections", {"size": 10, "_source": False, "query": {
                "multi_match": {"query": q["q"], "fields": ["title", f"heading^{boost}", "passage"]}}}
    for t in [54, 55]:
        yield f"calls-{t}", "calls", {"size": 0, "query": {"term": {"experiment": str(t)}},
            "aggs": {"services": {"terms": {"field": "service", "size": 10}, "aggs": {
                "minutes": {"terms": {"field": "minute", "size": 60}}}}}}
    yield "durations", "spans", {"size": 0, "aggs": {
        "once": {"terms": {"field": "conversation", "size": 110},
                 "aggs": {"duration": {"max": {"field": "duration_ms"}}}},
        "weighted": {"terms": {"field": "duration_ms", "size": 110}}}}


def capture(path):
    node = docker("create", "--pull=never", "--network", "none", "--memory", "2160m",
                  "--cpus", "2", "-e", "ES_JAVA_OPTS=-Xms768m -Xmx768m",
                  "-e", "discovery.type=single-node", "-e", "node.name=only",
                  "-e", "network.host=127.0.0.1", "-e", "xpack.security.enabled=false",
                  "-e", "xpack.license.self_generated.type=basic",
                  "-e", "ingest.geoip.downloader.enabled=false", IMAGE, "bash", "-ec",
                  "bin/elasticsearch-plugin install --batch file:///tmp/nori.zip && exec bin/elasticsearch")
    try:
        docker("cp", str(plugin), node+":/tmp/nori.zip")
        docker("start", node)
        for _ in range(120):
            if docker("exec", node, "sh", "-c", 'curl -so /dev/null -w "%{http_code}" http://127.0.0.1:9200 || true') == "200":
                break
            time.sleep(1)
        else:
            raise TimeoutError("Elasticsearch startup")
        for _ in range(60):
            license_data = docker("exec", node, "curl", "-sS", "http://127.0.0.1:9200/_license?filter_path=license.type")
            if json.loads(license_data).get("license", {}).get("type") == "basic":
                break
            time.sleep(1)
        else:
            raise TimeoutError("Basic license not confirmed")
        with path.open("x") as out:
            def api(label, method, route, body=None):
                bulk = isinstance(body, str)
                mime = "application/x-ndjson" if bulk else "application/json"
                args = [] if body is None else ["-H", "Content-Type: "+mime, "--data-binary", "@-"]
                start = time.perf_counter_ns()
                reply = docker("exec", "-i", node, "curl", "-sS", "--max-time", "60", "-w", "\n%{http_code}", "-X",
                               method, *args, "http://127.0.0.1:9200/" + route,
                               input=body.encode() if bulk else json.dumps(body).encode() if body is not None else None)
                elapsed = time.perf_counter_ns()-start
                raw, code = reply.rsplit("\n", 1)
                data = json.loads(raw)
                print(json.dumps(dict(step=label, method=method, route=route, body=body, status=int(code), elapsed_ns=elapsed, result=data),
                                 separators=(",", ":")), file=out, flush=True)
                print(label, code, str(data)[:115], flush=True)
                return data

            api("version", "GET", "?filter_path=version.number")
            api("license", "GET", "_license?filter_path=license.type")
            for label, count, lines in datasets():
                api(label+"-index", "PUT", label, mapping(label))
                docs = "".join(json.dumps(x, ensure_ascii=False)+"\n" for x in lines)
                loaded = api(label+"-bulk", "POST", label+"/_bulk?refresh=true&filter_path=errors,items.index.status", docs)
                if loaded["errors"] or len(loaded["items"]) != count:
                    raise ValueError(label)
            for label,index,body in queries(path.name):
                result = api(label, "POST", index+"/_search", body)
                if result["timed_out"] or result["_shards"]["failed"]:
                    raise ValueError(label)
    finally:
        docker("rm", "-fv", node)


if __name__ == "__main__":
    plugin = Path(sys.argv[2]).resolve()
    if hashlib.sha512(plugin.read_bytes()).hexdigest() != "42da7d07eff67f4e0d7c76baf5063d321a78274f6433b1dff6ce427aa666a5e8905d084aa8816e610c50a029fc5b8e44a6b68e49adfb445c0041b4f950608f76":
        raise ValueError("Unexpected analysis-nori ZIP")
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(root / f"run{run}.jsonl")
