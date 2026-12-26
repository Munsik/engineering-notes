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

IMAGE, PLUGIN, SHA, docker = trial.IMAGE, trial.PLUGIN, trial.SHA, trial.docker
T0 = 1764547200000  # 2025-12-01 UTC
SPIKE = T0 + 3960 * 300000
RULES = [dict(id=f'r{i:02d}', synonyms=f'pc{i}, computer{i}') for i in range(11)]


def sequence(call):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    call('PUT', '_synonyms/source', {'synonyms_set': RULES})
    first = call('GET', '_synonyms/source')
    last = call('GET', '_synonyms/source?from=10&size=10')
    short = first['synonyms_set']
    for name, items in [('partial', short), ('complete', short + last['synonyms_set'])]:
        call('PUT', '_synonyms/' + name, {'synonyms_set': items})
        call('GET', '_synonyms/' + name + '?size=20')
    call('PUT', '_ml/filters/planned', {'items': ['batch']})
    for name in ('baseline', 'broad', 'narrow'):
        job = '_ml/anomaly_detectors/' + name
        detector = dict(function='high_mean', field_name='ms', partition_field_name='host')
        rule = dict(actions=['skip_result'], conditions=[
            dict(applies_to='actual', operator='gt', value=120)])
        if name == 'narrow':
            rule['scope'] = {'host': {'filter_id': 'planned', 'filter_type': 'include'}}
        if name != 'baseline':
            detector['custom_rules'] = [rule]
        call('PUT', job + '?filter_path=job_id', dict(
            analysis_config=dict(bucket_span='15m', detectors=[detector]),
            analysis_limits=dict(model_memory_limit='32mb'),
            data_description=dict(time_field='time', time_format='epoch_ms')))
        call('POST', job + '/_open')
        for start in range(0, 4032, 504):
            raw = ''.join(json.dumps(dict(time=T0 + i * 300000, host=h,
                                          ms=50 + (i * 7) % 11 + 150 * (3960 <= i < 3963)))
                          + '\n' for i in range(start, start + 504) for h in ('batch', 'orders'))
            call('POST', job + '/_data?filter_path=processed_record_count', raw)
        call('POST', job + '/_close')
        call('GET', job + '/_stats?filter_path=jobs.state,jobs.data_counts.processed_record_count')
        call('GET', job + '/results/records?exclude_interim=true&start=' + str(SPIKE) +
             '&end=' + str(SPIKE + 900000) + '&size=100')

def capture(run):
    password=secrets.token_hex(24)
    assert hashlib.sha512(Path(PLUGIN).read_bytes()).hexdigest()==SHA
    cid=docker('create','--pull=never','--network','none','--memory','3400m','--cpus','1',
               '-e','ELASTIC_PASSWORD','-e','ES_JAVA_OPTS=-Xms768m -Xmx768m',
               '-e','xpack.security.enabled=true','-e','xpack.security.http.ssl.enabled=false',
               '-e','xpack.license.self_generated.type=trial','-e','discovery.type=single-node',
               '-e','xpack.ml.enabled=true','-e','ingest.geoip.downloader.enabled=false',IMAGE,'bash','-c','bin/elasticsearch-plugin install --batch file:///tmp/nori.zip && exec /usr/local/bin/docker-entrypoint.sh eswrapper',
               env=dict(os.environ,ELASTIC_PASSWORD=password))
    try:
        docker('cp',PLUGIN,cid+':/tmp/nori.zip')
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
            if isinstance(body, str):
                body = hashlib.sha256(body.encode()).hexdigest()
            calls.append([method,route,body,tag,int(code),json.loads(data)])
            if int(code)>=400:
                raise RuntimeError((route,code,data[:750]))
            return calls[-1][-1]
        sequence(request)
        result={'plugin_sha512':SHA,'run':run,'image':docker('image','inspect','-f','{{.Id}}',IMAGE),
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
    scores, sets = [], []
    def check(method, path, body=None):
        m, p, b, _, status, result = next(calls)
        if isinstance(body, str):
            body = hashlib.sha256(body.encode()).hexdigest()
        assert (m, p, b) == (method, path, body) and status in ((202,) if "/_data?" in path else (200, 201))
        if not path:
            assert result['version']['number'] == '9.6.0'
        elif path.startswith('_license'):
            assert result['license'] == dict(type='trial', status='active')
        elif method == 'GET' and path.startswith('_synonyms'):
            values = result['synonyms_set']
            assert result['count'] == [11, 11, 10, 11][len(sets)]
            assert len(values) == [10, 1, 10, 11][len(sets)]
            sets.append(sorted(values, key=lambda x: x['id']))
        elif '/_stats' in path:
            assert result['jobs'] == [dict(state='closed', data_counts=dict(processed_record_count=8064))]
        elif '/results/' in path:
            rows = result['records']
            assert result['count'] == len(rows)
            assert all(x['timestamp'] == SPIKE and x['is_interim'] is False
                       and abs(x['actual'][0] - 610/3) < 1e-10 for x in rows)
            scores.append(sorted((x['partition_field_value'], x['record_score']) for x in rows))
        return result
    sequence(check)
    assert next(calls, None) is None
    assert sets[0] == sets[2] and sets[3] == RULES
    assert [[h for h, _ in group] for group in scores] == [['batch', 'orders'], [], ['orders']]
    print(doc['run'], 'missing', sets[1], 'records', scores)
    return sets, scores


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    a, b = [json.loads((HERE / f'run{i}.json').read_text()) for i in (1, 2)]
    assert a['calls'][0][-1]['cluster_uuid'] != b['calls'][0][-1]['cluster_uuid']
    assert verify(a) == verify(b)
