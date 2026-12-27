"""Read counts and space checks together. Keep the earlier yes/no prompts unchanged.

Use no arguments to check the archived prompts, model digest and answers offline.
The optional --collect mode needs the local reading model and unused output paths.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
REVISION = '301c4436de063762692f8d2a34af034cba130f49'
MODEL = 'gemma4:31b'
OPTIONS = {'temperature': 0, 'seed': 93, 'num_ctx': 4096, 'num_predict': 330}
QUESTIONS = [
    ('01-roles-and-spaces',
     '표에서 두 키가 각각 반환한 문서 수와 필드 수 합계를 읽으세요. 공간 검사 결과로 문서 수까지 알 수 있을까요?',
     'From the table, report the document count and total field count for each key. Can the space checks alone tell you the document count?'),
]


def inputs():
    for name, ko, en in QUESTIONS:
        slug = f'access/{name}.md'
        for lang, prefix, question in [('ko', '', ko), ('en', 'en/', en)]:
            doc = subprocess.check_output(
                ['git', 'show', f'{REVISION}:src/content/docs/{prefix}{slug}'], cwd=ROOT
            ).decode()
            heading = 'Combining roles on the same index' if prefix else '한 인덱스에 적용되는 두 역할'
            marker = '\n## ' + heading + '\n'
            assert doc.count(marker) == 1
            section = doc.split(marker, 1)[1].split('](#key-takeaway)', 1)[0].strip()
            result = re.sub(r'\n\n\[(핵심 판단|Key takeaway)$', '', section)
            passage = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', result).replace('**', '')
            head = '아래 글만 근거로 답하세요.' if lang == 'ko' else 'Use only this passage.'
            prompt = '\n\n'.join((head, passage, question))
            yield slug, lang, prompt, hashlib.sha256(prompt.encode()).hexdigest(), question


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
    model = json.loads((HERE.parent / 'second/open31-1.jsonl').read_text().splitlines()[0])['model_digest']
    paths = [HERE / f'counts-{n}.ndjson' for n in (1, 2)]
    if sys.argv[1:]:
        if any(p.exists() for p in paths):
            raise SystemExit('Results already exist.')
        for p in paths:
            collect(p, tasks)
    for path in paths:
        rows = map(json.loads, path.read_text().splitlines())
        for (slug, lang, _, key, question), row in zip(tasks, rows, strict=True):
            assert (row['slug'], row['lang'], row['prompt_sha256']) == (slug, lang, key)
            assert row['answer'] and row['model_digest'] == model and row['stop'] == 'stop'
            print(path.name, slug, lang, question, row['answer'])
    print('identical passes', paths[0].read_bytes() == paths[1].read_bytes())


if __name__ == '__main__':
    main()
