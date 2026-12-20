"""Validate stored stimuli and raw model completions without invoking a model."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import probe

BASE = "96f74870e018d9a5658c70aa3fb4a738cc7e42ce"

def check(name, tasks):
    rows = [json.loads(s) for s in (probe.HERE / (name+'.jsonl')).read_text().splitlines()]
    if len(set((r['slug'], r['lang']) for r in rows)) != len(rows):
        raise ValueError('duplicate response')
    for (task, _), row in zip(tasks, rows, strict=True):
        if any(row[key] != val for key,val in task.items()) or not row['answer'].strip():
            raise ValueError((name, task))
    digests = {r['model_digest'] for r in rows}
    if len(digests) != 1:
        raise ValueError(digests)
    print(name, len(rows), Counter(r['stop'] for r in rows), next(iter(digests))[:12])
    return rows

def verify():
    tasks = list(probe.tasks())
    expected = {(p.relative_to(probe.ROOT/'src/content/docs').as_posix(), l)
                for p in (probe.ROOT/'src/content/docs').rglob('[0-9][0-9]-*.md')
                if p.relative_to(probe.ROOT/'src/content/docs').parts[0] != 'en' for l in ('ko', 'en')}
    if {(t['slug'],t['lang']) for t,p in tasks} != expected or len(tasks) != 206:
        raise ValueError('question coverage changed')
    after = check('after', tasks)
    challenge = check('challenge',[item for i,item in enumerate(tasks) if i//2 in probe.CHALLENGE])
    with TemporaryDirectory() as d:
        base = Path(d)
        paths = [Path('src/content/docs')/('en' if t['lang']=='en' else '')/t['slug'] for t,p in tasks]
        objects = ''.join(f'{BASE}:{p}\n' for p in paths)
        out = subprocess.run(['git','cat-file','--batch'],cwd=probe.ROOT,input=objects.encode(),
                             capture_output=True,check=True).stdout
        for p in paths:
            header, out = out.split(b'\n',1)
            n = int(header.split()[2])
            (base/p).parent.mkdir(exist_ok=True,parents=True)
            (base/p).write_bytes(out[:n])
            out = out[n+1:]
        before = check('before',list(probe.tasks(base)))
    if before[0]['model_digest'] != after[0]['model_digest'] or challenge[0]['model_digest'] == after[0]['model_digest']:
        raise ValueError('weights changed')
    changed = [(a,b) for a,b in zip(before,after,strict=True) if a['prompt_sha256'] != b['prompt_sha256']]
    print('New prompts:',len(changed),'across',len({a['slug'] for a,b in changed}),'pairs.')
    print('Unchanged prompts reuse the original response. No comprehension score is inferred.')

if __name__ == '__main__':
    verify()
