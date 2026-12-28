"""Check the archived section questions against revised passages at 9f3fe79.

Run without arguments to verify existing answers and prompt hashes offline.
Use --collect only in an empty output directory with the local model available.
The earlier questions and results in section-questions.tsv stay intact.
"""
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
REVISION = '9f3fe79500deca82a675f81f2e87fac6af75517e'
MODEL = 'gemma4:31b'
OPTIONS = {'temperature': 0, 'seed': 93, 'num_ctx': 4096, 'num_predict': 140}
SECTIONS = {
    'http-success': ('operations/09-offline-diagnostics.md', 'HTTP 성공률이 더 높은데 replica가 없는 경우', 'A higher HTTP success rate with a missing replica'),
    'search-ids': ('operations/10-incident-runbook.md', '녹색으로 돌아온 뒤에도 문서가 한 건인 이유', 'Why only one document appeared after health returned to green'),
}


def inputs():
    with (ROOT / 'planning/reviews/evidence-103/section-questions.tsv').open() as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            if row['section'] not in SECTIONS:
                continue
            slug, ko, en = SECTIONS[row['section']]
            lang = row['language']
            prefix, heading = ('en/', en) if lang == 'en' else ('', ko)
            doc = subprocess.check_output(
                ['git', 'show', f'{REVISION}:src/content/docs/{prefix}{slug}'], cwd=ROOT
            ).decode()
            level = '## ' if row['section'] == 'http-success' else '### '
            marker = '\n' + level + heading + '\n'
            assert doc.count(marker) == 1
            part = doc.split(marker, 1)[1].split('\n## ', 1)[0]
            assert '](#key-takeaway)' in part
            result = part.split('](#key-takeaway)', 1)[0].strip()
            result = re.sub(r'\n\n\[(핵심 판단|Key takeaway)$', '', result)
            passage = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', result).replace('**', '')
            prompt = '\n\n'.join([row['instruction'], passage, row['question']])
            yield slug, lang, prompt, hashlib.sha256(prompt.encode()).hexdigest(), row['expected']


def collect(path, tasks):
    with urlopen('http://127.0.0.1:11434/api/tags', timeout=10) as res:
        digest = next(m['digest'] for m in json.load(res)['models'] if m['name'] == MODEL)
    with path.open('x') as out:
        for slug, lang, prompt, key, _ in tasks:
            body = dict(model=MODEL, options=OPTIONS, prompt=prompt, think=False, stream=False)
            request = Request('http://127.0.0.1:11434/api/generate', data=json.dumps(body).encode(),
                              headers={'Content-Type': 'application/json'})
            with urlopen(request, timeout=150) as res:
                result = json.load(res)
            row = dict(slug=slug, lang=lang, prompt_sha256=key, model_digest=digest,
                       answer=result['response'].strip(), stop=result['done_reason'])
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)


def main():
    if sys.argv[1:] not in ([], ['--collect']):
        raise SystemExit('Use no arguments to verify or --collect for fresh responses.')
    tasks = list(inputs())
    assert len(tasks) == len({t[3] for t in tasks}) == 12
    model = json.loads((HERE.parent / 'intermediate/open31-1.jsonl').read_text().splitlines()[0])['model_digest']
    paths = [HERE / f'passages-{n}.ndjson' for n in (1, 2)]
    if sys.argv[1:]:
        if any(p.exists() for p in paths):
            raise SystemExit('Results already exist.')
        for p in paths:
            collect(p, tasks)
    for path in paths:
        rows = map(json.loads, path.read_text().splitlines())
        for (slug, lang, _, key, expected), row in zip(tasks, rows, strict=True):
            assert (row['slug'], row['lang'], row['prompt_sha256']) == (slug, lang, key)
            assert row['answer'] and row['model_digest'] == model and row['stop'] == 'stop'
            print(path.name, slug, lang, expected, row['answer'].splitlines()[-1].strip(' .-*[]()`'))
    print('identical passes', paths[0].read_bytes() == paths[1].read_bytes())


if __name__ == '__main__':
    main()
