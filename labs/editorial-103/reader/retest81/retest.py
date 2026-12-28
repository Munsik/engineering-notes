"""Use the existing probe and transfer settings. Keep both passes and every answer."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'transfer'))
import evaluate
import probe

selected = {'ml/anomaly-detection/07-scenarios.md', 'search/01-query-languages.md'}
if sys.argv[1:] not in (['original'], ['revision']):
    raise SystemExit('Use original at 247ee6c or revision with the revised text.')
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
