"""Diagnostic only: send the unchanged short-answer prompts to gemma4:31b instead of gemma4:latest.

The editorial instrument stays evaluate.py with probe.MODEL. This separates model capacity from
wording when only the Korean short answer disagrees. It does not decide C26.
Usage: python3 -B model31.py <label>   (writes <label>-1.jsonl and <label>-2.jsonl)
"""
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'transfer'))
import evaluate

selected = {'ml/anomaly-detection/04-reading-results.md', 'ingest/04-syslog-udp.md',
            'ingest/05-count-reconciliation.md'}
label = sys.argv[1]
with urlopen("http://127.0.0.1:11434/api/tags", timeout=10) as res:
    digest = next(m["digest"] for m in json.load(res)["models"] if m["name"] == evaluate.MODEL)
for n in (1, 2):
    with (Path.cwd() / f'{label}-{n}.jsonl').open('x') as out:
        for slug, lang, prompt, h, target in evaluate.tasks():
            if slug not in selected:
                continue
            req = dict(model=evaluate.MODEL, prompt=prompt, stream=False, think=False,
                       format={"type": "string", "enum": ["Y", "N", "U"]},
                       options=dict(temperature=0, seed=93, num_ctx=2048, num_predict=12))
            request = Request('http://127.0.0.1:11434/api/generate', data=json.dumps(req).encode(),
                              headers={'Content-Type': 'application/json'})
            with urlopen(request, timeout=300) as res:
                result = json.load(res)
            row = dict(slug=slug, lang=lang, hash=h, model=digest, expected=target,
                       answer=json.loads(result['response']), stop=result['done_reason'])
            print(json.dumps(row, ensure_ascii=False), file=out)
            print(n, slug, lang, target, row['answer'], flush=True)
