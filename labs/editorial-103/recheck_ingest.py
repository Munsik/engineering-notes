from pathlib import Path
import base64, json, zlib, re, subprocess, sys
def read(p):
    return json.loads(Path('labs/'+p).read_text())
for name in ['reconciliation','counting']:
    print('record replay', name, flush=True)
    subprocess.run([sys.executable,'-B',f'labs/editorial-103/{name}/verify.py'],check=True)
for i in [1,2]:
    x=read(f'controlled/results/path-{i}-stop-256.json')
    ids=json.loads(zlib.decompress(base64.b64decode(x['ids'])))
    assert not x['sent']['errors'] and x['sent']['n']==64000
    assert len(ids)==x['stored'] and len(set(ids))==x['unique']
    assert not set(ids)-set(range(64000))
    print(i,'sent stored unique missing extra simple_gap',64000,len(ids),len(set(ids)),len(set(range(64000))-set(ids)),len(ids)-len(set(ids)),64000-len(ids))
    ech=read('repeat-96/ech-sequence.json')[10*(i-1):10*i]
    assert ech[0]['acknowledged'] and not ech[1]['errors']
    for j,seq in enumerate([list(range(1,11)),[2,3,4,4,4,5,6,7,8,9],[1,2,3,4,4,4,6,7,8,10],[2,3,4,4,4,5,6,7,8,9,11]]):
        a,b=ech[2+j*2:4+j*2]
        assert not a['is_partial'] and not b['is_partial']
        valid=[x for x in seq if 1<=x<=10]
        dup=lambda values:sum(values.count(k)>1 for k in set(values))
        span=max(seq)-min(seq)+1
        assert a['values']==[[len(set(seq)),dup(seq),min(seq),max(seq),span,span-len(set(seq))]]
        assert b['values']==[[len(set(valid)),len(valid),dup(valid),10-len(set(valid)),len(valid)-len(set(valid))]]
        print(i,'ech',j,a['values'],b['values'])
    get=lambda name:read(f'ops-checks/results/dlq-{i}/{name}.json')
    ignored=get('ignored')
    print(i,'ignored settings',ignored['settings'])
    assert len(ignored['hits'])==8
    assert sorted(h['_ignored'][0] for h in ignored['hits'] if h.get('_ignored'))==['code']*2+['qty']*4
    for label in ['default','dlq']:
        results=[get(label+'-'+s) for s in ['main','retry1','retry2']]
        counts=[len(r['hits']) for r in results]
        events=[len(r['dlq_events']) for r in results]
        print(i,label,counts,events)
        assert counts==([8,8,8] if label=='default' else [2,6,6])
        assert events==([0,0,0] if label=='default' else [0,6,6])
        assert results[1]['hits']==results[2]['hits']
        if label=='dlq':
            for r in results[1:]:
                assert all('status: 400' in tr and ' miss ' in tr for tr in r['dlq_events'])
                assert sum('failed to parse field [qty]' in tr for tr in r['dlq_events'])==4
                assert len({h['key'] for h in r['hits'] if re.fullmatch('[a-f0-9]{64}',h['key'])})==4
                assert sorted(h['qty'] for h in r['hits'])==[1,1,3,3,4,4]
print('checked existing captures only')
