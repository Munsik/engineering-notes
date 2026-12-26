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
    fields = dict(service=dict(type='keyword'), status=dict(type='integer'))
    call('PUT', 'requests', dict(settings=settings, mappings=dict(properties=dict(
        attempts=dict(type='nested', properties=fields)))))
    for key, status in [('a', [503, 200]), ('b', [200, 503]), ('c', [200, 200])]:
        items = [dict(service=k, status=v) for k, v in zip(['pay', 'cart'], status)]
        call('PUT', 'requests/_doc/'+key+'?refresh=true', dict(attempts=items))

    def child(*clauses):
        return dict(nested=dict(path='attempts', query=dict(bool=dict(filter=list(clauses)))))

    pay = {'term': {'attempts.service': 'pay'}}
    error = {'term': {'attempts.status': 503}}
    for filters in [[child(pay), child(error)], [child(pay, error)], [child(pay), child(error)]]:
        call('POST', 'requests/_search', dict(query=dict(bool=dict(filter=filters))))

    schema = dict(ts=dict(type='date'), ms=dict(type='long'))
    call('PUT', 'latency', dict(settings=settings, mappings=dict(properties=schema)))
    call('PUT', 'latency/_doc/a?refresh=true', dict(ts='2026-01-01T00:00:00Z', ms=10))
    call('PUT', 'latency/_doc/c?refresh=true', dict(ts='2026-01-01T00:15:00Z', ms=500))
    for extra in [dict(ms=90), {}, dict(ms=90)]:
        call('PUT', 'latency/_doc/b?refresh=true', dict(ts='2026-01-01T00:14:59Z', **extra))
        bounds = dict(gte='2026-01-01T00:00:00Z', lt='2026-01-01T00:15:00Z')
        aggs = dict(samples=dict(value_count=dict(field='ms')), mean=dict(avg=dict(field='ms')))
        call('POST', 'latency/_search', dict(query=dict(range=dict(ts=bounds)), aggs=aggs))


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
        if path.endswith('_search'):
            hits = res['hits']['hits']
            assert res['hits']['total'] == dict(value=len(hits), relation='eq')
            searches.append(sorted(i['_id'] for i in hits))
            if path.startswith('latency'):
                stats = res['aggregations']
                batches.append([stats['samples']['value'], stats['mean']['value']])
        return res

    sequence(check)
    assert next(calls, None) is None
    print(doc['run'], searches, batches)
    both = ['a', 'b']
    assert searches == [both, ['a'], both, both, both, both]
    assert batches == [[2, 50], [1, 10], [2, 50]]
    return searches, batches


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    a, b = [json.loads((HERE / f'run{i}.json').read_text()) for i in (1, 2)]
    assert a['calls'][0][-1]['cluster_uuid'] != b['calls'][0][-1]['cluster_uuid']
    assert verify(a) == verify(b)
