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
ROOT = HERE.parents[3]
REVISION = '8f6c1c2467c863d05c95607eff3e5224692e16a1'
MODEL = 'gemma4:31b'
OPTIONS = {'temperature': 0, 'seed': 93, 'num_ctx': 4096, 'num_predict': 330}
QUESTIONS = [
    ('09-offline-diagnostics',
     '파일을 외부로 보낼 수 없고 진단 요청은 모두 성공했습니다. 어떤 기록으로 무엇을 확인하고 어떤 판단을 유보할까요?',
     'No files may leave the site. All diagnostic requests succeeded. Which records would you check, what would they tell you and what would you leave open?'),
    ('10-incident-runbook',
     'A에서는 조치 후 원래 검색을 안전하게 다시 실행할 수 있습니다. B에서는 같은 검색을 반복하면 서비스에 부담을 줍니다. 각각 무엇으로 복구를 확인할까요?',
     'In A, it is safe to repeat the original search after mitigation. In B, repeating it would strain the service. How would you check recovery in each case?'),
    ('10-incident-runbook',
     '장애 중 ① 조치를 지연시키지 않고 증거를 확보할 수 있을 때와 ② 기다릴수록 피해가 커질 때의 첫 행동은 각각 무엇인가요?',
     'During an incident, what do you do first if you can gather evidence without delaying recovery? What if waiting would increase the harm?'),
]


def inputs():
    for name, ko, en in QUESTIONS:
        slug = f'operations/{name}.md'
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
    model = json.loads((HERE / 'revision/open31-1.jsonl').read_text().splitlines()[0])['model_digest']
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
