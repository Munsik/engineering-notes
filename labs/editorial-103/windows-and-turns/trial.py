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
DATA = {'events': [{'occurred': i, 'visible': i + 50} for i in range(60)],
        'turns': [{'continued': 'a', 'fresh': 'a', 'incomplete': 'a'},
                  {'continued': 'a', 'fresh': 'b'},
                  {'continued': 'c', 'fresh': 'c', 'incomplete': 'c'}]}


def sequence(request, run):
    request('GET', '')
    for index, docs in DATA.items():
        fields = {k: {'type': 'integer' if index == 'events' else 'keyword'} for k in docs[0]}
        request('PUT', index, {'settings': {'number_of_replicas': 0},
                                'mappings': {'properties': fields}})
        lines = []
        for i, doc in enumerate(docs):
            lines.extend([{'create': {'_id': str(i)}}, doc])
        request('POST', index + '/_bulk?refresh=true', ''.join(json.dumps(x)+'\n' for x in lines))
    for width in (55,111):
        for t in (0,60,120,180):
            filters = [{'range': {'occurred': {'gt': t-width, 'lte': t}}},
                       {'range': {'visible': {'lte': t}}}]
            request('POST', 'events/_search', {'query': {'bool': {'filter': filters}},
                    'size': 60, 'sort': ['occurred']}, [width,t])
    for field in DATA['turns'][0]:
        request('POST', 'turns/_search', {'size': 0, 'aggs': {
            'ids': {'terms': {'field': field, 'size': 3}},
            'unknown': {'missing': {'field': field}}}}, field)


def verify(data, run):
    expected = []
    sequence(lambda method, path, body=None, tag=None: expected.append([method,path,body,tag]), run)
    assert run == data['run'] and data['input'] == DATA
    seen = {55: [],111: []}
    for call, wanted in zip(data['calls'], expected, strict=True):
        method,path,body,tag,code,r = call
        assert call[:4] == wanted and code == 200, (path,code)
        if not path:
            assert r['version']['number'] == '9.6.0'
        elif method == 'PUT':
            assert r['acknowledged']
        elif '_bulk' in path:
            assert not r['errors'] and len(r['items']) == len(DATA[path.split('/')[0]])
            assert all(i['create']['status']==201 for i in r['items'])
        else:
            assert not r['timed_out'] and not r['_shards']['failed']
            if path.startswith('events'):
                width,t = tag
                got = [int(h['_id']) for h in r['hits']['hits']]
                # A visible event has age 50 through width - 1 seconds.
                assert got == [i for i in range(60) if 50 <= t-i < width]
                seen[width].extend(got)
            else:
                agg = r['aggregations']
                ids = {b['key']: b['doc_count'] for b in agg['ids']['buckets']}
                missing = agg['unknown']['doc_count']
                assert r['hits']['total']['value'] == 3 and sum(ids.values())+missing == 3
                assert ids == {'continued': {'a':2,'c':1}, 'fresh': {'a':1,'b':1,'c':1},
                               'incomplete': {'a':1,'c':1}}[tag]
                assert missing == int(tag == 'incomplete')
                print(run, tag, ids, missing)
    assert seen[55] == list(range(6,11))
    assert sorted(set(seen[111])) == list(range(60)) and len(seen[111]) == 61
    print(run, 'narrow', seen[55], 'wide', len(set(seen[111])), 'repeat', 10)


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
                config+='data = '+json.dumps(body if isinstance(body,str) else json.dumps(body))+'\n'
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
