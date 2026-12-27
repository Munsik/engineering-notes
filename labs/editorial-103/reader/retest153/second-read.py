"""Supplement the original reading test with the same open questions on the larger local model.
Run from this directory. Each independent pass keeps the settings and prompt hashes of probe.py.
"""
from pathlib import Path
import json
import sys
from urllib.request import Request, urlopen

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
import probe

first = [json.loads(x) for x in (here / 'revision/after1.jsonl').read_text().splitlines()]
prompts = {m['prompt_sha256']: (m, p) for m, p in probe.tasks()}
model = 'gemma4:31b'
with urlopen('http://127.0.0.1:11434/api/tags', timeout=10) as res:
    digest = next(m['digest'] for m in json.load(res)['models'] if m['name'] == model)
for n in (1, 2):
    with (here / f'revision/open31-{n}.jsonl').open('x') as out:
        for original in first:
            item, prompt = prompts[original['prompt_sha256']]
            assert (item['slug'], item['lang']) == (original['slug'], original['lang'])
            body = dict(model=model, options=probe.OPTIONS, think=False, stream=False, prompt=prompt)
            req = Request('http://127.0.0.1:11434/api/generate', data=json.dumps(body).encode(),
                          headers={'Content-Type': 'application/json'})
            with urlopen(req, timeout=300) as res:
                result = json.load(res)
            response = result['response'].strip()
            if not response:
                raise ValueError(item)
            print(json.dumps(dict(item, model_digest=digest, answer=response, stop=result['done_reason']),
                             ensure_ascii=False), file=out, flush=True)
            print(n, item['lang'], response, flush=True)
