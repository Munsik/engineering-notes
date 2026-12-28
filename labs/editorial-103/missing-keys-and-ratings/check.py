
import importlib.util
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('trial', here.parent/'ids-and-source/trial.py')
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)

seq = [1, 3, None]
grades = [3, 2, 1, 0, None]
trial.DATA = [seq, grades]


def sequence(request, run):
    request('GET', '')
    request('GET', '_license?filter_path=license.type,license.status')
    for index, field in [('events','labels.seq'), ('items','pos')]:
        request('PUT', index, {'settings':{'number_of_replicas':0}, 'mappings':{
            'properties':{field:{'type':'long'}}}})
    for i, value in enumerate(seq):
        request('PUT','events/_doc/'+str(i), {} if value is None else {'labels.seq':value})
    for i in range(5):
        request('PUT','items/_doc/'+str(i), {'pos':i})
    request('POST','events,items/_refresh')
    for condition in ['', ' | WHERE labels.seq IS NOT NULL']:
        request('POST','_query',{'query':'FROM events'+condition+
                ' | STATS copies = COUNT(*) BY labels.seq'
                ' | STATS received = COUNT(*), min_seq = MIN(labels.seq), max_seq = MAX(labels.seq)'
                ' | EVAL expected = max_seq - min_seq + 1, missing = expected - received'
                ' | KEEP received, expected, missing'})
    for ignore in [False, True]:
        request('POST','items/_rank_eval',{'requests':[{
            'id':'fixed', 'request':{'query':{'match_all':{}},'sort':[{'pos':'asc'}]},
            'ratings':[{'_index':'items','_id':str(i),'rating':g}
                       for i,g in enumerate(grades) if g is not None]}],
            'metric':{'precision':{'k':5,'relevant_rating_threshold':2,'ignore_unlabeled':ignore}}})


def verify(data, run):
    expected = []
    sequence(lambda method, path, body=None: expected.append([method,path,body]), run)
    assert data['run'] == run and data['input'] == trial.DATA
    for actual, req in zip(data['calls'], expected, strict=True):
        assert actual[:3] == req and actual[4] in (200,201), (actual[1],actual[-1])
    r = [a[-1] for a in data['calls']]
    assert r[0]['version']['number']=='9.6.0' and r[1]['license']=={'type':'trial','status':'active'}
    for table, counts in zip(r[-4:-2], [[3,3,0],[2,3,1]], strict=True):
        print(run,table['values'])
        assert not table.get('is_partial',False) and table['values']==[counts]
    for result, denom in zip(r[-2:], [5,4], strict=True):
        assert not result['failures']
        row = result['details']['fixed']
        print(run,row['metric_score'],row['metric_details'])
        assert [hit['hit']['_id'] for hit in row['hits']]==list('01234')
        assert [hit['rating'] for hit in row['hits']]==grades
        assert row['metric_score']==result['metric_score']==2/denom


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
