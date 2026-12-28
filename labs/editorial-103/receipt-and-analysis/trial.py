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
    ['letters','ab|ac','abac xx ab',['ab','ac','ab']],
    ['dates','[0-9]{2}/[0-9]{2}/[0-9]{4}|[0-9]{4}-[0-9]{2}-[0-9]{2}',
     'on 12/14/2026 and 2026-12-14',['12/14/2026','2026-12-14']]
]


def sequence(request, run):
    request('GET','')
    for name, pattern, text, _ in DATA:
        tok = {'type':'simple_pattern','pattern':pattern}
        request('POST','_analyze',{'tokenizer':tok,'text':text})
        request('PUT',name,{'settings':{'number_of_replicas':0,
                 'analysis':{'tokenizer':{'t1':tok},
                             'analyzer':{'a1':{'type':'custom','tokenizer':'t1'}}}},
                 'mappings':{'properties':{'m':{'type':'text','analyzer':'a1'}}}})
        request('POST',name+'/_analyze',{'analyzer':'a1','text':text})
        request('GET','_cluster/health/'+name+'?wait_for_status=green&timeout=10s')
    for name, path in [('generated',''),('stable','/42')]:
        request('PUT',name,{'settings':{'number_of_replicas':0}})
        for _ in range(2):
            request('POST',name+'/_doc'+path+'?refresh=true',{'seq':42})
        request('POST',name+'/_search',{'query':{'match_all':{}}})


def verify(data, run):
    expected = []
    sequence(lambda *x: expected.append(list(x)), run)
    assert run == data['run'] and data['input'] == DATA
    for actual, wanted in zip(data['calls'], expected, strict=True):
        assert actual[:len(wanted)] == wanted and actual[4] in (200,201)
    r = [x[-1] for x in data['calls']]
    assert r[0]['version']['number'] == '9.6.0'
    for i, (name, _, _, tokens) in enumerate(DATA):
        a, index, b, health = r[1+i*4:5+i*4]
        for v in (a,b):
            assert [t['token'] for t in v['tokens']] == tokens
        assert index['shards_acknowledged'] and health['status']=='green' and not health['timed_out']
        print(run,name,tokens,health['status'])
    for i, count in enumerate([2,1]):
        _, first, second, result = r[9+i*4:13+i*4]
        assert first['result']=='created' and second['result']==['created','updated'][i]
        assert (first['_id']==second['_id']) == bool(i)
        assert result['_shards']['failed']==0 and not result['timed_out']
        assert result['hits']['total']=={'value':count,'relation':'eq'}
        assert [v['_source'] for v in result['hits']['hits']]==[{'seq':42}]*count
        print(run,first['_index'],second['result'],count)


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
