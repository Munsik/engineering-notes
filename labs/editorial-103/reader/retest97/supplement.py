"""Retest only these articles where they belong to a second sample."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root / 'transfer'))
import evaluate
import probe

selected = {'ml/anomaly-detection/06-operations.md', 'search/07-context-assembly.md'}
for mode, file in [('challenge', root/'challenge.jsonl'), ('holdout', root/'transfer/holdout.jsonl')]:
    lines = file.read_text().splitlines()
    kept = [line for line in lines if json.loads(line)['slug'] not in selected]
    for n in [1, 2]:
        out = Path('revision') / f'{mode}{n}.jsonl'
        with out.open('x') as stream:
            print(*kept, sep='\n', file=stream)
        if mode == 'challenge':
            probe.run(out, True)
        else:
            evaluate.run(out, True, True)
        result = out.read_text().splitlines()[len(kept):]
        assert len(result) == len(lines)-len(kept)
        assert all(json.loads(line)['slug'] in selected for line in result)
        out.write_text('\n'.join(result)+'\n')
        print(mode, n, [json.loads(line)['answer'] for line in result], flush=True)
