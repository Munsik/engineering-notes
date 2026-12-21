"""Capture two isolated Elasticsearch runs. Default to offline validation."""
import json
from pathlib import Path
import sys
import platform
import secrets
import subprocess
import os
import time

IMAGE = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
START = 1767225600000
HOUR = 3600000
DATA = [{'ts':START+h*HOUR,'host':host,'value':20+h%24+i}
        for h in range(168) for i,host in enumerate(('a','b'))]
MEAN = {'function':'mean','field_name':'value'}
POP = dict(MEAN, over_field_name='host')
CASES = [('single', [MEAN], 16), ('double', [MEAN], 32),
         ('population', [POP], 16), ('mixed', [MEAN, POP], 16)]
STATS = '_ml/anomaly_detectors/_stats?filter_path=count,jobs.job_id,jobs.state,jobs.node.id,jobs.assignment_explanation,jobs.model_size_stats,jobs.data_counts.processed_record_count,jobs.forecasts_stats'


def sequence(request, run, pause=time.sleep):
    request('GET','')
    request('GET','_license?filter_path=license.type,license.status')
    request('PUT','signals',{'settings':{'number_of_replicas':0},
            'mappings':{'properties':{'ts':{'type':'date'},'host':{'type':'keyword'},'value':{'type':'double'}}}})
    bulk = ''.join('{"index":{}}\n'+json.dumps(doc)+'\n' for doc in DATA)
    request('POST','signals/_bulk?refresh=true&filter_path=errors',bulk)
    for name, detectors, mb in CASES:
        job = '_ml/anomaly_detectors/'+name
        feed = '_ml/datafeeds/feed-'+name
        request('PUT',job,{'analysis_config':{'bucket_span':'1h','detectors':detectors},
                'analysis_limits':{'model_memory_limit':str(mb)+'mb'},'data_description':{'time_field':'ts'}})
        request('PUT',feed,{'job_id':name,'indices':['signals']})
        request('POST',job+'/_open')
        request('POST',feed+'/_start',{'start':str(START),'end':str(START+168*HOUR)})
        for _ in range(60):
            result=request('GET',job+'/_stats?filter_path=jobs.state,jobs.data_counts.processed_record_count')
            if result['jobs'][0]['state']=='closed':
                break
            pause(1)
        else:
            raise TimeoutError(name)
        request('POST',job+'/_open')
        request('GET',job+'?filter_path=jobs.job_id,jobs.analysis_limits')
        request('GET',STATS,None,name)
        request('GET','_ml/data_frame/analytics/_stats?from=0&size=100&filter_path=count,data_frame_analytics.id,data_frame_analytics.state,data_frame_analytics.node.id,data_frame_analytics.assignment_explanation')
        result=request('POST',job+'/_forecast',{'duration':'24h'},name)
        if 'forecast_id' in result:
            for _ in range(40):
                stats=request('GET',job+'/_stats?filter_path=jobs.forecasts_stats')
                if stats['jobs'][0]['forecasts_stats']['status'].get('finished'):
                    break
                pause(1)
            query={'size':500,'_source':['timestamp','detector_index','job_id','forecast_id'],
                   'query':{'bool':{'filter':[{'term':{'forecast_id':result['forecast_id']}},
                                              {'term':{'result_type':'model_forecast'}}]}}}
            request('POST','.ml-anomalies-*/_search?filter_path=_shards,hits.total,hits.hits._source',query,name)
        request('POST',job+'/_close')


def verify(data, run):
    assert data['input'] == DATA and data['run'] == run
    calls = iter(data['calls'])

    def replay(method, path, body=None, tag=None):
        row = next(calls)
        assert row[:4] == [method, path, body, tag], path
        code, value = row[-2:]
        if tag == 'population' and path.endswith('/_forecast'):
            assert code == 400 and 'population' in value['error']['reason']
        else:
            assert code == 200, path
        if not path:
            assert value['version']['number'] == '9.6.0'
        elif path.startswith('_license'):
            assert value['license'] == {'type':'trial', 'status':'active'}
        elif '_bulk' in path:
            assert not value['errors']
        elif path == STATS:
            job, = [j for j in value['jobs'] if j['job_id'] == tag]
            assert job['state'] == 'opened' and job['node']['id']
            assert job['data_counts']['processed_record_count'] == len(DATA)
            stats = job['model_size_stats']
            limit = (32 if tag == 'double' else 16) * 1024**2
            assert stats['model_bytes_memory_limit'] == limit
            print(run, tag, limit, stats['model_bytes'], stats['peak_model_bytes'],
                  stats['model_bytes_exceeded'], stats['memory_status'])
        elif 'data_frame/analytics' in path:
            assert value['count'] == 0
        elif 'analysis_limits' in path:
            job, = value['jobs']
            assert job['analysis_limits']['model_memory_limit'] == ('32mb' if job['job_id']=='double' else '16mb')
        elif path.endswith('/_forecast') and tag != 'population':
            assert value['acknowledged'] and value['forecast_id']
        elif '_search' in path:
            assert value['_shards']['failed'] == 0
            assert value['hits']['total'] == {'relation':'eq','value':24}
            rows = [h['_source'] for h in value['hits']['hits']]
            assert all(r['job_id']==tag and r['forecast_id']==body['query']['bool']['filter'][0]['term']['forecast_id'] for r in rows)
            # A regression check for these captures, not a product guarantee.
            assert sorted((r['detector_index'], r['timestamp']) for r in rows) == [
                (0, START+i*HOUR) for i in range(167, 191)]
            print(run, tag, '24 consecutive hours for detector 0')
        return value

    sequence(replay, run, lambda seconds: None)
    assert next(calls, None) is None


def docker(*args, **kw):
    return subprocess.check_output(['docker',*args], text=True, timeout=100, **kw).strip()


def capture(run):
    password=secrets.token_hex(24)
    cid=docker('run','-d','--pull=never','--network','none','--memory','3400m','--cpus','1',
               '-e','ELASTIC_PASSWORD','-e','ES_JAVA_OPTS=-Xms768m -Xmx768m',
               '-e','xpack.security.enabled=true','-e','xpack.security.http.ssl.enabled=false',
               '-e','xpack.license.self_generated.type=trial','-e','discovery.type=single-node',
               '-e','xpack.ml.enabled=true','-e','ingest.geoip.downloader.enabled=false',IMAGE,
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
            if body is not None:
                config+='data = '+json.dumps(body if isinstance(body,str) else json.dumps(body))+'\n'
            output=docker('exec','-i',cid,'curl','-K','-','-H','Content-Type: application/json',
                          *options,input=config)
            data,code=output.rsplit('\n',1)
            calls.append([method,route,body,tag,int(code),json.loads(data)])
            if int(code)>=400 and not route.endswith('_forecast'):
                raise RuntimeError((route,code,data[:750]))
            return calls[-1][-1]
        sequence(request,run)
        result={'input':DATA,'run':run,'image':docker('image','inspect','-f','{{.Id}}',IMAGE),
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
            verify(json.loads(Path(__file__).with_name(f'run{run}.json').read_text()),run)
    else:
        raise SystemExit("usage: python3 -B trial.py [--capture]")
