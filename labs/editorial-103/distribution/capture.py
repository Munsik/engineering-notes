"""Capture primary placement and replica selection in two isolated 9.6.0 runs."""
import json
import secrets
import subprocess
import sys
from pathlib import Path

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
CLIENT = "python:3.12-alpine"
SCRIPT = r'''
import concurrent.futures, json, sys, time, urllib.request

def req(path, data=None, method=None, host="a"):
    bulk = isinstance(data,bytes)
    url = "http://"+host+":9200/"+path
    r = urllib.request.Request(url, method=method, data=data if bulk or data is None else json.dumps(data).encode(),
        headers={"Content-Type":"application/x-ndjson" if bulk else "application/json"})
    with urllib.request.urlopen(r, timeout=65) as f:
        return json.load(f)

for _ in range(85):
    try:
        ready=req("_cluster/health?wait_for_nodes=2&timeout=4s")
        if ready['number_of_data_nodes']==2: break
    except OSError: pass
    time.sleep(1)
else: raise TimeoutError("cluster")
names = {k:v["name"] for k,v in req("_nodes?filter_path=nodes.*.name")["nodes"].items()}
assert set(names.values())=={"a","b"}
def stats(name):
    data = req(name+"/_stats/docs,indexing,search?level=shards")["indices"][name]["shards"]
    return sorted([int(k), names[s["routing"]["node"]], s["routing"]["primary"], s["docs"]["count"],
                  s["indexing"]["index_total"], s["search"]["query_total"]] for k,copies in data.items() for s in copies)

def green(name):
    r = req("_cluster/health/"+name+"?wait_for_status=green&wait_for_no_relocating_shards=true&timeout=45s")
    assert not r["timed_out"] and r["status"]=="green"

def arm(name,p,n):
    settings={"number_of_shards":p,"number_of_replicas":0,"refresh_interval":"-1",
              "routing.allocation.total_shards_per_node":1}
    assert req(name, {"settings":settings,"mappings":{"properties":{"v":{"type":"integer"}}}},"PUT")["acknowledged"]
    green(name)
    payloads = [(''.join('{"index":{}}\n'+json.dumps({"v":i%100})+'\n' for i in range(j,j+500))).encode()
                for j in range(0,n,500)]
    def send(body):
        r=req(name+"/_bulk?filter_path=errors,took",body)
        assert r["errors"] is False
        return r["took"]
    def search(i):
        r=req(name+"/_search?request_cache=false", {"size":0,"track_total_hits":True,
              "query":{"range":{"v":{"lt":i+1}}}},host='ab'[i%2])
        assert r["_shards"]["successful"]==p and not r["timed_out"]
        assert r["hits"]["total"]=={"value":(i+1)*n//100,"relation":"eq"}
        return r["hits"]["total"]["value"]
    result = dict(name=name,primaries=p,n=n)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        t=time.monotonic_ns()
        result["bulk_took_ms"]=list(pool.map(send,payloads))
        result["elapsed_ns"]=time.monotonic_ns()-t
        assert req(name+"/_refresh",method="POST")["_shards"]["failed"]==0
        result["written"]=stats(name)
        assert sum(x[3] for x in result["written"])==n
        if p==1:
            for replicas in [0,1]:
                if replicas:
                    assert req(name+"/_settings",{"number_of_replicas":1},"PUT")["acknowledged"]
                    green(name)
                before=stats(name)
                totals=list(pool.map(search,range(32)))
                result["replicas_"+str(replicas)]=dict(before=before,after=stats(name),hits=totals)
    return result

run=int(sys.argv[1])
arms=[arm('warm',1,3000)]
for p in ([1,2] if run==1 else [2,1]):
    arms.append(arm('case-'+str(p),p,20000))
print(json.dumps({"run":run,"version":req("")["version"]["number"],"license":req("_license")["license"]["type"],"arms":arms}))
'''


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=360).strip()


def trial(run):
    label = "notes-" + secrets.token_hex(6)
    ids = []
    docker("network", "create", "--internal", label)
    try:
        for name in ("a", "b"):
            settings = ["node.name=" + name, "cluster.name=" + label, "cluster.initial_master_nodes=a,b",
                        "discovery.seed_hosts=a,b", "xpack.security.enabled=false", "xpack.ml.enabled=false","node.store.allow_mmap=false",
                        "ingest.geoip.downloader.enabled=false", "ES_JAVA_OPTS=-Xms640m -Xmx640m"]
            ids.append(docker("run", "--pull=never", "-d", "--network", label, "--network-alias", name,
                              "--cpus", "1", "--memory", "1700m", *[v for s in settings for v in ("-e", s)], IMAGE))
        r = json.loads(docker("run", "--pull=never", "--rm", "--network", label, "--memory", "200m",
                              CLIENT, "python", "-c", SCRIPT, str(run)))
        r["images"] = {image:docker("image","inspect","-f","{{.Id}}",image) for image in (IMAGE,CLIENT)}
        r["docker"] = docker("info","--format","{{.ServerVersion}} {{.NCPU}} {{.MemTotal}}")
        return r
    finally:
        for cid in ids:
            subprocess.run(["docker","rm","-fv",cid],stdout=subprocess.DEVNULL,check=False)
        docker("network","rm",label)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit("Use python3 -B capture.py NEW_DIRECTORY with assertions enabled")
    dest = Path(sys.argv[1])
    dest.mkdir(mode=0o700)
    for run in (1,2):
        capture = trial(run)
        (dest / f"run{run}.json").write_text(json.dumps(capture, indent=2)+"\n")
        print("completed",run,flush=True)
