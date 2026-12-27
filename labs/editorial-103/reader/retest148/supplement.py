"""Repeat the same independent questions for the quarterly audit note in both languages."""
from pathlib import Path
import json
import sys

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'transfer'))
import evaluate

if sys.argv[1:] not in (['first'], ['revision']):
    raise SystemExit('Run once before and once after editing.')
slug = 'security/assurance/06-quarter-evidence.md'
src = root / 'transfer/holdout.jsonl'
lines = src.read_text().splitlines()
kept = [line for line in lines if json.loads(line)['slug'] != slug]
assert len(kept) == 36 and len(lines) == 42
for n in (1, 2):
    out = Path(sys.argv[1]) / f'holdout{n}.jsonl'
    with out.open('x') as stream:
        print(*kept, sep='\n', file=stream)
    evaluate.run(out, True, True)
    result = out.read_text().splitlines()[len(kept):]
    assert len(result) == 6 and all(json.loads(line)['slug'] == slug for line in result)
    out.write_text('\n'.join(result)+'\n')
    print(sys.argv[1], n, [json.loads(line)['answer'] for line in result], flush=True)
