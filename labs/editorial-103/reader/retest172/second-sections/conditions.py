"""Read two takeaways with explicit conditions. Keep the earlier yes/no prompts unchanged.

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
     '이전 팀 문서는 안 보이고 새 팀 문서가 보입니다. A는 필요한 필드 중 하나가 빠졌고 B는 검색 응답이 일부만 도착했습니다. 각 경우에 이관을 마쳐도 될까요? 이유를 적으세요.',
     'The former team’s document is hidden and the new one is visible. In A, a required field is missing. In B, the search returned partial results. Can you close either transfer? Why?'),
    ('04-api-keys',
     '정기 교체입니다. 새 키로 모든 작업이 한 주기를 마쳤고 결과도 맞습니다. 다음 조치와 인계를 끝내기 전에 확인할 두 가지를 알려 주세요.',
     'During routine rotation every job has completed one cycle using the new key and the output is correct. What comes next and which two checks remain before handover?'),
    ('04-api-keys',
     '정기 교체 뒤 안전한 읽기에서 A는 두 키 모두 성공하고 B는 둘 다 거절됩니다. 각각 인계를 마쳐도 될까요? 이유를 적으세요.',
     'After routine rotation, a safe read succeeds with both keys in A. Both keys are rejected in B. Can either handover be closed? Explain each decision.'),
]


def inputs():
    for name, ko, en in QUESTIONS:
        slug = f'access/{name}.md'
        for lang, prefix, question in [('ko', '', ko), ('en', 'en/', en)]:
            doc = subprocess.check_output(
                ['git', 'show', f'{REVISION}:src/content/docs/{prefix}{slug}'], cwd=ROOT
            ).decode()
            assert doc.count('<aside id="key-takeaway"') == 1
            section = doc.split('<aside id="key-takeaway"', 1)[1].split('</aside>', 1)[0]
            passage = section.split('</p>', 1)[1].strip().replace('**', '')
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
    assert len(tasks) == len({t[3] for t in tasks}) == 6
    model = json.loads((HERE.parent / 'second/open31-1.jsonl').read_text().splitlines()[0])['model_digest']
    paths = [HERE / f'conditions-{n}.ndjson' for n in (1, 2)]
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
