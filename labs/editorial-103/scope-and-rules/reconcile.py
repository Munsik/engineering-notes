import ast,sys,json,hashlib,platform
from collections import Counter,defaultdict
from types import SimpleNamespace
from pathlib import Path
if not __debug__:raise RuntimeError()
out=dict(python=platform.python_version(),inputs={},runs=[],synthetic=[])
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
 b=(Path(sys.argv[1])/'labs'/p).read_bytes()
 out['inputs'][p]=sha(b)
 return json.loads(b) if p.endswith('.json') else b.decode()
def extract(p,fn,s):
 body=[n for n in ast.parse(read(p)).body if isinstance(n,ast.FunctionDef) and n.name==fn or isinstance(n,ast.Assign) and getattr(n.targets[0],'id','') in ('start','n','incident','hour')]
 exec(compile(ast.Module(body=body,type_ignores=[]),p,'exec'),s)
 return s[fn]
s={}
gen=extract('replay/signals.py','gen',s)
ml=SimpleNamespace(**s)
fixture=extract('controlled/anomaly.py','fixture',dict(ml=ml,defaultdict=defaultdict))
def hour(ts):return (ts-ml.start)//ml.hour
assert ml.incident==492 and ml.n==504
def scores(job):
 data=job['records']
 rows=data.get('records',[])
 assert len(rows)==data['count']<1000 and job['stats']['state']=='closed'
 incident=[r for r in rows if hour(r['timestamp'])==492]
 other=sorted({hour(r['timestamp']) for r in rows if hour(r['timestamp'])!=492 and r['record_score']>=25})
 assert all(480<=hour(r['timestamp'])<504 for r in rows)
 best=max((r['record_score'] for r in incident),default=None)
 assert (best or 0)==job['score'] and len(other)==job['other25']
 return dict(maximum=best,other25=other,records=len(incident))
for i in (1,2):
 a={}
 out['runs'].append(a)
 for label,p in read(f'controlled/results/anomaly{i}.json')['profiles'].items():
  rows=list(fixture(label))
  assert sha(json.dumps(rows).encode())==p['input_sha256'] and len(rows)==p['count']
  values=[r['wait'] for r in rows if r.get('host')=='app0' and hour(r['ts'])==492]
  assert values==[dict(normal=.01,mild=.16,strong=.85)[label]]
  for k in ['06','06base']:
   assert p['jobs'][k]['stats']['data_counts']['processed_record_count']==sum(r['kind']=='host' for r in rows)
  a[label]=dict(count=len(rows),sha=p['input_sha256'],wait=values,results={k:scores(v) for k,v in p['jobs'].items()})
 assert a['mild']['results']['06']['maximum'] is None
 assert a['mild']['results']['06base']['maximum']>=25 and a['strong']['results']['06']['maximum']>=25
 jobs=read(f'replay/results/ml{i}.json')['cases']
 a['replay']={k:scores(v) for k,v in jobs.items()}
 a['mixed']=[dict(index=r['detector_index'],function=jobs['12']['config']['detectors'][r['detector_index']]['function'],score=r['record_score']) for r in jobs['12']['records']['records'] if hour(r['timestamp'])==492]
 assert max(a['mixed'],key=lambda r:r['score'])['index']==2 and all(r['index']!=0 for r in a['mixed'])
 a['counts']={h:dict(Counter(r.get('service',r['kind']) for r in gen() if hour(r['ts'])==h and r['kind'] in ('web','traffic'))) for h in (468,492)}
 a['forecast']=[(hour(r['timestamp']),r['forecast_prediction']) for r in jobs['11']['forecast']]
 assert [t for t,p in a['forecast']]==list(range(503,509))
 a['model_bytes']=[jobs[k]['stats']['model_size_stats']['model_bytes'] for k in ('12','12s0','12s1','12s2')]
 def calls(key):return read(f'editorial-103/{key}/run{i}.json')['calls']
 sets={path:{x['id']:x['synonyms'] for x in res['synonyms_set']} for method,path,b,tag,status,res in calls('restore-and-scope') if method=='GET' and path.startswith('_synonyms/') and status==200}
 full=sets['_synonyms/complete?size=20']
 short=sets['_synonyms/partial?size=20']
 expected={f'r{j:02}':f'pc{j}, computer{j}' for j in range(11)}
 assert full==expected and short==sets['_synonyms/source'] and set(full)-set(short)=={'r10'}
 a['pages']=sets
 changed=dict(full,r10='pc10, computer1')
 probes=[]
 for table in [full,changed,dict(changed,r10=full['r10'])]:
  probes.append(dict(count=len(table),keys_match=sorted(table)==sorted(expected),r10=table['r10'],mismatch=[k for k in expected if table[k]!=expected[k]]))
 assert [p['mismatch'] for p in probes]==[[],['r10'],[]]
 out['synthetic'].append(probes)
 results=[]
 for method,path,b,tag,status,res in calls('keep-matches'):
  if path.startswith('titles/_search'):
   assert status==200 and not res['timed_out'] and not res['_shards']['failed']
   results.append([b['query']['match']['title'],[d['_id'] for d in res['hits']['hits']]])
 assert [v for _,v in results]==[['a'],[],[],['a'],['a'],['a'],['a'],[],['a'],['a']]
 a['queries']=results
 row=json.loads(read('editorial-103/synonym-cache/runs.ndjson').splitlines()[i-1])
 a['cache']={k:row[k] for k in ('after_count','after_zero','uncached','clear1_count','clear1_zero')}
 assert [x[0] for x in a['cache'].values()]==[0,0,1,1,1]
out['different_fields']=[k for k,v in out['runs'][0].items() if out['runs'][1][k]!=v]
print(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True))
