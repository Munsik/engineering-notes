"""Ask for counts without a forced final letter at b0e7f84.

Run without arguments to verify existing answers and prompt hashes offline.
Use --collect only in an empty output directory with the local model available.
The earlier questions and results in section-questions.tsv stay intact.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REVISION = 'b0e7f84a54b6690db47b8cf71d07d500c935ad29'
MODEL = 'gemma4:31b'
OPTIONS = {'temperature': 0, 'seed': 93, 'num_ctx': 4096, 'num_predict': 300}
SECTIONS = {
    'search-burst': ('operations/05-slow-cluster.md', '대기열이 비었던 두 시점 사이의 검색 거부', 'Rejections between two empty queue samples'),
}


def inputs():
    slug, ko, en = SECTIONS['search-burst']
    for lang, prefix, heading, question in [
        ('ko', '', ko, '출처가 무엇인지 밝히고 첫 순차 구간, 동시 구간, 마지막 순차 구간, 고객 운영 환경에서 거부된 요청 건수를 각각 설명하세요. 발췌문만 사용하세요.'),
        ('en', 'en/', en, 'Using only this excerpt, describe the source of the data and the number of rejected requests in the first serial batch, the parallel batch, the final serial batch and customer production.'),
    ]:
        doc = subprocess.check_output(
            ['git', 'show', f'{REVISION}:src/content/docs/{prefix}{slug}'], cwd=ROOT
        ).decode()
        marker = '\n### ' + heading + '\n'
        assert doc.count(marker) == 1
        part = doc.split(marker, 1)[1].split('\n## ', 1)[0]
        assert '](#key-takeaway)' in part
        result = part.split('](#key-takeaway)', 1)[0].strip()
        result = re.sub(r'\n\n\[(핵심 판단|Key takeaway)$', '', result)
        passage = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', result).replace('**', '')
        prompt = passage + '\n\n' + question
        yield slug, lang, prompt, hashlib.sha256(prompt.encode()).hexdigest(), '0/6/0, customer unknown'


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
    assert len(tasks) == len({t[3] for t in tasks}) == 2
    model = json.loads((HERE / 'revision/open31-1.jsonl').read_text().splitlines()[0])['model_digest']
    paths = [HERE / f'counts-{n}.ndjson' for n in (1, 2)]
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
            print(path.name, slug, lang, expected, row['answer'])
    print('identical passes', paths[0].read_bytes() == paths[1].read_bytes())


if __name__ == '__main__':
    main()
