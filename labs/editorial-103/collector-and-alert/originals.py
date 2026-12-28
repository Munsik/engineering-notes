"""Recompute from archived fields. No new product observations."""
import json
from pathlib import Path
from collections import Counter
from datetime import datetime as dt, timedelta

labs = Path(__file__).resolve().parents[2]
def read(path):
    return json.loads((labs/(path+'.json')).read_text())

for f in ('pilot','reenroll'):
    sample = read('field-validation/'+f)
    print(f,sample['agents'],sample['versions']['buckets'])
    assert sorted((a['version'],a['revision'],a['status']) for a in sample['agents']) == [
        ('9.5.4',6,'online'),('9.5.5',6,'online')]
    assert all(set(a)=={'version','revision','status'} for a in sample['agents'])
policies = read('field-validation/policy')
assert len(policies)==8
for p in policies:
    host=p['name']
    other = 'canary' if host=='control' else 'control'
    seen = next(t for t,s in p['polls'] if s[host][:2]==[p['target'],'online'])
    assert all(s[other][0]==p['before'][other][0] for t,s in p['polls'])
    print('policy',host,p['target'],p['ack'],seen)
x=read('field-validation/rollout')
assert len(x['changes'])==4
for change in x['changes']:
    start=change['start']
    t,w,c,s=next(row for row in x['polls'] if row[0]>=start and row[2]>change['sent_before']
                 and row[3].get('canary',[None]*3)[1:3]==['online',change['version']])
    assert t==change['observed']
    print('image',change['version'],t,round(t-start,3),w,c,w-c,change['same_id'])
seq=Counter(n for n,v in x['received'])
assert seq==Counter(range(len(x['send_s']))) and len(seq)==1044
print('unique complete',len(seq),'no per-event enrollment ID',Counter(v for n,v in x['received']))
a=read('ops-checks/results/alerts')
for kind,expected in [('windows',[4,4,0,4]),('explicit',[2,2,2,2])]:
    windows=read('ops-checks/results/'+kind)
    assert len(windows)==2
    for w in windows:
        cfg=w['schedule']['custom']
        start=dt.fromisoformat(cfg['start'])
        end=start+timedelta(seconds={'2m':120,'90s':90}[cfg['duration']])
        acts=[(dt.fromisoformat(r['@timestamp']),r['action_type']) for r in a['.alert-actions']]
        counts=Counter(op for t,op in acts if start<=t<end)
        times=[dt.strptime(r['executed_at'].split(' (')[0],'%a %b %d %Y %H:%M:%S GMT%z')
               for r in a['notes-96-ua2-notify']]
        result=[counts[k] for k in ('fire','notified','suppress')]+[sum(start<=t<end for t in times)]
        print(w['title'],start,end,result)
        assert result==expected
        if kind=='explicit':
            evals=[dt.fromisoformat(r['@timestamp']) for r in a['.rule-events']]
            offset=lambda t:round((t-start).total_seconds(),2)
            print('eval',offset(max(t for t in evals if t<start)),offset(min(t for t in evals if start<=t<end)),
                  'actions',sorted((offset(t),op) for t,op in acts if start<=t<end),
                  'receipt', [offset(t) for t in times if start<=t<end])
ech=read('detection/silencing/results/ech-9.6.0')
ep=ech['experiment_3_snooze_new_episode']
assert '11:43' in ep['rule_events'] and 'snooze' in ep['snooze']
print('ECH 11:43 group snooze, separate from synthetic ack histories')
