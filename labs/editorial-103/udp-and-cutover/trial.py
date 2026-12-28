"""Capture two isolated Elasticsearch runs. Default to offline validation."""
import json
from pathlib import Path
import sys
import platform
import secrets
import subprocess
import os
import time

IMAGE = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
DATA = [
    ["2026-09-30T14:59:59.999Z", 1],
    ["2026-09-30T15:00:00.000Z", 2],
    ["2026-10-31T14:59:59.999Z", 4],
    ["2026-10-31T15:00:00.000Z", 8],
]


def sequence(request, run):
    request('GET','')
    for index in ('orders','copy'):
        request('PUT',index,{'settings':{'number_of_replicas':0},
                'mappings':{'properties':{'at':{'type':'date'},'amount':{'type':'integer'}}}})
    for i, (at, value) in enumerate(DATA):
        request('PUT',f'orders/_doc/{i}?refresh=true',{'at':at,'amount':value})
    for bounds, bins in [('UTC','UTC'),('Asia/Seoul','UTC'),('Asia/Seoul','Asia/Seoul')]:
        request('POST','orders/_search',{
            'query':{'range':{'at':{'gte':'2026-10-01T00:00:00','lt':'2026-11-01T00:00:00','time_zone':bounds}}},
            'aggs':{'days':{'date_histogram':{'field':'at','calendar_interval':'day',
                    'time_zone':bins,'format':'yyyy-MM-dd','min_doc_count':1},
                    'aggs':{'sales':{'sum':{'field':'amount'}}}}}})
    for option in [{},{},{'conflicts':'proceed'}]:
        request('POST','_reindex?refresh=true',{'source':{'index':'orders'},
                'dest':{'index':'copy','op_type':'create'},**option})
    request('GET','copy/_search')


def verify(data, run):
    expected = []
    sequence(lambda *x: expected.append(list(x)), run)
    assert run == data['run'] and data['input'] == DATA
    for i,(actual, wanted) in enumerate(zip(data['calls'], expected, strict=True)):
        assert actual[:len(wanted)] == wanted
        assert actual[4] in ((409,) if i==11 else (200,201))
    r = [x[-1] for x in data['calls']]
    assert r[0]['version']['number'] == '9.6.0'
    for res, ids, days in zip(r[7:10], [['2','3'],['1','2'],['1','2']],
            [{'2026-10-31':12},{'2026-09-30':2,'2026-10-31':4},{'2026-10-01':2,'2026-10-31':4}],strict=True):
        assert not res['timed_out'] and not res['_shards']['failed']
        assert sorted(h['_id'] for h in res['hits']['hits'])==ids
        assert {b['key_as_string']:b['sales']['value'] for b in res['aggregations']['days']['buckets']}==days
        print(run, ids, days)
    for x in r[10:13]:
        assert not x['timed_out']
        print(run,x['created'],x['version_conflicts'],len(x['failures']))
    assert r[10]['created']==4 and not r[10]['failures']
    assert r[11]['failures'] and all(f['status']==409 for f in r[11]['failures'])
    assert r[12]['version_conflicts']==4 and not r[12]['failures']
    assert not r[13]['timed_out'] and not r[13]['_shards']['failed']
    assert {h['_id']:h['_source'] for h in r[13]['hits']['hits']} == {
        str(i):{'at':at,'amount':amount} for i,(at,amount) in enumerate(DATA)}


def docker(*args, **kw):
    return subprocess.check_output(['docker',*args], text=True, timeout=100, **kw).strip()


def capture(run):
    password=secrets.token_hex(24)
    cid=docker('run','-d','--pull=never','--network','none','--memory','2100m','--cpus','1',
               '-e','ELASTIC_PASSWORD','-e','ES_JAVA_OPTS=-Xms768m -Xmx768m',
               '-e','xpack.security.enabled=true','-e','xpack.security.http.ssl.enabled=false',
               '-e','xpack.license.self_generated.type=trial','-e','discovery.type=single-node',
               '-e','xpack.ml.enabled=false','-e','ingest.geoip.downloader.enabled=false',IMAGE,
               env=dict(os.environ,ELASTIC_PASSWORD=password))
    try:
        for _ in range(120):
            if docker('exec',cid,'bash','-c','curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9200 || true')=='401':
                break
            time.sleep(1)
        else:
            raise TimeoutError('startup')
        time.sleep(8)
        calls=[]
        def request(method, route, body=None, tag=None):
            config='user = "elastic:'+password+'"\n'
            options = ['-sS','--max-time','60','-X',method,'-w','\n%{http_code}',
                       'http://127.0.0.1:9200/'+route]
            if body is not None:
                config+='data = '+json.dumps(json.dumps(body))+'\n'
            output=docker('exec','-i',cid,'curl','-K','-','-H','Content-Type: application/json',
                          *options,input=config)
            data,code=output.rsplit('\n',1)
            calls.append([method,route,body,tag,int(code),json.loads(data)])
        sequence(request,run)
        result={'input':DATA,'run':run,'image':docker('image','inspect','-f','{{.Id}}',IMAGE),
                'platform':platform.machine(),'python':platform.python_version(),'calls':calls}
        assert password not in json.dumps(result)
        return result
    finally:
        docker('rm','-fv',cid)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    if sys.argv[1:]==['--capture']:
        for run in (1,2):
            print(json.dumps(capture(run),separators=(',',':')),flush=True)
    elif len(sys.argv) == 1:
        for run in (1,2):
            verify(json.loads(Path(__file__).with_name(f'run{run}.json').read_text()),run)
    else:
        raise SystemExit("usage: python3 -B trial.py [--capture]")
