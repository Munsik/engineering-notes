"""Two independent decisions, using the repository's isolated node runner."""
import importlib.util
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('trial', here.parent/'ids-and-source/trial.py')
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)
doc = {'service.name': 'shop', 'route': ['b', 'a', 'b']}
# IDs are scoped to the original minute, including delayed arrivals.
rows = []
for case in ('lower', 'steady'):
    for minute in (0, 1):
        for stage in ('sent', 'received', 'stored'):
            count = 4 if minute == 0 or (stage == 'sent' and case == 'steady') else 2
            for seq in range(1, count+1):
                rows.append(dict(scenario=case, minute=minute, observed=minute, stage=stage, seq=seq))
for stage in ('received', 'stored'):
    for seq in (3, 4):
        rows.append(dict(scenario='steady', minute=1, observed=2, stage=stage, seq=seq))


def sequence(request, run):
    request('GET', '')
    request('GET', '_license?filter_path=license.type,license.status')
    for name, mode, keep in [('original','stored','none'), ('rebuilt','synthetic','none'),
                             ('arrays','synthetic','arrays')]:
        settings = {'number_of_replicas':0, 'index.mapping.source.mode':mode}
        if keep == 'arrays':
            settings['index.mapping.synthetic_source_keep'] = keep
        props = {k: {'type':'keyword'} for k in doc}
        request('PUT', name, {'settings':settings, 'mappings':{'properties':props}})
        request('PUT', name+'/_doc/1?refresh=true', doc)
        request('GET', name+'/_doc/1')
    props = {k:{'type':'integer' if isinstance(v,int) else 'keyword'} for k,v in rows[0].items()}
    request('PUT','receipts',{'settings':{'number_of_replicas':0},'mappings':{'properties':props}})
    for num, row in enumerate(rows):
        request('PUT',f'receipts/_doc/{num}',row)
    request('POST','receipts/_refresh')
    for cutoff in (1, 2):
        request('POST','_query',{'query':f'FROM receipts | WHERE observed <= {cutoff} '
                '| KEEP scenario, minute, stage, seq | SORT scenario, minute, stage, seq | LIMIT 100'})


def verify(data, run):
    expected = []
    sequence(lambda method, path, body=None: expected.append([method,path,body]), run)
    assert data['run'] == run and data['input'] == trial.DATA
    for actual, req in zip(data['calls'], expected, strict=True):
        assert actual[:3] == req and actual[4] in (200,201), (actual[1],actual[-1])
    r = [a[-1] for a in data['calls']]
    assert r[0]['version']['number']=='9.6.0' and r[1]['license']=={'type':'trial','status':'active'}
    outcomes = []
    for pos in (4,7,10):
        obj = r[pos]['_source']
        outcomes.append((obj['route'][0],obj.get('service.name')))
        print(run, r[pos]['_index'],obj,outcomes[-1])
    assert outcomes == [('b','shop'), ('a',None), ('b',None)]
    assert r[10]['_source'] == {'service':{'name':'shop'}, 'route':doc['route']}
    for cutoff, table in enumerate(r[-2:],1):
        assert not table.get('is_partial',False)
        assert [col['name'] for col in table['columns']]==['scenario','minute','stage','seq']
        assert len(table['values']) == (38 if cutoff == 1 else 42)
        for case in ('lower','steady'):
            for m in (0,1):
                sent, received, stored = [{i for c,t,k,i in table['values'] if (c,t,k)==(case,m,s)}
                                           for s in ('sent','received','stored')]
                full = {1,2,3,4}
                assert sent == (full if not m or case=='steady' else {1,2})
                assert received == stored == (full if not m or (cutoff==2 and case=='steady') else {1,2})
                print(run,cutoff,case,m,len(sent),len(received),len(stored),sorted(sent-stored))


trial.DATA = {'doc':doc, 'receipts':rows}
trial.sequence = sequence
if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    for n in (1,2):
        p = here/f'run{n}.json'
        if sys.argv[1:] == ['--capture']:
            with p.open('x') as f:
                print(json.dumps(trial.capture(n),separators=(',',':')),file=f)
        verify(json.loads(p.read_text()), n)
