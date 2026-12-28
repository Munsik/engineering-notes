"""11편(job이 수백 개를 넘을 때) 실험 스크립트.

실험
  alloc     빈 job(N개, model_memory_limit 16mb, datafeed 없음)을 만들고 동시에 열어,
            모두 opened가 될 때까지 걸린 시간과 ML node 메모리를 기록한다.
  split     같은 데이터(../operating-loop/gen_metrics.py)를 host 50대별 job 50개와
            partition job 1개로 돌려 model_bytes를 비교한다.
  upgrade   job이 열린 상태에서 upgrade mode를 켜고 끌 때 걸리는 시간과 재할당 시간을 잰다.
  cleanup   두 접두사와 일치하는 기존 작업까지 강제로 종료하고 삭제한다.

본문의 ECH 9.5.5 수치는 콘솔을 사용한 별도 실험이다. 이 코드는 당시 실행 순서와 관측 대상을 재현하지 않는다.
격리한 전용 배포에서만 실행한다. upgrade는 전체 ML 작업에 영향을 준다. README.md를 먼저 확인한다.

사용법:
    ES=https://... ES_API_KEY=... python3 many_jobs.py alloc --count 500
    python3 many_jobs.py split
    python3 many_jobs.py upgrade
    python3 many_jobs.py cleanup
"""
import argparse, concurrent.futures as cf, json, os, time
import requests

ES = os.environ.get("ES", "http://localhost:9200")
S = requests.Session()
S.headers["Content-Type"] = "application/json"
if os.environ.get("ES_API_KEY"):
    S.headers["Authorization"] = "ApiKey " + os.environ["ES_API_KEY"]


def es(method, path, body=None):
    r = S.request(method, ES + path, data=json.dumps(body) if body is not None else None, timeout=900)
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, r.text


def ml_memory():
    _, m = es("GET", "/_ml/memory/_stats")
    return [{"node": n["name"], "ad_bytes": n["mem"]["ml"]["anomaly_detectors_in_bytes"],
             "max_bytes": n["mem"]["ml"]["max_in_bytes"]} for n in m["nodes"].values() if "ml" in n["roles"]]


def states(pattern):
    _, s = es("GET", f"/_ml/anomaly_detectors/{pattern}/_stats?filter_path=jobs.state,jobs.node.name")
    assigned = sum(1 for j in s.get("jobs", []) if j["state"] == "opened" and j.get("node"))
    waiting = sum(1 for j in s.get("jobs", []) if j["state"] in ("opened", "opening") and not j.get("node"))
    return assigned, waiting


def wait_assigned(pattern, target, t0, timeout=1800):
    trace = []
    while time.time() - t0 < timeout:
        a, w = states(pattern)
        trace.append([round(time.time() - t0, 1), a, w])
        if a >= target:
            break
        time.sleep(5)
    return trace


def alloc(count):
    ids = [f"lab-many-{i + 1:04d}" for i in range(count)]
    body = {"description": "job 수 실험용", "groups": ["lab-many"],
            "analysis_config": {"bucket_span": "15m", "detectors": [{"function": "count"}]},
            "data_description": {"time_field": "@timestamp"}, "analysis_limits": {"model_memory_limit": "16mb"}}
    with cf.ThreadPoolExecutor(20) as ex:
        list(ex.map(lambda i: es("PUT", f"/_ml/anomaly_detectors/{i}", body), ids))
    t0 = time.time()
    with cf.ThreadPoolExecutor(25) as ex:
        opened = list(ex.map(lambda i: es("POST", f"/_ml/anomaly_detectors/{i}/_open", {"timeout": "10m"}), ids))
    api_sec = round(time.time() - t0, 1)
    trace = wait_assigned("lab-many-*", count, t0, timeout=900)
    _, s = es("GET", "/_ml/anomaly_detectors/lab-many-*/_stats?filter_path=jobs.job_id,jobs.state,jobs.assignment_explanation")
    waiting = [j for j in s["jobs"] if j["state"] == "opening"]
    print(json.dumps({"count": count, "open_api_sec": api_sec, "trace": trace, "memory": ml_memory(),
                      "open_errors": [o[1] for o in opened if isinstance(o[1], dict) and o[1].get("error")][:3],
                      "waiting_example": waiting[:2]}, ensure_ascii=False, indent=1))


def split():
    hosts = [f"h{i + 1:02d}" for i in range(50)]
    end = None
    _, c = es("POST", "/lab-loop-metrics/_search", {"size": 0, "aggs": {"m": {"max": {"field": "@timestamp"}}}})
    end = int(c["aggregations"]["m"]["value"]) + 1

    def one(h):
        jid = f"lab-split-{h}"
        es("PUT", f"/_ml/anomaly_detectors/{jid}", {
            "description": "host 하나만 보는 job (partition 비교용)", "groups": ["lab-split"],
            "analysis_config": {"bucket_span": "15m", "detectors": [{"function": "high_mean", "field_name": "latency_ms"}],
                                "influencers": ["service.name"]},
            "data_description": {"time_field": "@timestamp"}, "analysis_limits": {"model_memory_limit": "16mb"},
            "results_index_name": "lab-split"})
        es("PUT", f"/_ml/datafeeds/datafeed-{jid}", {"job_id": jid, "indices": ["lab-loop-metrics"],
                                                    "query": {"term": {"host.name": h}}})
        es("POST", f"/_ml/anomaly_detectors/{jid}/_open")
        es("POST", f"/_ml/datafeeds/datafeed-{jid}/_start", {"end": str(end)})

    with cf.ThreadPoolExecutor(25) as ex:
        list(ex.map(one, hosts))
    es("PUT", "/_ml/anomaly_detectors/lab-split-partition", {
        "description": "host.name partition 한 job (비교용)", "groups": ["lab-split"],
        "analysis_config": {"bucket_span": "15m",
                            "detectors": [{"function": "high_mean", "field_name": "latency_ms", "partition_field_name": "host.name"}],
                            "influencers": ["service.name", "host.name"]},
        "data_description": {"time_field": "@timestamp"}, "analysis_limits": {"model_memory_limit": "256mb"},
        "results_index_name": "lab-split"})
    es("PUT", "/_ml/datafeeds/datafeed-lab-split-partition", {"job_id": "lab-split-partition", "indices": ["lab-loop-metrics"]})
    es("POST", "/_ml/anomaly_detectors/lab-split-partition/_open")
    es("POST", "/_ml/datafeeds/datafeed-lab-split-partition/_start", {"end": str(end)})
    while True:
        _, s = es("GET", "/_ml/anomaly_detectors/lab-split-*/_stats")
        if all(j["state"] == "closed" for j in s["jobs"]):
            break
        time.sleep(10)
    single = [j for j in s["jobs"] if j["job_id"] != "lab-split-partition"]
    part = next(j for j in s["jobs"] if j["job_id"] == "lab-split-partition")
    print(json.dumps({
        "split_jobs": len(single),
        "split_model_bytes_sum": sum(j["model_size_stats"]["model_bytes"] for j in single),
        "split_model_bytes_one": single[0]["model_size_stats"]["model_bytes"],
        "partition_model_bytes": part["model_size_stats"]["model_bytes"],
        "partition_count": part["model_size_stats"]["total_partition_field_count"]}, indent=1))


def upgrade():
    t0 = time.time()
    es("POST", "/_ml/set_upgrade_mode?enabled=true&timeout=300s")
    enable_sec = round(time.time() - t0, 1)
    print("enabled", enable_sec, states("_all"), ml_memory())
    t0 = time.time()
    es("POST", "/_ml/set_upgrade_mode?enabled=false&timeout=300s")
    a, w = states("_all")
    trace = wait_assigned("_all", a + w, t0)
    print(json.dumps({"enable_sec": enable_sec, "reassign_trace": trace}, indent=1))


def cleanup():
    for p in ("lab-many-*", "lab-split-*"):
        es("POST", f"/_ml/datafeeds/datafeed-{p}/_stop?force=true&allow_no_match=true")
        es("POST", f"/_ml/anomaly_detectors/{p}/_close?force=true&allow_no_match=true")
        _, s = es("GET", f"/_ml/anomaly_detectors/{p}?filter_path=jobs.job_id&allow_no_match=true")
        ids = [j["job_id"] for j in s.get("jobs", [])]
        with cf.ThreadPoolExecutor(20) as ex:
            list(ex.map(lambda i: es("DELETE", f"/_ml/anomaly_detectors/{i}?force=true"), ids))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("exp", choices=["alloc", "split", "upgrade", "cleanup"])
    ap.add_argument("--count", type=int, default=500)
    a = ap.parse_args()
    {"alloc": lambda: alloc(a.count), "split": split, "upgrade": upgrade, "cleanup": cleanup}[a.exp]()
