"""Offline verification by default. Use --capture only with a local ES image."""
from pathlib import Path
import json
import os
import platform
import secrets
import subprocess
import sys
import time

IMAGE = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
HERE = Path(__file__).resolve().parent
DATA = [
    {'tenant': tenant, 'host.name': host, 'data_stream.dataset': 'demo',
     'event.ingested': '2026-01-' + stamp + 'Z'}
    for tenant, host, stamp in [
        ('A','recent','02T23:46:00'), ('A','edge','02T23:45:00'),
        ('B','day','02T00:00:00'), ('B','older','01T23:59:59')]
]
CLOCK = 'TO_DATETIME("2026-01-03T00:00:00Z")'
QUERY = """FROM logs-*
| WHERE event.ingested >= NOW() - 1 day
| STATS last_ingested = MAX(event.ingested) BY data_stream.dataset, host.name
| EVAL silent_min = DATE_DIFF("minutes", last_ingested, NOW())
| WHERE silent_min >= 15
| SORT silent_min DESC"""


def documents():
    return ''.join('{"index":{}}\n' + json.dumps(row) + '\n' for row in DATA)


def sequence(request, run):
    props = {k: {'type': 'keyword'} for k in ('tenant','host.name','data_stream.dataset')}
    props['event.ingested'] = {'type': 'date'}
    request('GET', '')
    request('PUT', 'sample-events', {'settings':{'number_of_replicas':0},
                                'mappings':{'properties':props},
                                'aliases':{'only-a':{'filter':{'term':{'tenant':'A'}}}}})
    request('POST','sample-events/_bulk?refresh=true', 'generated-ndjson')
    for target in ('sample-events','only-a'):
        request('POST',target+'/_search',{'query':{'match_all':{}}})
    for period in ('1 day','2 days'):
        request('POST','_query',{'query':QUERY.replace('logs-*','sample-events').replace('NOW()',CLOCK).replace('1 day',period)})


def pack(response):
    return response


def verify(data, run):
    assert data['input'] == DATA
    calls = data['calls']
    expected = []
    sequence(lambda *args: expected.append(list(args)), run)
    assert data['run'] == run and len(calls) == len(expected)
    for call, want in zip(calls, expected, strict=True):
        assert call[:len(want)] == want and call[4] == 200
    assert calls[0][-1]['version']['number'] == '9.6.0'
    bulk = calls[2][-1]
    assert not bulk['errors'] and len(bulk['items']) == len(DATA)
    for call, want in zip(calls[3:5], (DATA,DATA[:2]),strict=True):
        r = call[-1]
        assert not r['timed_out'] and not r['_shards']['failed']
        assert r['hits']['total'] == {'value':len(want),'relation':'eq'}
        assert sorted([x['_source'] for x in r['hits']['hits']],key=lambda d:d['host.name']) == sorted(want,key=lambda d:d['host.name'])
    for call, want in zip(calls[5:], ([('day',1440),('edge',15)],
                                     [('older',1440),('day',1440),('edge',15)]),strict=True):
        r = call[-1]
        assert not r['is_partial']
        names = [c['name'] for c in r['columns']]
        values = [(v[names.index('host.name')],v[names.index('silent_min')]) for v in r['values']]
        assert sorted(values) == sorted(want), values
        print(run,values)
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
            if body == 'generated-ndjson':
                # Use a separate descriptor for curl's credentials. The request exceeds curl's config line limit.
                cmd = '''IFS= read -r auth
exec curl -K <(echo "$auth") --data-binary @- -H "Content-Type: application/x-ndjson" "$@"'''
                output=docker('exec','-i',cid,'bash','-c',cmd,'curl',*options,input=config+documents())
            else:
                if body is not None:
                    config+='data = '+json.dumps(json.dumps(body))+'\n'
                output=docker('exec','-i',cid,'curl','-K','-','-H','Content-Type: application/json',
                              *options,input=config)
            data,code=output.rsplit('\n',1)
            if code not in ('200','201'):
                raise RuntimeError(route,code,json.loads(data)['error']['reason'][:180])
            calls.append([method,route,body,tag,int(code),pack(json.loads(data))])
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
