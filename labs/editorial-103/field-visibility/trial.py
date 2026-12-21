import hashlib, json, os, platform, secrets, subprocess, sys, time
from pathlib import Path

IMAGE = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
PLUGIN = 'analysis-nori-9.6.0.zip'
SHA = '42da7d07eff67f4e0d7c76baf5063d321a78274f6433b1dff6ce427aa666a5e8905d084aa8816e610c50a029fc5b8e44a6b68e49adfb445c0041b4f950608f76'
CODES = {'a': {'code':'ABCD'}, 'b': {'code':'ABCDE'},
         'c': {'code':['ABCD','ABCDE']}, 'd': {}}
TEXT = {'a':'도시', 'b':'도시를', 'c':'도시,교통'}


def sequence(call):
    call('GET','')
    call('GET','_license?filter_path=license.type,license.status')
    call('GET','_nodes/plugins?filter_path=nodes.*.plugins.name,nodes.*.plugins.version')
    for name in ['four','five','standard','nori']:
        codes = name in ('four','five')
        props = ({'code':dict(type='keyword',ignore_above=4 if name=='four' else 5)}
                 if codes else {'title':dict(type='text',analyzer=name)})
        call('PUT',name,{'settings':{'number_of_replicas':0},'mappings':{'properties':props}})
        for key, value in (CODES if codes else TEXT).items():
            call('PUT',name+'/_doc/'+key, value if codes else {'title':value})
            if not codes:
                call('POST',name+'/_analyze',{'field':'title','text':value})
        call('POST',name+'/_refresh')
        queries = ([{'exists':{'field':'code'}},{'term':{'_ignored':'code'}},{'term':{'code':'ABCDE'}}]
                   if codes else [{'match':{'title':'도시'}}])
        for q in [{'match_all':{}},*queries]:
            call('POST',name+'/_search',{'query':q})


def verify(doc):
    rows = iter(doc['calls'])
    results = []
    def check(method,path,body=None):
        m,p,b,tag,status,response = next(rows)
        assert (m,p,b)==(method,path,body) and status in (200,201)
        if not p:
            assert response['version']['number']=='9.6.0'
        if '_license' in p:
            assert response['license']=={'type':'basic','status':'active'}
        if '_analyze' in p:
            results.append([t['token'] for t in response['tokens']])
        if '_search' in p:
            assert response['_shards']['failed']==0 and not response['timed_out']
            ids=sorted(h['_id'] for h in response['hits']['hits'])
            results.append(''.join(ids))
    sequence(check)
    assert next(rows,None) is None
    print(doc['run'],results)
    assert results[:8]==['abcd','ac','bc','','abcd','abc','','bc']
    assert results[8:]==[['도시'],['도시를'],['도시','교통'],'abc','ac',['도시'],['도시'],['도시','교통'],'abc','abc']
    return results
def docker(*args, **kw):
    return subprocess.check_output(['docker',*args], text=True, timeout=100, **kw).strip()


def capture(run):
    password=secrets.token_hex(24)
    assert hashlib.sha512(Path(PLUGIN).read_bytes()).hexdigest()==SHA
    cid=docker('create','--pull=never','--network','none','--memory','3400m','--cpus','1',
               '-e','ELASTIC_PASSWORD','-e','ES_JAVA_OPTS=-Xms768m -Xmx768m',
               '-e','xpack.security.enabled=true','-e','xpack.security.http.ssl.enabled=false',
               '-e','xpack.license.self_generated.type=basic','-e','discovery.type=single-node',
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


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    if sys.argv[1:]==['--capture']:
        for run in (1,2):
            result=capture(run)
            with Path(__file__).with_name(f'run{run}.json').open('x') as f:
                json.dump(result,f,indent=2)
                f.write('\n')
            print(run,'saved',flush=True)
    elif len(sys.argv) == 1:
        for run in (1,2):
            result=verify(json.loads(Path(__file__).with_name(f'run{run}.json').read_text()))
            if run==1: first=result
            else: assert first==result
    else:
        raise SystemExit("usage: python3 -B trial.py [--capture]")
