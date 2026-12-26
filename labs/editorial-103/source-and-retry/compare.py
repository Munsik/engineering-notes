"""Recheck two independent comparisons on disposable local nodes."""
import json
from pathlib import Path
import sys
import hashlib
import os
import platform
import secrets
import subprocess
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'field-visibility'))
import trial

IMAGE, docker = trial.IMAGE, trial.docker


def sequence(call):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    settings = {'number_of_replicas': 0}
    for src in ('full', 'pruned'):
        dst = src + '-copy'
        for name, limit in [(src, 3), (dst, 4)]:
            mappings = dict(properties=dict(code=dict(type='keyword', ignore_above=limit),
                                            key=dict(type='keyword')))
            if name == 'pruned':
                mappings['_source'] = {'excludes': ['code']}
            call('PUT', name, dict(settings=settings, mappings=mappings))
        for key, code in [('a', 'abc'), ('b', 'abcd')]:
            call('PUT', src + '/_doc/' + key + '?refresh=true', dict(key=key, code=code))
        for name in (src, dst):
            if name == dst:
                call('POST', '_reindex?refresh=true',
                     dict(source=dict(index=src), dest=dict(index=dst)))
            for q in [dict(match_all={}), dict(term=dict(code='abc')), dict(term=dict(code='abcd'))]:
                call('POST', name + '/_search', dict(query=q))
    for name in ('whole', 'failed'):
        call('PUT', name, dict(settings=settings, mappings=dict(properties=dict(
            key=dict(type='keyword'), units=dict(type='integer')))))
        for rows in [[('a', 1), ('b', 'bad')], [('a', 1), ('b', 2)] if name == 'whole' else [('b', 2)]]:
            raw = ''.join('{"index":{}}\n' + json.dumps(dict(key=k, units=v)) + '\n' for k, v in rows)
            call('POST', name + '/_bulk?refresh=true', raw)
            call('GET', name + '/_search')


def capture(run):
    password=secrets.token_hex(24)
    cid=docker('create','--pull=never','--network','none','--memory','3400m','--cpus','1',
               '-e','ELASTIC_PASSWORD','-e','ES_JAVA_OPTS=-Xms768m -Xmx768m',
               '-e','xpack.security.enabled=true','-e','xpack.security.http.ssl.enabled=false',
               '-e','xpack.license.self_generated.type=trial','-e','discovery.type=single-node',
               '-e','xpack.ml.enabled=true','-e','ingest.geoip.downloader.enabled=false',IMAGE,
               env=dict(os.environ,ELASTIC_PASSWORD=password))
    try:
        docker('start',cid)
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
            if int(code)>=400:
                raise RuntimeError((route,code,data[:750]))
            return calls[-1][-1]
        sequence(request)
        result={'run':run,'image':docker('image','inspect','-f','{{.Id}}',IMAGE),
                'platform':platform.machine(),'python':platform.python_version(),'calls':calls}
        assert password not in json.dumps(result)
        return result
    finally:
        docker('rm','-fv',cid)



if __name__ == '__main__' and sys.argv[1:] == ['--capture']:
    for n in (1, 2):
        response = capture(n)
        with (HERE / f'run{n}.json').open('x') as f:
            json.dump(response, f, indent=2)
            f.write('\n')
        print(n, 'saved', flush=True)


def verify(doc):
    calls = iter(doc['calls'])
    searches, batches = [], []

    def check(method, route, body=None):
        m, path, data, _, status, res = next(calls)
        assert (method, route, body) == (m, path, data)
        assert status in (200, 201) and not res.get('timed_out')
        assert res.get('_shards', {}).get('failed', 0) == 0
        if not path:
            assert res['version']['number'] == '9.6.0'
        if path.startswith('_license'):
            assert res['license'] == {'type': 'trial', 'status': 'active'}
        if path.startswith('_reindex'):
            assert res['created'] == res['total'] == 2 and not res['failures']
        if '_bulk' in path:
            batches.append([i['index']['status'] for i in res['items']])
            assert res['errors'] == (len(batches) in [1, 3])
        if path.endswith('_search'):
            hits = res['hits']['hits']
            assert res['hits']['total'] == dict(value=len(hits), relation='eq')
            if path.startswith(('whole', 'failed')):
                searches.append(sorted((i['_source']['key'], i['_source']['units']) for i in hits))
            else:
                assert all(i['_id'] == i['_source']['key'] for i in hits)
                searches.append(sorted(i['_id'] for i in hits))
        return res

    sequence(check)
    assert next(calls, None) is None
    print(doc['run'], searches, batches)
    both, a, b = ['a', 'b'], ['a'], ['b']
    assert searches[:12] == [both, a, [], both, a, b, both, a, [], both, [], []]
    x, y = ('a', 1), ('b', 2)
    assert searches[12:] == [[x], [x, x, y], [x], [x, y]]
    assert batches == [[201, 400], [201, 201], [201, 400], [201]]
    return searches, batches


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    a, b = [json.loads((HERE / f'run{i}.json').read_text()) for i in (1, 2)]
    assert a['calls'][0][-1]['cluster_uuid'] != b['calls'][0][-1]['cluster_uuid']
    assert verify(a) == verify(b)
