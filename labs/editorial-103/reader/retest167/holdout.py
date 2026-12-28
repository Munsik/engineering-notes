"""Repeat the same independent questions for the access control and audit notes in both languages."""
from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'transfer'))
import evaluate

if sys.argv[1:] != ['revision']:
    raise SystemExit('Use revision on the corrected note.')
slugs = ['access/02-dls-fls.md', 'access/03-audit-log.md']
src = root / 'transfer/holdout.jsonl'
lines = src.read_text().splitlines()
kept = [line for line in lines if json.loads(line)['slug'] not in slugs]
assert len(kept) == 30 and len(lines) == 42
for n in (1, 2):
    out = Path(sys.argv[1]) / f'holdout{n}.jsonl'
    with out.open('x') as stream:
        print(*kept, sep='\n', file=stream)
    evaluate.run(out, True, True)
    result = out.read_text().splitlines()[len(kept):]
    assert [json.loads(line)['slug'] for line in result] == [s for s in slugs for _ in range(6)]
    out.write_text('\n'.join(result)+'\n')
    print(sys.argv[1], n, [json.loads(line)['answer'] for line in result], flush=True)
