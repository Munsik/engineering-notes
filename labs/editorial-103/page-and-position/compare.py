import hashlib, json, os, platform, secrets, subprocess, sys, time
from pathlib import Path

IMAGE = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
PLUGIN = 'analysis-nori-9.6.0.zip'
SHA = '42da7d07eff67f4e0d7c76baf5063d321a78274f6433b1dff6ce427aa666a5e8905d084aa8816e610c50a029fc5b8e44a6b68e49adfb445c0041b4f950608f76'
def docker(*args, **kw):
    return subprocess.check_output(['docker',*args], text=True, timeout=100, **kw).strip()


def capture(run):
    password=secrets.token_hex(24)
    assert hashlib.sha512(Path(PLUGIN).read_bytes()).hexdigest()==SHA
    cid=docker('create','--pull=never','--network','none','--memory','3400m','--cpus','1',
               '-e','ELASTIC_PASSWORD','-e','ES_JAVA_OPTS=-Xms768m -Xmx768m',
               '-e','xpack.security.enabled=true','-e','xpack.security.http.ssl.enabled=false',
               '-e','xpack.license.self_generated.type=trial','-e','discovery.type=single-node',
               '-e','xpack.ml.enabled=true','-e','ingest.geoip.downloader.enabled=false',IMAGE,'bash','-c','bin/elasticsearch-plugin install --batch file:///usr/share/elasticsearch/nori.zip && exec /usr/local/bin/docker-entrypoint.sh eswrapper',
               env=dict(os.environ,ELASTIC_PASSWORD=password))
    try:
        docker('cp',PLUGIN,cid+':/usr/share/elasticsearch/nori.zip')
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



def sequence(call):
    print(call('GET','?filter_path=version.number'))
    print(call('GET','_license?filter_path=license.type,license.status'))
    call('GET','_nodes/plugins?filter_path=nodes.*.plugins.name,nodes.*.plugins.version')
    root = '_ml/data_frame/analytics/'
    for key in ['a','b']:
        call('PUT','raw-'+key,{'settings':{'number_of_replicas':0},'mappings':{'properties':{'v':{'type':'long'}}}})
        call('PUT','raw-'+key+'/_doc/1?refresh=true',{'v':1})
        call('PUT',root+key,{'source':{'index':'raw-'+key},'dest':{'index':'dest-'+key},
                             'analysis':{'outlier_detection':{}}})
    for offset in [0,0,1,2]:
        page=call('GET',root+'_stats?from='+str(offset)+'&size=1&filter_path=count,data_frame_analytics.id,data_frame_analytics.state,data_frame_analytics.node.id')
        print(offset,page)
    call('PUT','catalog',{'settings':{'number_of_replicas':0},'mappings':{'properties':{'title':{'type':'text','analyzer':'nori'}}}})
    for key,title in [('a','도시 교통'),('b','도시 버스 교통')]:
        call('PUT','catalog/_doc/'+key,{'title':title})
        tokens=call('POST','catalog/_analyze',{'field':'title','text':title})
        print(key,[(t['token'],t['position']) for t in tokens['tokens']])
    call('POST','catalog/_refresh')
    for slop in [0,1,0]:
        res=call('POST','catalog/_search',{'_source':False,'query':{'match_phrase':{'title':{'query':'도시 교통','slop':slop}}}})
        assert not res['timed_out'] and not res['_shards']['failed']
        print(slop,sorted(t['_id'] for t in res['hits']['hits']))


if __name__ == '__main__':
    assert __debug__
    for i in [1,2]:
        with Path(f'run{i}.json').open('x') as f:
            json.dump(capture(i),f,ensure_ascii=False,indent=2)
            f.write('\n')
