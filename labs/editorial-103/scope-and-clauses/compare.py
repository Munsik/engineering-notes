"""Local Docker image only. Pass a new output directory."""
import json
import subprocess
import sys
import time
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir()
log = (out / 'responses.jsonl').open('x')


def docker(*args, data=None):
    return subprocess.check_output(['docker', *args], text=True, input=data, timeout=120).strip()


def api(method, path, body=None, allow=False):
    raw = docker('exec', '-i', node, 'curl', '-sS', '-D', '-', '-w', '\n%{http_code}', '-X', method,
                 '-H', 'Content-Type: application/json', 'http://127.0.0.1:9200/' + path,
                 '--data-binary', '@-', data=json.dumps(body) if isinstance(body, dict) else body or '')
    data, code = raw.rsplit('\n', 1)
    head, data = data.split('\n\n', 1)
    warnings = [x for x in head.splitlines() if x.lower().startswith('warning:')]
    result = json.loads(data)
    print(json.dumps([method, path, code, result, warnings]), file=log, flush=True)
    if not allow and (int(code) >= 400 or result.get('errors')):
        raise ValueError(path, str(result)[:360])
    return result


def search(target, query):
    result = api('POST', target+'/_search', {'query':query,'track_total_hits':True,'_source':False})
    assert not result['timed_out'] and result['_shards']['failed']==0
    hits = result['hits']
    pairs = sorted((r['_index'],r['_id']) for r in hits['hits'])
    assert hits['total']==dict(value=len(pairs),relation='eq')
    print(target,len(pairs),pairs)
    return pairs


def test():
    for index, key in [('old','a'),('new','b'),('spare','a')]:
        api('PUT',index,{'settings':{'number_of_replicas':0}})
        api('PUT',index+'/_doc/'+key+'?refresh=true',{'status':'posted'})
    for name in ('old','spare','old'):
        assert search(name+',new',{'match_all':{}})==[('new','b'),(name,'a')]
    api('PUT','checks',{'settings':{'number_of_replicas':0},
        'mappings':{'properties':{'passed':{'type':'keyword'},'env':{'type':'keyword'}}}})
    for key,values in zip('abcd',['x','xy','xyz','']):
        row = {'env':'prod'}
        if values:
            row['passed']=list(values)
        api('PUT','checks/_doc/'+key,row)
    api('POST','checks/_refresh')
    terms=[{'term':{'passed':v}} for v in 'xyz']
    grouped=[{'terms':{'passed':['x','y']}},terms[-1]]
    for clauses in (terms,grouped,terms):
        query={'bool':{'filter':{'term':{'env':'prod'}},'should':clauses,'minimum_should_match':2}}
        rows=search('checks',query)
        assert [r[1] for r in rows]==(['c'] if clauses==grouped else ['b','c'])


image = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
node = docker('run', '--pull=never', '-d', '--network=none', '--memory=3g',
              '-e', 'discovery.type=single-node', '-e', 'xpack.security.enabled=false',
              '-e', 'xpack.license.self_generated.type=basic', '-e', 'ES_JAVA_OPTS=-Xms1g -Xmx1g', image)
try:
    print(docker('inspect', '--format', '{{.Image}}', node))
    for _ in range(90):
        time.sleep(1)
        if docker('exec', node, 'sh', '-c', 'curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9200/ || true') == '200':
            break
    api('GET', '?filter_path=version.number')
    for _ in range(30):
        if api('GET', '_license?filter_path=license.type,license.status', allow=True).get('license', {}).get('type') == 'basic':
            break
        time.sleep(1)
    else:
        raise TimeoutError('basic')
    test()
finally:
    docker('rm', '-f', '-v', node)
    log.close()
