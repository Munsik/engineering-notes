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
KEY = 'xpack.security.audit.logfile.events.emit_security_config_change_actor'
SCOPE = 'notes-correlation'
# A and B are two independent observations of the same synthetic calls.
# The final record is exactly at the excluded right boundary.
DATA = [('00','a','x'),('01','a','y'),('02','a','z'),
        ('00','b','x'),('01','b','x'),('02','b','z'),('03','b','y')]
WINDOW = 'FROM notes-correlation | WHERE @timestamp >= "2026-12-01T00:00:00Z" AND @timestamp < "2026-12-01T00:03:00Z"'
DETAIL = ' | STATS a = COUNT(*) WHERE stream == "a", b = COUNT(*) WHERE stream == "b" BY call_id | SORT call_id'
TOTAL = ' | STATS n = COUNT(*) BY stream | SORT stream'


def sequence(request, run):
    request('GET','?filter_path=version.number')
    request('GET','_license?filter_path=license.type')
    request('PUT','_cluster/settings',{'persistent':{'xpack.security.audit.enabled':True}})
    request('PUT',SCOPE,{'settings':{'number_of_shards':1,'number_of_replicas':0},
                         'mappings':{'properties':{'@timestamp':{'type':'date'},
                                                   'stream':{'type':'keyword'},'call_id':{'type':'keyword'}}}})
    for i,(minute,stream,key) in enumerate(DATA):
        request('PUT',f'{SCOPE}/_doc/{i}',{'@timestamp':f'2026-12-01T00:{minute}:00Z','stream':stream,'call_id':key})
    request('POST',SCOPE+'/_refresh')
    for key in (['0','9'] if run==1 else ['9','0']):
        request('POST',SCOPE+'/_search',{'_source':False,'query':{'ids':{'values':[key]}}},'search-'+key)
    for flag in (['default',True,False] if run==1 else ['default',False,True]):
        if flag!='default':
            request('PUT','_cluster/settings',{'persistent':{KEY:flag}})
        name = 'audit-case-'+str(flag).lower()
        request('PUT','_security/role/'+name,{'cluster':[], 'indices':[]},name)
    for end in (['03','04'] if run==1 else ['04','03']):
        for suffix in (TOTAL,DETAIL):
            request('POST','_query',{'query':WINDOW.replace('00:03:00',f'00:{end}:00')+suffix})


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
            if body is not None:
                config+='data = '+json.dumps(json.dumps(body))+'\n'
            extra=['-H','X-Opaque-Id:'+tag] if tag else []
            output=docker('exec','-i',cid,'curl','-sS','--max-time','60','-K','-','-H',
                          'Content-Type: application/json',*extra,'-X',method,'-w','\n%{http_code}',
                          'http://127.0.0.1:9200/'+route,input=config)
            data,code=output.rsplit('\n',1)
            if code not in ('200','201'):
                raise RuntimeError(route,code,json.loads(data)['error']['reason'][:180])
            calls.append([method,route,body,tag,int(code),json.loads(data)])
        sequence(request,run)
        time.sleep(2)
        events=[]
        for line in docker('logs',cid,stderr=subprocess.DEVNULL).splitlines():
            if not line.startswith('{'):
                continue
            e=json.loads(line)
            if e.get('event.action') not in ('access_granted','put_role'):
                continue
            if (str(e.get('opaque_id','')).startswith(('audit-case-','search-'))
                    or str(e.get('put',{}).get('role',{}).get('name','')).startswith('audit-case-')):
                events.append({k:e[k] for k in ('opaque_id','request.id','action','event.action','event.type','user.name','indices','put') if k in e})
        result={'run':run,'image':docker('image','inspect','-f','{{.Id}}',IMAGE),
                'platform':platform.machine(),'python':platform.python_version(),'calls':calls,'events':events}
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
        seen = set()
        for run in (1,2):
            ids = verify(json.loads(Path(__file__).with_name(f'run{run}.json').read_text()),run)
            assert not seen.intersection(ids)
            seen.update(ids)
    else:
        raise SystemExit("usage: python3 -B trial.py [--capture]")
