"""Replay saved ES|QL responses, or capture two fresh isolated trials."""
import json
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'forecast-and-limits'))
import trial

# Two chat spans in a single conversation. Only the second output changes.
cases = [('zero', 0), ('missing', None), ('one', 1)]
query = """FROM spans
| STATS pairs = COUNT(TO_LONG(inp) + TO_LONG(outp)),
        together = SUM(TO_LONG(inp) + TO_LONG(outp)),
        separate = SUM(TO_LONG(inp)) + SUM(TO_LONG(outp))
  BY conversation"""
trial.DATA = [[{'conversation':'c', 'inp':60000, 'outp':10000},
               {'conversation':'c', 'inp':40000, **({} if v is None else {'outp':v})}]
              for _, v in cases]


def sequence(request, run):
    assert request('GET','')['version']['number'] == '9.6.0'
    license_info = request('GET','_license?filter_path=license.type,license.status')['license']
    assert license_info == {'type':'trial','status':'active'}
    request('PUT','spans',{'settings':{'number_of_replicas':0},'mappings':{'properties':{
        'conversation':{'type':'keyword'},'inp':{'type':'long'},'outp':{'type':'long'}}}})
    for (label,_), docs in zip(cases, trial.DATA, strict=True):
        body = ''.join(json.dumps({'index':{'_id':str(i)}})+'\n'+json.dumps(doc)+'\n'
                       for i, doc in enumerate(docs))
        assert request('POST','spans/_bulk?refresh=true&filter_path=errors',body)['errors'] is False
        request('POST','_query',{'query':query},label)


def verify(data, run):
    assert data['run']==run and data['input']==trial.DATA
    calls = iter(data['calls'])
    def replay(method,route,body=None,tag=None):
        call = next(calls)
        assert call[:5] == [method,route,body,tag,200]
        return call[-1]
    sequence(replay,run)
    assert next(calls,None) is None
    results = {c[3]:c[-1]['values'] for c in data['calls'] if c[1]=='_query'}
    print(run,results)
    assert results == {'zero':[[2,110000,110000,'c']], 'missing':[[1,70000,110000,'c']],
                       'one':[[2,110001,110001,'c']]}


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--capture']):
        raise SystemExit('python3 -B tokens.py [--capture]')
    trial.sequence = sequence
    for run in (1,2):
        path = here / f'tokens{run}.json'
        if sys.argv[1:]:
            with path.open('x') as output:
                json.dump(trial.capture(run),output,indent=2)
                output.write('\n')
        verify(json.loads(path.read_text()),run)
