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
DATA = {'route':['b','a','b'], 'tags':['b','a','b']}


def sequence(request, run):
    request('GET','')
    for index,mode,custom in [('stored','stored',False),('plain','synthetic',False),
                              ('selective','synthetic',True)]:
        fields = {name:{'type':'keyword'} for name in DATA}
        if custom:
            fields['route']['synthetic_source_keep']='all'
        request('PUT',index,{'settings':{'number_of_replicas':0,'index.mapping.source.mode':mode},
                             'mappings':{'properties':fields}})
        request('PUT',index+'/_doc/1?refresh=true',DATA)
        request('GET',index+'/_doc/1')


def verify(data, run):
    expected = []
    sequence(lambda *x: expected.append(list(x)), run)
    assert run == data['run'] and data['input'] == DATA
    for actual, wanted in zip(data['calls'], expected, strict=True):
        assert actual[:len(wanted)] == wanted and actual[4] in (200,201)
    r = [x[-1] for x in data['calls']]
    assert r[0]['version']['number'] == '9.6.0'
    for i, doc in enumerate([DATA, {'route':['a','b'],'tags':['a','b']},
                             {'route':['b','a','b'],'tags':['a','b']}]):
        setup, write, read = r[1+3*i:4+3*i]
        print(run, read['_index'],read['_source'])
        assert setup['acknowledged'] and write['result']=='created'
        assert read['found'] and read['_source']==doc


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
