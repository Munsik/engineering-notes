"""Isolated ES 9.6 bulk experiment. No published ports or host directories."""
import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
ORDER = [(1, 1000), (20, 1000), (20, 5000), (1, 5000)]
N = 20000


def make(i):
    body = {"seq": i, "host": f"h{i%50:02}", "payload": hashlib.shake_256(str(i).encode()).hexdigest(350)}
    return '{"create":{}}\n' + json.dumps(body, separators=(',', ':')) + '\n'


def docker(*args, data=None):
    return subprocess.check_output(["docker", *args], input=data, text=True, timeout=90).strip()


def capture(n, docs):
    image = docker("image", "inspect", "-f", "{{.Id}}", IMAGE)
    cid = docker("run", "--pull=never", "-d", "--network", "none", "--cpus", "1",
                 "--memory", "1800m", "-e", "ES_JAVA_OPTS=-Xms640m -Xmx640m",
                 "-e", "discovery.type=single-node", "-e", "xpack.security.enabled=false",
                 "-e", "xpack.ml.enabled=false", "-e", "ingest.geoip.downloader.enabled=false",
                 IMAGE)
    try:
        def request(method, route, data=None):
            args = ["exec", "-i", cid, "curl", "-fsS", "--max-time", "60", "-X", method,
                    "-w", "\\n%{http_code} %{time_total}", "http://127.0.0.1:9200/" + route]
            if data:
                args += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
            raw, meta = docker(*args, data=data).rsplit("\n", 1)
            status, seconds = meta.split()
            assert status == '200'
            return json.loads(raw), round(float(seconds)*1e6)

        for _ in range(90):
            if docker("exec", cid, "sh", "-c",
                      "curl -fs 'http://127.0.0.1:9200/_cluster/health?wait_for_status=yellow' >/dev/null && curl -fs http://127.0.0.1:9200/_license | grep -q basic && echo up || true"):
                break
            time.sleep(2)
        else:
            raise TimeoutError('node startup')
        results = {'node': request('GET','?filter_path=version.number')[0],
                   'license': request('GET','_license?filter_path=license.type')[0],
                   'image': image, 'platform': platform.machine(), 'python': platform.python_version(),
                   'sha256': digest(docs), 'run': n, 'cases': []}
        for j, (p,b) in enumerate([(1,1000)] + ORDER[::(1 if n==1 else -1)]):
            idx = f'bulk-{j}'
            cfg = {'settings': {'number_of_shards':p,'number_of_replicas':0,'refresh_interval':'30s'},
                   'mappings':{'properties':{'seq':{'type':'long'},'host':{'type':'keyword'},'payload':{'type':'text'}}}}
            reply, _ = request('PUT', idx+'?wait_for_active_shards=all', json.dumps(cfg))
            assert reply['shards_acknowledged']
            requests = []
            length = N if j else 3000
            for start in range(0, length, b):
                payload = ''.join(docs[start:start+b])
                body, us = request('POST',idx+'/_bulk?filter_path=took,errors',payload)
                requests.append([len(payload), us, body['took'], body['errors']])
                assert body['errors'] is False
            request('POST',idx+'/_refresh')
            stats = request('GET',idx+'/_stats?filter_path=_all.primaries.docs.count,_all.primaries.bulk.total_operations')[0]
            results['cases'].append([p,b,requests,stats['_all']['primaries']])
        return results
    finally:
        docker("rm","-fv",cid)


def digest(docs):
    return hashlib.sha256(''.join(docs).encode()).hexdigest()


def verify(run,n,docs):
    assert run['node']['version']['number']=='9.6.0' and run['license']['license']['type']=='basic'
    assert run['sha256']==digest(docs) and run['run']==n
    assert [(p,b) for p,b,*_ in run['cases']] == [(1,1000)] + ORDER[::(1 if n==1 else -1)]
    for j,(p,b,reqs,stats) in enumerate(run['cases']):
        size = N if j else 3000
        assert len(reqs)*b == size == stats['docs']['count']
        assert stats['bulk']['total_operations']==p*len(reqs)
        for k,(length, us, took, err) in enumerate(reqs):
            assert length==len(''.join(docs[k*b:(k+1)*b])) and us>0 and took>=0 and err is False
        if j:
            print(n,p,b,round(size*1e6/sum(r[1] for r in reqs)),stats['bulk']['total_operations'])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    docs=[make(i) for i in range(N)]
    for n in (1,2):
        if sys.argv[1:]==["--run"]:
            result=capture(n,docs)
            print(json.dumps(result,separators=(',',':')),flush=True)
        else:
            result=json.loads(Path(__file__).with_name(f'run{n}.json').read_text())
        verify(result,n,docs)
    if sys.argv[1:] != ["--run"]:
        for lang in ('','en'):
            page = (Path(__file__).resolve().parents[3] / 'src/content/docs' / lang / 'data/04-shards-and-bulk.md').read_text()
            for n in (1,2):
                rec = json.loads(Path(__file__).with_name(f'run{n}.json').read_text())
                for p,b,reqs,stats in rec['cases'][1:]:
                    rate = round(N*1e6/sum(r[1] for r in reqs))
                    key = f'| {p} | {b:,} | {stats["bulk"]["total_operations"]} |'
                    line, = [s for s in page.splitlines() if s.startswith(key)]
                    assert line.split('|')[3+n].strip() == f'{rate:,}'
