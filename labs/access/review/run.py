"""Recreate the ticket and key checks on fresh, offline containers. Never store credentials."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
DOCS = [dict(ticket=str(i), department="AB"[i % 2], contact=f"{i}@example.invalid",
             salary=3000+i*1000) for i in range(4)]
ORDER = ["all", "department", "both", "fields", "both_plus_read"]
BODY = {"size": 4, "track_total_hits": True, "aggs": {"pay": {"avg": {"field": "salary"}}}}


def descriptor(case):
    base = {"names": ["tickets"], "privileges": ["read"]}
    scope = base.copy()
    if case in ("department", "both", "both_plus_read"):
        scope["query"] = {"term": {"department": "A"}}
    if case in ("fields", "both", "both_plus_read"):
        scope["field_security"] = {"grant": ["ticket", "department"]}
    roles = {"first": {"indices": [scope]}}
    if case == "both_plus_read":
        roles["second"] = {"indices": [base]}
    return roles


def docker(*args, **kw):
    return subprocess.check_output(["docker", *args], timeout=120, text=True, **kw).strip()


def run(n):
    password = secrets.token_hex(24)
    cid = docker("run", "-d", "--pull=never", "--network", "none", "--cpus", "2", "--memory", "2050m",
                 "-e", "ES_JAVA_OPTS=-Xms768m -Xmx768m", "-e", "discovery.type=single-node",
                 "-e", "xpack.security.enabled=true", "-e", "xpack.security.http.ssl.enabled=false",
                 "-e", "xpack.license.self_generated.type=trial", "-e", "ingest.geoip.downloader.enabled=false",
                 "-e", "ELASTIC_PASSWORD", IMAGE, env=dict(os.environ, ELASTIC_PASSWORD=password))
    try:
        for _ in range(100):
            if docker("exec", cid, "sh", "-c", 'curl -so /dev/null -w "%{http_code}" http://localhost:9200 || true') == "401":
                break
            time.sleep(1)
        else:
            raise TimeoutError("startup")
        time.sleep(7)
        log = []
        def call(label, method, path, body=None, key=None, expected=200):
            config = ('header = "Authorization: ApiKey '+key+'"' if key else 'user = "elastic:'+password+'"')+'\n'
            if body is not None:
                config += "data-binary = "+json.dumps(json.dumps(body))+"\n"
            raw = docker("exec", "-i", cid, "curl", "-sS", "-K", "-", "--max-time", "60", "-X", method,
                         "-H", "Content-Type: application/json", "-w", "\\n%{http_code}", "http://127.0.0.1:9200/"+path,
                         input=config)
            response, status = raw.rsplit("\n", 1)
            status = int(status)
            if status != expected:
                raise ValueError((label, status, expected))
            data = json.loads(response)
            public = {k:v for k,v in data.items() if k not in ("api_key", "encoded")}
            log.append(dict(step=label, method=method, route=path, body=body, status=status, result=public))
            return data

        call("version","GET","?filter_path=version.number")
        call("license","GET","_license?filter_path=license.type")
        fields = {f: {"type": "long" if f=="salary" else "keyword"} for f in DOCS[0]}
        call("index","PUT","tickets",dict(settings=dict(number_of_shards=1,number_of_replicas=0),
                                          mappings=dict(properties=fields)))
        for i, doc in enumerate(DOCS):
            call("input-"+str(i),"PUT","tickets/_create/"+str(i),doc,expected=201)
        call("refresh","POST","tickets/_refresh")
        def issue(case, ttl="10m"):
            return call(case+"-issue","POST","_security/api_key",
                        dict(name=case,expiration=ttl,role_descriptors=descriptor("both" if case in ("old","new","short") else case)))
        def read(label, item, status=200):
            call(label,"POST","tickets/_search?request_cache=false",BODY,item["encoded"],status)
        def revoke(case, item):
            call(case+"-invalidate","DELETE","_security/api_key",dict(ids=[item["id"]]))
        for case in (ORDER if n == 1 else ORDER[::-1]):
            item = issue(case)
            read(case+"-read", item)
            call(case+"-write","PUT","tickets/_create/check",dict(ticket="check"),item["encoded"],403)
            revoke(case,item)
            read(case+"-retry",item,401)
        old, new = issue("old"), issue("new")
        read("old-before", old)
        read("new-manual", new)
        # A fixed test fixture represents the key a job still has in its configuration.
        job = old
        revoke("old", old)
        read("job-stale",job,401)
        job = new
        read("job-updated",job)
        short = issue("short","4s")
        read("active",short)
        time.sleep(6)
        read("expired",short,401)
        call("expired-metadata","GET","_security/api_key?id="+short["id"]+"&filter_path=api_keys.id,api_keys.invalidated,api_keys.expiration,api_keys.creation")
        read("new-control",new)
        revoke("new", new)
        return log
    finally:
        docker("rm", "-fv", cid)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=False)
    for n in (1,2):
        data = run(n)
        (folder/f"run{n}.jsonl").write_text("".join(json.dumps(row)+"\n" for row in data))
        print(n,len(data),flush=True)
