"""Isolated 9.6.0 access-control comparison. No published ports or persistent volumes."""
import json
import os
from pathlib import Path
import secrets
from statistics import median
import subprocess
import sys
import time

IMAGE = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
HERE = Path(__file__).resolve().parent
CASES = ['all', 'department', 'masked', 'both', 'both_plus_read']
N = 20000


def docker(*args, **kw):
    return subprocess.check_output(['docker', *args], text=True, **kw).strip()


def descriptors(case):
    scope = {'names': ['sample'], 'privileges': ['read']}
    grant = dict(scope)
    if case in ('department', 'both', 'both_plus_read'):
        grant['query'] = {'term': {'dept': 'd3'}}
    if case in ('masked', 'both', 'both_plus_read'):
        grant['field_security'] = {'grant': ['*'], 'except': ['salary']}
    roles = {'first': {'indices': [grant]}}
    if case == 'both_plus_read':
        roles['second'] = {'indices': [scope]}
    return roles


def check(data, run):
    if data['version'] != '9.6.0' or data['license'] != 'trial' or data['count'] != N:
        raise ValueError('unexpected environment')
    if list(data['cases']) != (CASES if run == 1 else CASES[::-1]):
        raise ValueError('order')
    for name, results in data['cases'].items():
        rows = [n for n in range(N) if name not in ('department', 'both') or n % 20 == 3]
        expected = None if name in ('masked','both') else sum(3000+n%7000 for n in rows)/len(rows)
        if len(results) != 13:
            raise ValueError('missing observations')
        for obs in results:
            if (obs['hits']['total'] != {'value':len(rows),'relation':'eq'} or
                obs['aggregations']['mean']['value'] != expected or obs['timed_out'] or
                obs['_shards']['failed'] or obs['_shards']['successful'] != 1 or
                any(('salary' in hit['_source']) != (expected is not None) or
                    (name in ('department','both') and hit['_source']['dept'] != 'd3')
                    for hit in obs['hits']['hits']) or len(obs['hits']['hits']) != 1):
                raise ValueError((run,name,obs))
        times = [r['took'] for r in results[1:]]
        print(run,name,len(rows),expected,'first',results[0]['took'],'median',median(times),
              'rank7',sorted(times)[6],'p90',sorted(times)[10],'range',min(times),max(times))


def capture(run):
    password = secrets.token_hex(20)
    cid = docker('run','-d','--pull=never','--network','none','--memory','2050m','--cpus','2',
                 '-e','ELASTIC_PASSWORD','-e','ES_JAVA_OPTS=-Xms768m -Xmx768m',
                 '-e','xpack.security.enabled=true','-e','xpack.security.http.ssl.enabled=false',
                 '-e','discovery.type=single-node','-e','xpack.license.self_generated.type=trial',
                 '-e','ingest.geoip.downloader.enabled=false',IMAGE,env=dict(os.environ,ELASTIC_PASSWORD=password))
    try:
        def request(method, path, body=None, key=None):
            config = ('header = "Authorization: ApiKey '+key+'"' if key else 'user = "elastic:'+password+'"')+'\n'
            if body is not None:
                payload = body if isinstance(body,str) else json.dumps(body)
                config += 'data-binary = '+json.dumps(payload)+'\n'
            raw = docker('exec','-i',cid,'curl','-fsS','-K','-','--max-time','90','-H','Content-Type: application/json',
                         '-X',method,'http://127.0.0.1:9200/'+path,input=config)
            return json.loads(raw)
        for _ in range(100):
            if docker('exec',cid,'sh','-c','curl -so /dev/null -w "%{http_code}" http://127.0.0.1:9200 || true')=='401':
                break
            time.sleep(1)
        else:
            raise TimeoutError('startup')
        time.sleep(7)
        data = dict(version=request('GET','')['version']['number'],license=request('GET','_license')['license']['type'])
        request('PUT','sample',dict(settings=dict(number_of_shards=1,number_of_replicas=0,refresh_interval='-1'),
                                    mappings=dict(properties=dict(dept=dict(type='keyword'),salary=dict(type='long')))))
        for offset in range(0,N,1000):
            payload = ''.join('{"create":{}}\n'+json.dumps(dict(dept='d'+str(n%20),salary=3000+n%7000))+'\n'
                              for n in range(offset,offset+1000))
            if request('POST','sample/_bulk?filter_path=errors',payload)['errors']:
                raise ValueError('bulk')
        request('POST','sample/_refresh')
        data['count'] = request('GET','sample/_count')['count']
        data['cases'] = {}
        for case in CASES if run==1 else CASES[::-1]:
            key = request('POST','_security/api_key',dict(name=case,expiration='10m',role_descriptors=descriptors(case)))['encoded']
            request('POST','sample/_cache/clear?query=true&request=true')
            body = dict(size=1,track_total_hits=True,sort=['_doc'],aggs=dict(mean=dict(avg=dict(field='salary'))))
            data['cases'][case] = [request('POST','sample/_search?request_cache=false',body,key) for _ in range(13)]
        return data
    finally:
        docker('rm','-fv',cid)


if __name__ == '__main__':
    if len(sys.argv) not in (1,2):
        raise SystemExit('python3 replay.py [NEW_OUTPUT_DIR]')
    folder = Path(sys.argv[1]) if len(sys.argv)==2 else HERE/'results'
    if len(sys.argv)==2:
        folder.mkdir(exist_ok=False)
    for run in (1,2):
        file = folder/f'access-9.6.0-{run}.json'
        if len(sys.argv)==2:
            file.write_text(json.dumps(capture(run),indent=2)+'\n')
        check(json.loads(file.read_text()),run)
