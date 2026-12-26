"""Use the existing probe and transfer settings. Keep both passes and every answer."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'transfer'))
import evaluate
import probe

selected = {'ml/anomaly-detection/04-reading-results.md', 'search/12-context-metrics.md'}
if sys.argv[1:] not in (['original'], ['draft'], ['revision']):
    raise SystemExit('Use original at ea402a8 or draft at d94fb49 or revision with the revised text.')
label = sys.argv[1]
folder = Path.cwd() / label
folder.mkdir()
for mode in ['after','responses','explain']:
    file = (probe.HERE if mode == 'after' else evaluate.HERE) / (mode + '.jsonl')
    rows = file.read_text().splitlines()
    retained = [r for r in rows if json.loads(r)['slug'] not in selected]
    assert len(retained) == 202
    for n in (1,2):
        out = folder / f'{mode}{n}.jsonl'
        out.write_text('\n'.join(retained)+'\n')
        if mode == 'after':
            probe.run(out)
        else:
            evaluate.run(out, mode == 'explain', False)
        results = out.read_text().splitlines()[202:]
        assert len(results) == 4 and {json.loads(r)['slug'] for r in results} == selected
        out.write_text('\n'.join(results)+'\n')
        for r in map(json.loads, results):
            print(mode, n, r['slug'][:2], r['lang'], r['answer'], r.get('text',''), flush=True)

# Compare constrained and unconstrained answers on the same prompts.
from urllib.request import Request, urlopen
for n in (1, 2):
    saved = {x['hash']: x for x in map(json.loads, (folder / f'responses{n}.jsonl').read_text().splitlines())}
    with (folder / f'plain{n}.jsonl').open('x') as out:
        for slug, lang, prompt, digest, target in evaluate.tasks():
            if slug not in selected:
                continue
            req = dict(model=probe.MODEL, prompt=prompt, stream=False, think=False,
                       options=dict(temperature=0, seed=93, num_ctx=2048, num_predict=12))
            request = Request('http://127.0.0.1:11434/api/generate', data=json.dumps(req).encode(),
                              headers={'Content-Type':'application/json'})
            with urlopen(request, timeout=120) as res:
                result = json.load(res)
            row = dict(saved[digest], answer=result['response'], stop=result['done_reason'])
            print(json.dumps(row,ensure_ascii=False), file=out)
            print('plain', n, slug[:2], lang, repr(row['answer']), row['stop'], flush=True)
