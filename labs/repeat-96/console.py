"""Generate Kibana Dev Tools batches. No HTTP calls or credentials."""
import hashlib
import json
import sys
import uuid
from pathlib import Path

root = Path(__file__).resolve().parent
out = Path(sys.argv[1])
out.mkdir(exist_ok=False)
p = "enlab-" + uuid.uuid4().hex[:10] + "-"
settings = {"number_of_shards": 1, "number_of_replicas": 0, "refresh_interval": "-1"}
index_names, job_ids = [], []
J, F = "_ml/anomaly_detectors/", "_ml/datafeeds/"
end = 1797465600000
start = end - 14*86400000


def emit(name, requests):
    (out / (name+".console")).write_text("\n\n".join(requests)+"\n")


def encode(x):
    return json.dumps(x, separators=(",", ":"))


def req(path, body):
    return path+"\n"+encode(body)


def put(n, fields):
    index_names.append(n)
    props = {field: {"type": typ} for field, typ in fields.items()}
    return req("PUT "+n, {"settings": settings, "mappings": {"properties": props}})


def bulk(n, docs, prefix=""):
    lines = [f"POST {n}/_bulk?refresh=true&filter_path=errors,items.*.error"]
    for i, doc in enumerate(docs):
        lines.extend([encode({"create": {"_id": prefix+str(i)}}), encode(doc)])
    return "\n".join(lines)


def q(n, s):
    return req("POST _query?filter_path=took,is_partial,values,documents_found", {"query": f"FROM {n} | {s}"})


def setup():
    fields = {"message": "text", "service.name": "keyword"}
    services = "payment checkout cart auth search inventory shipping user".split()
    prev = p+"rt-g0"
    ops = [put(prev, fields), bulk(prev, [{"message": "request handled", "service.name": services[i%8]}
                                         for i in range(64)])]
    for i in range(1, 6):
        n = p+"rt"+(f"-g{i}" if i < 5 else "")
        ops.append(put(n, fields))
        for j in range(5):
            ops.append(req("POST _reindex?filter_path=created,failures,timed_out,version_conflicts", {
                "source": {"index": prev}, "dest": {"index": n, "op_type": "create"},
                "script": {"source": f"ctx._id = '{j}-' + ctx._id"}}))
        ops.append(f"POST {n}/_refresh")
        prev = n
    emit("01-input", ops)


def search():
    n = p+"rt"
    expr = 'CONCAT(message, " ", service.name)'
    text = f'EVAL m = TO_TEXT({expr}) | WHERE '
    indexed = 'WHERE service.name == "payment"'
    conditions = [indexed, f'EVAL m = {expr} | WHERE MATCH(m, "payment")',
                  f'EVAL m = {expr} | WHERE MATCH(m, "request handled payment")',
                  text+'MATCH(m, "payment")', text+'MATCH_PHRASE(m, "handled payment")',
                  text+'MATCH(m, "payment cart", {"operator": "OR"})',
                  indexed+' | '+text+'MATCH(m, "payment")']
    orders = ["0123456", "6543210", "2345601", "1065432"]
    emit("02-runtime", [q(n, "STATS c=COUNT(*) BY service.name | SORT service.name")] +
         [q(n, conditions[int(i)]+" | STATS c = COUNT(*)") for order in orders for i in order])
    pages = [{"terms": {"field": "service.name", "size": 3}}]
    for after in [None, "checkout", "search", "user"]:
        comp = {"size": 3, "sources": [{"svc": {"terms": {"field": "service.name"}}}]}
        if after:
            comp["after"] = {"svc": after}
        pages.append({"composite": comp})
    emit("03-aggregation", [req(f"POST {n}/_search?request_cache=false&filter_path=took,timed_out,_shards.failed,aggregations",
                                {"size": 0, "aggs": {"s": page}}) for page in pages]*2)


def reconcile():
    cases = [list(range(1,11)), [2,3,4,4,4,5,6,7,8,9], [1,2,3,4,4,4,6,7,8,10], [2,3,4,4,4,5,6,7,8,9,11]]
    docs = [{"labels.seq": v, "labels.run": str(i)} for i, case in enumerate(cases) for v in case]
    fields = {"labels.seq": "long", "labels.run": "keyword"}
    span = ("STATS copies = COUNT(*) BY labels.seq | STATS received = COUNT(*), "
            "duplicated = SUM(CASE(copies > 1, 1, 0)), min_seq = MIN(labels.seq), max_seq = MAX(labels.seq) "
            "| EVAL expected = max_seq - min_seq + 1, missing = expected - received "
            "| KEEP received, duplicated, min_seq, max_seq, expected, missing")
    known = ("WHERE labels.seq >= 1 AND labels.seq <= 10 | STATS copies = COUNT(*) BY labels.seq "
             "| STATS received = COUNT(*), stored = SUM(copies), duplicated = SUM(CASE(copies > 1, 1, 0)) "
             "| EVAL missing = 10 - received, extra = COALESCE(stored, 0::long) - received "
             "| KEEP received, stored, duplicated, missing, extra")
    seq, mig, mapping = [], [], []
    for r in ("1", "2"):
        src, dst = p+"seq"+r, p+"dest"+r
        seq.extend([put(src, fields), bulk(src, docs)])
        seq.extend(q(src, f'WHERE labels.run == "{i}" | '+s) for i in range(4) for s in (span, known))
        check = q(dst, "STATS docs=COUNT(*),seq_sum=SUM(labels.seq)")
        mig.append(put(dst, fields))
        for i in range(3):
            if i == 1:
                mig.append(req(f"POST {dst}/_update/0?refresh=true", {"doc": {"labels.seq": 99}}))
            dest = {"index": dst}
            if i < 2:
                dest["op_type"] = "create"
            mig.extend([req("POST _reindex?refresh=true&filter_path=took,created,updated,total,version_conflicts,failures,timed_out",
                            {"conflicts": "proceed", "source": {"index": src}, "dest": dest}), check])
        probe = req(f"POST {dst}/_search?request_cache=false&filter_path=took,timed_out,_shards.failed,hits.total,aggregations",
                    {"size": 0, "aggs": {"covered": {"filter": {"exists": {"field": "labels.run.raw"}}}}})
        field = {"type": "keyword", "fields": {"raw": {"type": "keyword"}}}
        mapping.extend([req(f"PUT {dst}/_mapping", {"properties": {"labels.run": field}}), probe,
                        req(f"POST {dst}/_update_by_query?refresh=true&filter_path=took,timed_out,total,updated,version_conflicts,failures",
                            {"query": {"match_all": {}}}), probe])
    for name, ops in zip(["04-sequence", "05-migration", "06-mapping"], [seq, mig, mapping]):
        emit(name, ops)


def jobs(split):
    label = "split" if split else "ad"
    n = p+label
    variants = [f"h{i:02}" for i in range(1,51)]+["partition"] if split else ["5m","15m","1h","skip","dual"]
    inputs = []
    if split:
        sys.path.insert(0, str(root.parent / "anomaly-detection/operating-loop"))
        from gen_metrics import samples
        base = p+"base"
        inputs = [put(base, {"i": "integer"}), bulk(base, [{"i": i} for i in range(4032)]),
                  put(n, {"@timestamp": "date", "host.name": "keyword", "service.name": "keyword", "latency_ms": "double"})]
        values = [[] for _ in range(50)]
        for i, sample in enumerate(samples(start, end)):
            values[i%50].append(round(10*sample["latency_ms"]))
        if hashlib.sha256(encode(values).encode()).hexdigest() != "3f8ac25f8042b76d1263b462f0deb505be71ff12b6ddafcbac4ce8669f9e3abc":
            raise ValueError("Input differs from the ECH run")
        for i, latencies in enumerate(values):
            script = {"source": "int i=ctx._source.i; ctx._id=params.h+'-'+i; ctx._source=['@timestamp':1796256000000L+300000L*i,'host.name':params.h,'service.name':params.s,'latency_ms':params.l[i]/10.0];",
                      "params": {"h": variants[i], "s": f"svc-{i%5}", "l": latencies}}
            inputs.append(req("POST _reindex?filter_path=created,failures,timed_out,version_conflicts",
                              {"source": {"index": base}, "dest": {"index": n, "op_type": "create"}, "script": script}))
            if i in (0,49):
                inputs.append(f"POST {n}/_refresh")
        inputs.append(q(n, "STATS n=COUNT(*) BY host.name | STATS hosts=COUNT(*),lo=MIN(n),hi=MAX(n),total=SUM(n)"))
    else:
        inputs.append(put(n, {"@timestamp": "date", "latency_ms": "double", "errors": "long"}))
        docs = [{"@timestamp": start+i*300000, "latency_ms": 50+(7*i)%11+150*(3960<=i<3963),
                 "errors": 1+25*(3960<=i<3963)} for i in range(4032)]
        inputs.extend(bulk(n, docs[i*1008:(i+1)*1008], f"{i}-") for i in range(4))
        inputs.append(q(n, "STATS n=COUNT(*), spikes=COUNT(*) WHERE latency_ms > 100, lo=MIN(`@timestamp`),hi=MAX(`@timestamp`)"))
    emit(label+"-0-input", inputs)
    for r in (1,2):
        prefix = n+f"-r{r}-"
        ops = []
        for v in (variants if r==1 else reversed(variants)):
            name = prefix+v
            job_ids.append(name)
            detector = {"function": "high_mean", "field_name": "latency_ms"}
            config = {"bucket_span": v if v in ("5m","1h") else "15m", "detectors": [detector]}
            feed = {"job_id": name, "indices": [n], "frequency": "5m"}
            if split:
                config["influencers"] = ["service.name"]
                if v == "partition":
                    detector["partition_field_name"] = "host.name"
                    config["influencers"].append("host.name")
                else:
                    feed["query"] = {"term": {"host.name": v}}
            if v == "skip":
                detector["custom_rules"] = [{"actions": ["skip_result"], "conditions": [
                    {"applies_to": "actual", "operator": "gt", "value": 120}]}]
            if v == "dual":
                config["detectors"].append({"function": "high_mean", "field_name": "errors"})
            body = {"analysis_config": config, "analysis_limits": {"model_memory_limit": "256mb" if v=="partition" else "16mb"},
                    "data_description": {"time_field": "@timestamp"}}
            ops.extend([req(f"PUT {J}{name}?filter_path=job_id", body), req(f"PUT {F}{name}?filter_path=datafeed_id", feed),
                        f"POST {J}{name}/_open?filter_path=opened",
                        req(f"POST {F}{name}/_start", {"start": str(start), "end": str(end)})])
        emit(f"{label}-{r}-start", ops)
        stats = f"GET {J}{prefix}*/_stats?filter_path=jobs.job_id,jobs.state,jobs.data_counts.processed_record_count,jobs.model_size_stats.model_bytes,jobs.model_size_stats.memory_status"
        if split:
            stats += ",jobs.model_size_stats.total_partition_field_count"
        reads = [stats]
        if not split:
            for v in variants:
                reads.append(req(f"GET {J}{prefix}{v}/results/records?filter_path=count,records.timestamp,records.detector_index,records.actual,records.typical,records.record_score,records.initial_record_score,records.is_interim",
                                 {"start": str(end-21600000), "end": str(end-18000000), "page": {"size": 100},
                                  "exclude_interim": True, "sort": "timestamp"}))
        emit(f"{label}-{r}-stats", reads)


emit("00-preflight", ["GET /?filter_path=version.number,version.lucene_version",
                      "GET _cluster/health?filter_path=status,number_of_data_nodes,initializing_shards,relocating_shards,number_of_pending_tasks",
                      f"GET _cat/indices/{p}*?h=index", f"GET {J}{p}*?allow_no_match=true&filter_path=count",
                      f"GET {F}{p}*?allow_no_match=true&filter_path=count"])
setup()
search()
reconcile()
jobs(False)
jobs(True)
emit("cleanup-jobs", [f"DELETE {J}{name}?wait_for_completion=true" for name in job_ids])
emit("cleanup-indices", ["DELETE "+name for name in index_names])
