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
INDEX = 'notes-esql-limit'
COUNT = 10003
MAXIMUM = 'esql.query.result_truncation_max_size'
DEFAULT = 'esql.query.result_truncation_default_size'


def documents():
    return ''.join('{"index":{}}\n{"n":%d}\n' % n for n in range(COUNT))


def sequence(request, run):
    request('GET', '?filter_path=version.number')
    request('PUT', INDEX, {'settings':{'number_of_shards':1,'number_of_replicas':0},
                           'mappings':{'dynamic':'strict','properties':{'n':{'type':'integer'}}}})
    request('POST', INDEX+'/_bulk?refresh=true&filter_path=errors', 'generated-ndjson')
    request('GET', INDEX+'/_count')
    settings = '_cluster/settings?include_defaults=true&flat_settings=true&filter_path=defaults.esql*,persistent.esql*'
    request('GET', settings)
    def query(expression):
        request('POST', '_query', {'query':'FROM '+INDEX+' | '+expression})
    ordered = 'KEEP n | SORT n'
    query(ordered)
    query(ordered+' | LIMIT 10003')
    query('STATS total = COUNT(*) | LIMIT 5')
    query('LIMIT 5 | STATS total = COUNT(*)')
    request('PUT', '_cluster/settings', {'persistent':{MAXIMUM:10003}})
    request('GET', settings)
    query(ordered+' | LIMIT 10003')
    query(ordered)
    request('PUT', '_cluster/settings', {'persistent':{DEFAULT:17}})
    request('GET', settings)
    query(ordered)
    query(ordered+' | LIMIT 20')


def pack(response):
    # Lossless range encoding. Refuse reordered, duplicated, null or missing rows.
    if response.get('columns') == [{'name':'n','type':'integer'}]:
        values = response.pop('values')
        if not values or values != [[i] for i in range(len(values))]:
            raise ValueError('Expected a contiguous zero-based sequence')
        response['values_range'] = [0,len(values),1]
    return response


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
