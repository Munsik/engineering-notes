"""Read-only replay by default. --capture starts two disposable, network-isolated test nodes."""
import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
import sys
import time

IMAGE = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
VALUES = [0.8123, 0.8132, 0.8144, 0.8145, 0.8149, 0.8150, 0.819, None]
INDEX = 'notes-rounding'


def sequence(request, run):
    request('GET','?filter_path=version.number')
    request('PUT',INDEX,{'settings':{'number_of_shards':1,'number_of_replicas':0,'refresh_interval':'-1'},
                         'mappings':{'dynamic':'strict','properties':{
                            'position':{'type':'integer'}, 'raw':{'type':'double'},
                            'scaled':{'type':'scaled_float','scaling_factor':1000}}}})
    for pos,v in enumerate(VALUES):
        row = {'position':pos}
        if v is not None:
            row.update(raw=v,scaled=v)
        request('PUT',f'{INDEX}/_doc/{pos}?filter_path=result',row)
    request('POST',INDEX+'/_refresh')
    runtime = {}
    for field in ('raw','scaled'):
        script = "if (doc['%s'].size() != 0) { emit(Math.round(doc['%s'].value * 100.0)); }" % (field,field)
        runtime[field+'_pct']={'type':'long','script':{'source':script}}
    request('POST',INDEX+'/_search?allow_partial_search_results=false&filter_path=timed_out,_shards.failed,hits.total,hits.hits.fields,aggregations',
            {'runtime_mappings':runtime,'query':{'match_all':{}},'size':len(VALUES),
             '_source':False,'docvalue_fields':['position','raw','scaled'],
             'fields':list(runtime),'sort':['position'],
             'aggs':{key:{'value_count':{'field':key}} for key in runtime}})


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
            if body is not None:
                config+='data = '+json.dumps(json.dumps(body))+'\n'
            extra=['-H','X-Opaque-Id:'+tag] if tag else []
            output=docker('exec','-i',cid,'curl','-sS','--max-time','60','-K','-','-H',
                          'Content-Type: application/json',*extra,'-X',method,'-w','\n%{http_code}',
                          'http://127.0.0.1:9200/'+route,input=config)
            data,code=output.rsplit('\n',1)
            if code not in ('200','201'):
                raise RuntimeError(route,code,json.loads(data)['error']['reason'][:180])
            calls.append([method,route,body,tag,int(code),json.loads(data)])
        sequence(request,run)
        result={'run':run,'image':docker('image','inspect','-f','{{.Id}}',IMAGE),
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
        from check import verify

        for run in (1,2):
            verify(json.loads(Path(__file__).with_name(f'run{run}.json').read_text()),run)
    else:
        raise SystemExit("usage: python3 -B trial.py [--capture]")
