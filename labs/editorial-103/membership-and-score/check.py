
import importlib.util
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('trial', here.parent/'ids-and-source/trial.py')
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)

events = [
    ('A', 'payment', 'request handled'),
    ('B', 'cart', 'payment failed'),
    ('C', 'payment', 'payment failed'),
]
scores = [('at', 90), ('below', 89), ('unknown', None)]
trial.DATA = json.loads(json.dumps([events, scores]))


def sequence(request, run):
    request('GET', '')
    request('GET', '_license?filter_path=license.type,license.status')
    for index, fields in [('events', {'service.name':'keyword', 'message':'text'}),
                          ('samples', {'initial':'integer', 'observed':'integer', 'current':'integer'})]:
        request('PUT', index, {'settings':{'number_of_replicas':0}, 'mappings':{
            'properties':{k:{'type':v} for k,v in fields.items()}}})
    for key, service, msg in events:
        request('PUT', 'events/_doc/'+key, {'service.name':service, 'message':msg})
    for key, value in scores:
        request('PUT', 'samples/_doc/'+key, dict(initial=91, current=85, observed=value))
    request('POST','events,samples/_refresh')
    for clause in ['MATCH(message, "payment")', 'service.name == "payment"']:
        request('POST','_query',{'query':'FROM events METADATA _id | WHERE '+clause+' | KEEP _id'})
    request('POST','_query',{'query':'FROM samples METADATA _id | EVAL decision = '
            'CASE(observed IS NULL, "unknown", observed >= 90, "met", "below") '
            '| KEEP _id, initial, observed, current, decision'})


def verify(data, run):
    expected = []
    sequence(lambda method, path, body=None: expected.append([method,path,body]), run)
    assert data['run'] == run and data['input'] == trial.DATA
    for actual, req in zip(data['calls'], expected, strict=True):
        assert actual[:3] == req and actual[4] in (200,201), (actual[1],actual[-1])
    r = [a[-1] for a in data['calls']]
    assert r[0]['version']['number']=='9.6.0' and r[1]['license']=={'type':'trial','status':'active'}
    for table in r[-3:]:
        assert not table.get('is_partial',False)
    results = [sorted(table['values']) for table in r[-3:]]
    print(run,results)
    assert results[:2] == [[['B'],['C']], [['A'],['C']]]
    assert results[2] == [['at',91,90,85,'met'], ['below',91,89,85,'below'],
                          ['unknown',91,None,85,'unknown']]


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
