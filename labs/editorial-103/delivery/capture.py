"""Run four isolated Filebeat / Logstash trials using cached images and a private Docker network."""
import json
import gzip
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
import collections, hashlib, json, socket, sys, threading, time, urllib.request, pathlib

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
        sends.append((i, time.monotonic_ns(), hashlib.sha256(payload(i).encode()).hexdigest()))

def stats():
    inp = query(fb+"inputs/")[0]
    out = query(fb+"stats")["libbeat"]["output"]["events"]
    return [round(time.monotonic()-start,3),query(es+"/_count")["count"],inp["received_events_total"],
            out["acked"],out["active"],out["failed"],out["total"]]

if any(k in index for k in ("normal","delay","stable")):
    s1 = query("u1:9600/_node/stats/pipelines/main")["pipelines"]["main"]["events"]
    start1 = [s1["in"],s1["out"]]
p = query("u2:9600/_node/stats/pipelines/main")["pipelines"]["main"]["events"]
initial = [p["in"],p["out"]]

# Test-only link in the private sender container. Forward to our synthetic
# Logstash targets. In the delay arms hold only the first reply past timeout.
reply = []
controlled = any(k in index for k in ("normal","delay","stable"))
if controlled:
    import asyncio
    ready = threading.Event()
    connections = []
    async def link(reader, writer):
        first = not connections
        target = "u1" if first else "u2"
        connections.append(target)
        src, dst = await asyncio.open_connection(target,5044)
        async def pipe(r, w, reverse):
            try:
                while chunk := await r.read(65536):
                    if first and reverse and not reply:
                        reply.append([chunk[:6].hex(), round(time.monotonic()-start,3)])
                        if "normal" not in index:
                            await asyncio.sleep(5)
                    w.write(chunk)
                    await w.drain()
            except (ConnectionError, OSError):
                pass
            finally:
                w.close()
        await asyncio.gather(pipe(reader,dst,False),pipe(src,writer,True))
    async def serve():
        server = await asyncio.start_server(link, "0.0.0.0", 5501)
        ready.set()
        await server.serve_forever()
    threading.Thread(target=asyncio.run,args=(serve(),),daemon=True).start()
    assert ready.wait(5)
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
assert [row[0] for row in sends]==list(range(4000))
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
# Preserve synthetic source and destination ledgers before removing the test containers.
ledger = pathlib.Path("/tmp",index)
ledger.mkdir()
with (ledger/"send.tsv").open("w") as f:
    for row in sends:
        print(*row, sep="\t",file=f)
with (ledger/"store.tsv").open("w") as f:
    for k,v in sorted(records.items()):
        for doc_id,seq,path,timestamp in sorted(v):
            print(k, doc_id, seq, path, timestamp, hashlib.sha256(payload(k).encode()).hexdigest(), sep="\t",file=f)
# Compare independent per-path ingress, egress and primary writes after shutdown.
def ls(node):
    p = query(node+":9600/_node/stats/pipelines/main")["pipelines"]["main"]["events"]
    return [p["in"],p["out"]]
survivor = ls("u2")
details = dict(reply=reply,connections=connections,before_u1=start1,after_u1=ls("u1")) if controlled else {}
print(json.dumps({**details,"before_u2":initial, "after_u2":survivor,"index":index,"samples":samples,"sent":len(sends),"count":n,
    "unique_doc_ids":len({h["_id"] for h in hits}), "unique_messages":len(freq["buckets"]),
    "paths":collections.Counter(x[2] for v in records.values() for x in v),
    "missing":sorted(set(range(4000))-set(records)), "repeated":{k:v for k,v in sorted(records.items()) if len(v)>1},
    "rows_sha256":hashlib.sha256(json.dumps(sorted((k,sorted(v)) for k,v in records.items())).encode()).hexdigest()}),flush=True)
'''


def docker(*args, **kwargs):
    return subprocess.check_output(['docker', *args], text=True, timeout=110, **kwargs).strip()


def capture(dest, mode):
    controlled = mode == "--ack"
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
        if controlled:
            template = path.read_text()
            head, block = template.split("output { ")
            auto = block[:-2]
            fixed = auto.replace("ilm_enabled", 'document_id=>"%{message}" ilm_enabled')
            path.write_text(head+'output { if [tagid] =~ /stable/ { '+fixed+' } else { '+auto+' } }')
        path.chmod(0o644)
        launch(node, LS, '1250m',['-e','LS_JAVA_OPTS=-Xms384m -Xmx384m','-e','XPACK_MONITORING_ENABLED=false',
                                   '-e','API_HTTP_HOST=0.0.0.0','-e','PIPELINE_WORKERS=1','-v',str(path)+':/usr/share/logstash/pipeline/logstash.conf:ro'])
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
            order = ('normal-1','delay-1','stable-1','stable-2','delay-2','normal-2') if controlled else ('pair-1','stop-1','stop-2','pair-2')
            timings = [2.0, 2.08, 2.16, 2.16, 2.08, 2.0]
            if mode == "--stops":
                order = ["stop-"+str(i) for i in range(1,len(timings)+1)]
            for index in order:
                tag = 'delivery-'+index
                cfg = {'filebeat.inputs':[{'type':'udp','id':'rx','host':'0.0.0.0:5514','fields':{'tagid':tag},
                       'fields_under_root':True,'read_buffer':'256KiB'}],
                       'http.enabled':True,'http.host':'0.0.0.0','setup.ilm.enabled':False,'setup.template.enabled':False,
                       'queue.mem.events':3200,'queue.mem.flush.timeout':'250ms',
                       'output.logstash':{'hosts':['u1:5044','u2:5044'],'loadbalance':True,'timeout':3,
                                          'backoff.init':'1s','backoff.max':'2s'}}
                if controlled:
                    cfg['output.logstash'].update({'hosts':['sender:5501'],'bulk_max_size':130,'pipelining':0})
                    cfg['queue.mem.flush.min_events']=130
                    cfg['queue.mem.flush.timeout']='1s'
                path = folder/'fb.yml'
                path.write_text(json.dumps(cfg))
                launch('rx',FB,'350m',['--user','0','-v',str(path)+':/usr/share/filebeat/filebeat.yml:ro'],
                       ('filebeat','-e','--strict.perms=false'))
                with subprocess.Popen(['docker','exec','-i',containers['sender'],'python','-c',CLIENT,tag],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as p:
                    assert p.stdout.readline().strip()=='start'
                    stopped = {}
                    if index.startswith('stop'):
                        seconds = timings[int(index[-1])-1] if mode=="--stops" else 2
                        time.sleep(seconds)
                        t = time.monotonic()
                        docker('stop','-t','25',containers['u1'])
                        stopped = {'stop_duration':round(time.monotonic()-t,3),
                                   'exit_code':int(docker('inspect','-f','{{.State.ExitCode}}',containers['u1']))}
                    assert p.stdout.readline().strip()=='settled'
                    result = json.loads(p.communicate('collect\n',timeout=35)[0])
                    assert p.returncode==0
                result.update(stopped)
                if mode=="--stops":
                    result["stop_after_seconds"] = seconds
                    errors = []
                    lines = subprocess.run(["docker","logs",containers["rx"]],text=True,capture_output=True,check=True)
                    for line in (lines.stdout + lines.stderr).splitlines():
                        if not line.startswith("{"): continue
                        info = json.loads(line)
                        message = info.get("message","").lower()
                        if "failed to publish" in message or "connection reset" in message or "i/o timeout" in message or "broken pipe" in message:
                            reason = next((token for token in ("connection reset", "i/o timeout","broken pipe","eof") if token in message),"publish failure")
                            errors.append([info.get("@timestamp"), reason])
                    result["output_log"] = errors
                # Capture local, synthetic ledgers without exposing a listening port.
                docker("cp",containers["sender"]+":/tmp/"+tag,str(dest/tag))
                for ledger in (dest/tag).glob("*.tsv"):
                    data = ledger.read_bytes()
                    ledger.with_suffix(".tsv.gz").write_bytes(gzip.compress(data,mtime=0))
                    ledger.unlink()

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
    if not __debug__ or len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2] not in ('--ack','--stops')):
        raise SystemExit('Run python3 -B capture.py NEW_DIRECTORY [--ack|--stops] with assertions enabled')
    capture(Path(sys.argv[1]), sys.argv[2] if len(sys.argv)==3 else '')
