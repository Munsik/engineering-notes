"""Diagnostic only. No result changes a review decision or the original reader files."""
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaluate

slugs = {'search/03-esql.md', 'ml/anomaly-detection/04-reading-results.md'}


def cases():
    for slug, lang, prompt, digest, expected in evaluate.tasks():
        if slug in slugs:
            assert expected == 'N' and hashlib.sha256(prompt.encode()).hexdigest() == digest
            for constrained in (True, False):
                req = dict(model=evaluate.probe.MODEL, prompt=prompt, stream=False, think=False,
                           options=dict(temperature=0, seed=93, num_ctx=2048, num_predict=12))
                if constrained:
                    req['format'] = {'type':'string','enum':['Y','N','U']}
                yield slug, lang, digest, constrained, req


def main():
    if not __debug__:
        raise ValueError('Enable assertions')
    saved = {r['hash']: r for r in map(json.loads,(HERE/'responses.jsonl').read_text().splitlines())}
    for n in (1,2):
        path = HERE/f'format40-{n}.jsonl'
        if sys.argv[1:] == ['--capture']:
            with urlopen('http://127.0.0.1:11434/api/tags',timeout=10) as res:
                model = next(m['digest'] for m in json.load(res)['models'] if m['name']==evaluate.probe.MODEL)
            with path.open('x') as out:
                for slug, lang, digest, constrained, req in cases():
                    assert model == saved[digest]['model']
                    request = Request('http://127.0.0.1:11434/api/generate',data=json.dumps(req).encode(),
                                      headers={'Content-Type':'application/json'})
                    with urlopen(request,timeout=120) as res:
                        data = json.load(res)
                    print(json.dumps(dict(slug=slug,lang=lang,hash=digest,model=model,enum=constrained,
                                          response=data['response'],stop=data['done_reason']),ensure_ascii=False),
                          file=out,flush=True)
        for row, (slug,lang,digest,enum,_) in zip(map(json.loads,path.read_text().splitlines()),cases(),strict=True):
            assert [row[k] for k in ('slug','lang','hash','enum','model')]==[slug,lang,digest,enum,saved[digest]['model']]
            print(n,slug,lang,enum,repr(row['response']),row['stop'])


if __name__=='__main__':
    main()
