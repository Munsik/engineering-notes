"""labs/search 공통 도우미. Elasticsearch 9.5.x 단일 노드, 보안 끔을 전제로 한다.

ES 환경변수로 주소를 바꿀 수 있다(기본 http://localhost:9200).
"""
import json, os, statistics, sys, time
import requests

ES = os.environ.get("ES", "http://localhost:9200")
S = requests.Session()
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "_datagen"))


def es(method, path, body=None, raw=None, ok=(200, 201)):
    data = raw if raw is not None else (json.dumps(body, ensure_ascii=False).encode() if body is not None else None)
    ct = "application/x-ndjson" if raw is not None else "application/json"
    r = S.request(method, ES + path, data=data, headers={"Content-Type": ct}, timeout=3600)
    if ok and r.status_code not in ok:
        raise RuntimeError(f"{method} {path} -> {r.status_code} {r.text[:600]}")
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, r.text


def drop(*names):
    for n in names:
        es("DELETE", f"/_data_stream/{n}", ok=None)
        es("DELETE", f"/{n}?ignore_unavailable=true&allow_no_indices=true", ok=None)


def bulk_load(index, docs, batch=5000, op="index"):
    buf, n = [], 0
    for d in docs:
        buf.append(json.dumps({op: {}}))
        buf.append(json.dumps(d, ensure_ascii=False, separators=(",", ":")))
        if len(buf) >= batch * 2:
            _, r = es("POST", f"/{index}/_bulk", raw=("\n".join(buf) + "\n").encode())
            if r.get("errors"):
                raise RuntimeError(json.dumps(r["items"][0])[:500])
            n += len(buf) // 2
            buf = []
    if buf:
        _, r = es("POST", f"/{index}/_bulk", raw=("\n".join(buf) + "\n").encode())
        if r.get("errors"):
            raise RuntimeError(json.dumps(r["items"][0])[:500])
        n += len(buf) // 2
    es("POST", f"/{index}/_refresh")
    return n


def clear_cache(index):
    es("POST", f"/{index}/_cache/clear")


def timed_search(index, body, runs=30, warmup=3, params=""):
    """같은 요청을 runs번 보내 took(ms)를 모은다. warmup은 버린다."""
    took = []
    for i in range(warmup + runs):
        _, r = es("POST", f"/{index}/_search{params}", body)
        if i >= warmup:
            took.append(r["took"])
    return summarize(took), r


def timed_esql(query, runs=30, warmup=3, extra=None):
    took = []
    for i in range(warmup + runs):
        body = {"query": query}
        if extra:
            body.update(extra)
        t0 = time.perf_counter()
        _, r = es("POST", "/_query", body)
        wall = (time.perf_counter() - t0) * 1000
        if i >= warmup:
            took.append(r.get("took", wall))
    return summarize(took), r


def summarize(xs):
    xs = sorted(xs)
    return {"runs": len(xs), "median_ms": statistics.median(xs), "p90_ms": xs[int(len(xs) * 0.9) - 1],
            "min_ms": xs[0], "max_ms": xs[-1]}


def save(here, name, obj):
    out = os.path.join(here, "results")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, name), "w") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def tokens(index, analyzer=None, text="", field=None, path=None):
    body = {"text": text}
    if analyzer:
        body["analyzer"] = analyzer
    if field:
        body["field"] = field
    _, r = es("POST", (f"/{index}" if index else "") + "/_analyze", body)
    return [t["token"] for t in r["tokens"]]
