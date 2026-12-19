"""Run four isolated Filebeat / Logstash trials using cached images and a private Docker network."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time

ES = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
LS = 'docker.elastic.co/logstash/logstash:9.5.5'
FB = 'docker.elastic.co/beats/filebeat:9.5.5'
PYTHON = 'python:3.12-alpine'
# This program runs inside the synthetic sender, on the same private network.
CLIENT = r'''
import collections, hashlib, json, socket, sys, threading, time, urllib.request

index = sys.argv[1]
def query(path, body=None, method=None):
    req = urllib.request.Request("http://"+path, data=None if body is None else json.dumps(body).encode(),
            method=method, headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req, timeout=15) as f:
        return json.load(f)

es = "es:9200/" + index
assert query(es, {"settings":{"number_of_shards":1,"number_of_replicas":0,"refresh_interval":"1s"},
                  "mappings":{"dynamic":False,"properties":{"message":{"type":"keyword"}}}}, "PUT")["acknowledged"]
fb = "rx:5066/"
for i in range(60):
    try:
        if query(fb+"inputs/"): break
    except OSError: pass
    time.sleep(1)
else: raise TimeoutError("input")
time.sleep(2)
addr = socket.gethostbyname("rx"), 5514
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sends = []
def payload(i):
    return "%08d"%i+"x"*248
def produce():
    for i in range(4000):
        if i%10==0: time.sleep(max(0,start+i/500-time.monotonic()))
        assert sock.sendto(payload(i).encode(),addr)==256
        sends.append(i)

def stats():
    inp = query(fb+"inputs/")[0]
    out = query(fb+"stats")["libbeat"]["output"]["events"]
    return [round(time.monotonic()-start,3),query(es+"/_count")["count"],inp["received_events_total"],
            out["acked"],out["active"],out["failed"],out["total"]]

print("start",flush=True)
start = time.monotonic()
thread = threading.Thread(target=produce)
thread.start()
samples = []
for i in range(60):
    time.sleep(1)
    samples.append(stats())
    if i>=12 and len({tuple(x[1:]) for x in samples[-4:]})==1 and samples[-1][4]==0: break
else: raise TimeoutError("settling")
thread.join()
assert sends==list(range(4000))
print("settled",flush=True)
assert input()=="collect"
samples.append(stats())
assert not query(es+"/_refresh",method="POST")["_shards"]["failed"]
n = query(es+"/_count")["count"]
data = query(es+"/_search", {"size":10000, "track_total_hits":True, "seq_no_primary_term":True,
    "_source":["message","receiver","@timestamp"],"aggs":{"freq":{"terms":{"field":"message","size":5000,"order":{"_key":"asc"}}}}})
assert not data["timed_out"] and not data["_shards"]["failed"]
hits = data["hits"]["hits"]
assert n==len(hits)==len({h["_id"] for h in hits})==len({h["_seq_no"] for h in hits})==data["hits"]["total"]["value"]
freq = data["aggregations"]["freq"]
assert freq["sum_other_doc_count"]==0
records = collections.defaultdict(list)
for h in hits:
    row = h["_source"]
    key = int(row["message"][:8])
    assert h["_index"]==index and row["message"]==payload(key) and key in range(4000)
    records[key].append([h["_id"], h["_seq_no"], row["receiver"], row["@timestamp"]])
assert {payload(k):len(v) for k,v in records.items()}=={b["key"]:b["doc_count"] for b in freq["buckets"]}
print(json.dumps({"index":index,"samples":samples,"sent":len(sends),"count":n,
    "unique_doc_ids":len({h["_id"] for h in hits}), "unique_messages":len(freq["buckets"]),
    "paths":collections.Counter(x[2] for v in records.values() for x in v),
    "missing":sorted(set(sends)-set(records)), "repeated":{k:v for k,v in sorted(records.items()) if len(v)>1},
    "rows_sha256":hashlib.sha256(json.dumps(sorted((k,sorted(v)) for k,v in records.items())).encode()).hexdigest()}),flush=True)
'''


def docker(*args, **kwargs):
    return subprocess.check_output(['docker', *args], text=True, timeout=110, **kwargs).strip()


def capture(dest):
    label = 'notes-' + secrets.token_hex(6)
    images = {im:docker('image','inspect','-f','{{.Id}}',im) for im in [ES,LS,FB,PYTHON]}
    dest.mkdir(mode=0o700)
    (dest/'environment.json').write_text(json.dumps({'images':images, 'docker':docker('info','--format','{{.ServerVersion}} {{.NCPU}} {{.MemTotal}}')},indent=2)+'\n')
    containers = {}
    def launch(alias, image, cap, args, cmd=()):
        containers[alias] = docker('run','--pull=never','-d','--network',label,'--network-alias',alias,
                                  '--memory',cap,*args,image,*cmd)
    def ready(alias):
        for _ in range(150):
            if alias == 'es':
                status = docker('exec',containers[alias],'bash','-c','curl -s -o /dev/null -w "%{http_code}" http://localhost:9200 || true')
                if status=='200': return
            elif 'Pipelines running' in docker('logs', containers[alias],stderr=subprocess.DEVNULL): return
            time.sleep(1)
        raise TimeoutError(alias)
    def logstash(node,folder):
        path = folder/(node+'.conf')
        path.write_text('input { beats { port=>5044 ssl_enabled=>false add_field=>{"receiver"=>"'+node+'"} } } '
                        'output { elasticsearch { hosts=>["http://es:9200"] index=>"%{[tagid]}" ilm_enabled=>false data_stream=>false manage_template=>false } }')
        path.chmod(0o644)
        launch(node, LS, '1250m',['-e','LS_JAVA_OPTS=-Xms384m -Xmx384m','-e','XPACK_MONITORING_ENABLED=false',
                                   '-e','PIPELINE_WORKERS=1','-v',str(path)+':/usr/share/logstash/pipeline/logstash.conf:ro'])
    def remove(alias):
        docker('rm','-fv',containers[alias])
        del containers[alias]
    docker('network','create','--internal',label)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            launch('es',ES,'1800m',['-e','ES_JAVA_OPTS=-Xms768m -Xmx768m','-e','xpack.security.enabled=false',
                       '-e','discovery.type=single-node','-e','xpack.ml.enabled=false','-e','ingest.geoip.downloader.enabled=false'])
            launch('sender',PYTHON,'200m',[],('sleep','1800'))
            ready('es')
            logstash('u1',folder)
            logstash('u2',folder)
            ready('u1')
            ready('u2')
            for index in ('pair-1','stop-1','stop-2','pair-2'):
                tag = 'delivery-'+index
                cfg = {'filebeat.inputs':[{'type':'udp','id':'rx','host':'0.0.0.0:5514','fields':{'tagid':tag},
                       'fields_under_root':True,'read_buffer':'256KiB'}],
                       'http.enabled':True,'http.host':'0.0.0.0','setup.ilm.enabled':False,'setup.template.enabled':False,
                       'queue.mem.events':3200,'queue.mem.flush.timeout':'250ms',
                       'output.logstash':{'hosts':['u1:5044','u2:5044'],'loadbalance':True,'timeout':3,
                                          'backoff.init':'1s','backoff.max':'2s'}}
                path = folder/'fb.yml'
                path.write_text(json.dumps(cfg))
                launch('rx',FB,'350m',['--user','0','-v',str(path)+':/usr/share/filebeat/filebeat.yml:ro'],
                       ('filebeat','-e','--strict.perms=false'))
                with subprocess.Popen(['docker','exec','-i',containers['sender'],'python','-c',CLIENT,tag],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as p:
                    assert p.stdout.readline().strip()=='start'
                    stopped = {}
                    if index.startswith('stop'):
                        time.sleep(2)
                        t = time.monotonic()
                        docker('stop','-t','25',containers['u1'])
                        stopped = {'stop_duration':round(time.monotonic()-t,3),
                                   'exit_code':int(docker('inspect','-f','{{.State.ExitCode}}',containers['u1']))}
                    assert p.stdout.readline().strip()=='settled'
                    result = json.loads(p.communicate('collect\n',timeout=35)[0])
                    assert p.returncode==0
                result.update(stopped)
                (dest/(index+'.json')).write_text(json.dumps(result,indent=2)+'\n')
                print(tag,result['count'],len(result['repeated']),len(result['missing']),stopped,flush=True)
                remove('rx')
                if stopped:
                    remove('u1')
                    logstash('u1',folder)
                    ready('u1')
    finally:
        for cid in containers.values():
            subprocess.run(['docker','rm','-fv',cid],stdout=subprocess.DEVNULL,check=False)
        docker('network','rm',label)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Run python3 -B capture.py NEW_DIRECTORY with assertions enabled')
    capture(Path(sys.argv[1]))
