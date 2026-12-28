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
    dict(cohort=g, dest=d) for g, names in
    [('baseline','AB'),('retry','AA'),('unknown','A?'),('late','AAB')] for d in names
] + [
    dict(key='edge', initial=90.0, current=90.0, provisional=False),
    dict(key='below', initial=90.0, current=89.996, provisional=False),
    dict(key='missing', initial=90.0, provisional=False),
    dict(key='interim', initial=90.0, current=94.0, provisional=True),
]
for row in DATA:
    if row.get('dest') == '?':
        del row['dest']

ALERT = ('FROM handoff | WHERE cohort IS NOT NULL | STATS rows = COUNT(*), '
         'a = COUNT(*) WHERE dest == "A", b = COUNT(*) WHERE dest == "B", '
         'unknown = COUNT(*) WHERE dest IS NULL BY cohort | SORT cohort')
SCORE = ('FROM handoff | WHERE key IS NOT NULL | KEEP key, provisional, initial, current '
         '| SORT key')
ELIGIBLE = 'FROM handoff | WHERE provisional == false AND current IS NOT NULL | '
QUERIES = [ALERT, SCORE] + [
    ELIGIBLE + f'WHERE {expr} >= 90 | KEEP key | SORT key'
    for expr in ('initial', 'current', 'ROUND(current, 2)')
]
EXPECTED = [
    [['baseline',2,1,1,0],['late',3,2,1,0],['retry',2,2,0,0],['unknown',2,1,0,1]],
    [['below',False,90,89.996],['edge',False,90,90],['interim',True,90,94],['missing',False,90,None]],
    [['below'],['edge']], [['edge']], [['below'],['edge']]
]


def documents():
    return ''.join('{"index":{}}\n' + json.dumps(row) + '\n' for row in DATA)


def sequence(request, run):
    props = {k: {'type': 'keyword'} for k in ('cohort','dest','key')}
    props.update(current={'type':'double'}, initial={'type':'double'}, provisional={'type':'boolean'})
    request('GET', '')
    request('PUT', 'handoff', {'settings':{'number_of_replicas':0},
                              'mappings':{'properties':props}})
    request('POST', 'handoff/_bulk?refresh=true', 'generated-ndjson')
    for q in QUERIES:
        request('POST','_query',{'query':q})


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
    for i, (call, rows) in enumerate(zip(calls[3:], EXPECTED, strict=True)):
        response = call[-1]
        assert not response['is_partial']
        columns = [v['name'] for v in response['columns']]
        names = [['cohort','rows','a','b','unknown'],['key','provisional','initial','current']][i] if i < 2 else ['key']
        assert sorted(names) == sorted(columns)
        values = [[row[columns.index(k)] for k in names] for row in response['values']]
        assert values == rows, (i,values)
        print(run,i,values)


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
