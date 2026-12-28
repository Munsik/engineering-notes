"""Offline checks and Kibana Console request generator. Does not contact a cluster."""
from collections import Counter
import json
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError('Enable assertions')
here = Path(__file__).resolve().parent
labs = here.parents[1]
sys.path.insert(0, str(labs / 'search'))
from catalog import CATS, gen

obs = json.loads((here / 'ech.json').read_text())
modes = ['standard', 'discard', 'mixed', 'none']
terms = CATS + ['폰', '휴대폰']


def request(mode, positions=False):
    path = 'POST _analyze?filter_path=tokens.token'
    if positions:
        path += ',tokens.position,tokens.positionLength'
    body = {'analyzer':mode} if mode=='standard' else {
        'tokenizer': {'type':'nori_tokenizer','decompound_mode':mode},
        'filter': ['nori_part_of_speech','nori_readingform','lowercase']}
    body['text'] = ['휴대폰케이스'] if positions else terms
    return path + '\n' + json.dumps(body, ensure_ascii=False, separators=(',',':'))


if sys.argv[1:] == ['console']:
    print('GET /?filter_path=version.number\n')
    for mode in modes + modes[::-1]:
        print(request(mode), end='\n\n')
    for mode in ('mixed','none','discard','discard','none','mixed'):
        print(request(mode, True), end='\n\n')
    sys.exit()

def transcription_check(s):
    # Console's parsed JSON was compacted with JSON.stringify. These responses
    # contain BMP characters only. The rolling sum catches copying errors.
    n = 0
    for c in s:
        n = (31*n + ord(c)) % 2**32
    return [len(s), n]


lines = (here / 'responses.ndjson').read_text().splitlines()
assert len(lines)==15 and [transcription_check(s) for s in lines]==obs['checks']
rows = [json.loads(s) for s in lines]
assert obs['orders'] == [modes,modes[::-1]]
assert obs['position_orders']==[['mixed','none','discard'],['discard','none','mixed']]
assert obs['status'] == [200]*15 and rows[0]['version']['number']=='9.6.0'
assert rows[1:5]==rows[5:9][::-1] and rows[9:12]==rows[12:15][::-1]
assert [t['token'] for t in rows[1]['tokens']]==terms
positions = dict(zip(obs['position_orders'][0], [r['tokens'] for r in rows[9:12]]))
for m in modes[1:]:
    expected = {'mixed':[0,0,1,2], 'none':[0,1], 'discard':[0,1,2]}[m]
    assert [t['position'] for t in positions[m]] == expected
    assert positions[m][-1]['token'] == '케이스'
assert positions['mixed'][0] == {'token':'휴대폰','position':0,'positionLength':2}

base = labs / 'search/korean-analysis/results'
c,g = [json.loads((base / f'exp_{letter}.json').read_text()) for letter in 'cg']
truth = Counter(d['category'] for d in gen(100000))
assert {k:v for k,v in truth.items() if '폰' in k} == {'스마트폰':7173,'휴대폰케이스':7131,'무선이어폰':7204}
assert '폰' not in c['match'] and not any('standard' in k for k in g['폰'])
for lang in ('','en'):
    text = (labs.parent / 'src/content/docs' / lang / 'search/04-korean-analysis.md').read_text().replace('**','')
    for term,kind in [('이어폰','match'),('무선 이어폰','match'),('청소기','match'),('휴대폰','match'),('휴대폰','match_phrase')]:
        values = [c['truth_by_category'][term]]+[c[kind][term][m] for m in modes]
        row, = [s for s in text.splitlines() if s.startswith('| '+term) and s.count('|')==7 and ('match_phrase' in s)==(kind=='match_phrase')]
        assert row.endswith(' | '.join(f'{n:,}' for n in values)+' |'),row
    match = [g['폰']['same_'+m]['match'] for m in modes[1:]]
    expected = truth['스마트폰']+truth['휴대폰케이스']
    marker = 'No record' if lang else '기록 없음'
    assert f'| {expected:,} | {marker} | ' + ' | '.join(f'{n:,}' for n in match)+' |' in text
    for field in ('title','description'):
        sizes = [c['size'][m][field] for m in modes]
        assert f'| `{field}` | '+' | '.join(f'{n/1e6:.2f}MB' for n in sizes)+' |' in text
    assert round((sizes[2]/sizes[1]-1)*100)==24
    assert [g['휴대폰케이스'][k]['match_phrase'] for k in
            ('index_mixed_search_discard','index_mixed_search_none','same_mixed')]==[7131,0,7131]
    assert 'ech' in text.lower() and 'positionLength' in text
for run in (1,2):
    rows=json.loads((labs/f'replay/results/syn{run}.json').read_text())
    for row in rows:
        assert len(row['put_ms'])==20
        for lang in ('','en'):
            text=(labs.parent/'src/content/docs'/lang/'search/05-synonyms.md').read_text()
            puts=sum(row['put_ms'])
            assert f"{puts+row['reload_ms']:.3f}" in text
            if not row['refresh']:
                assert f'{puts:.3f}' in text and f"{row['reload_ms']:.3f}" in text
print('Checked 100,000 generated categories, C/G tables, ECH position summary and two synonym runs.')
