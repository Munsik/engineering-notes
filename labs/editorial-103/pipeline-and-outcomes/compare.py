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
    for name in ('line-a', 'line-b'):
        body = dict(processors=[dict(set=dict(field='result', value='ok'))])
        if name == 'line-a':
            body['description'] = 'line'
        call('PUT', '_ingest/pipeline/'+name, body)
    for suffix in ('', '?filter_path=*.description', ''):
        call('GET', '_ingest/pipeline/line-*'+suffix)

    call('PUT', 'track', dict(settings=dict(number_of_replicas=0),
                              mappings=dict(properties=dict(line=dict(type='keyword'),
                                                           event=dict(properties=dict(outcome=dict(type='keyword')))))))
    def count(value):
        return dict(filter=dict(term={'event.outcome': value}))
    rate = dict(bucket_script=dict(
        buckets_path={'failure_count':'error_count>_count', 'success_count':'success_count>_count'},
        script="if ((params.failure_count + params.success_count)==0){return 0;}else{return 100 * (params.failure_count/(params.failure_count + params.success_count));}"))
    aggs = dict(lines=dict(terms=dict(field='line'), aggs=dict(
        error_count=count('failure'), success_count=count('success'), failed_transaction_rate=rate)))
    for outcomes in [('success', 'success'), ('unknown', 'unknown'), ('success', 'failure'), ('success', 'success')]:
        for key, value in zip('ab', outcomes):
            call('PUT', 'track/_doc/'+key+'?refresh=true', dict(line='2', event=dict(outcome=value)))
        call('POST', 'track/_search', dict(aggs=aggs))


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
        if method == 'GET' and path.startswith('_ingest'):
            searches.append(sorted(res))
        if path.endswith('_search'):
            row, = res['aggregations']['lines']['buckets']
            assert sorted(h['_id'] for h in res['hits']['hits']) == ['a','b']
            assert row['doc_count'] == 2
            batches.append([row['success_count']['doc_count'], row['error_count']['doc_count'],
                            row['failed_transaction_rate']['value']])
        return res

    sequence(check)
    assert next(calls, None) is None
    print(doc['run'], searches, batches)
    both = ['line-a', 'line-b']
    assert searches == [both, ['line-a'], both]
    assert batches == [[2,0,0], [0,0,0], [1,1,50], [2,0,0]]
    return searches, batches


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    a, b = [json.loads((HERE / f'run{i}.json').read_text()) for i in (1, 2)]
    assert a['calls'][0][-1]['cluster_uuid'] != b['calls'][0][-1]['cluster_uuid']
    assert verify(a) == verify(b)
