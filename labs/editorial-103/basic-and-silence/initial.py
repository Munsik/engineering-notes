"""Check prompt identity or capture two serial local runs. No automatic grading."""
import hashlib
import json
import sys
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

here = Path(__file__).resolve().parent
docs = here.parents[2] / 'src/content/docs'
model = 'gemma4:latest'
cases = [
    ('data/03-storage-footprint.md',
     'Basic 시험에서 route가 같으면 service 객체를 읽는 앱도 안전한가요? 문제가 될 설정과 GET 결과를 알려 주세요.',
     'Does matching route make the switch safe for an app that reads the service object? Name the setting and the GET result in the Basic test.'),
    ('ingest/06-flow-dashboard.md',
     '15분 기준으로 처음에 표시할 지점은 어디인가요? A의 새 기록 이후 C까지 정상이라고 보고해도 될까요?',
     'Which branch should appear initially at the 15-minute threshold? After the new receipt for A, can we mark C healthy too?')
]


def fetch(route, req=None):
    data = json.dumps(req).encode() if req else None
    with urlopen(Request('http://127.0.0.1:11434/api/' + route, data,
                         {'Content-Type': 'application/json'}), timeout=150) as response:
        return json.load(response)


def prompts():
    for slug, ko, en in cases:
        for lang, question in [('ko', ko), ('en', en)]:
            rel = (docs / ("en" if lang == "en" else "") / slug).relative_to(here.parents[2])
            text = subprocess.check_output(["git", "show", "e2d45d5294b8f4b1065e63f9b5e68e027f574b3c:" + str(rel)], cwd=here).decode()
            start = next(i for i, line in enumerate(text.splitlines()) if 'basic-and-silence' in line)
            excerpt = '\n'.join(text.splitlines()[start:start + 3])
            instruction = '발췌만 근거로 세 문장 이내로 답하세요.' if lang == 'ko' else 'Use only the excerpt. Answer in at most three sentences.'
            prompt = '\n\n'.join([instruction, excerpt, question])
            yield slug, lang, prompt, hashlib.sha256(prompt.encode()).hexdigest()


if __name__ == '__main__':
    for repeat in (1, 2):
        file = here / f'initial{repeat}.jsonl'
        if sys.argv[1:] == ['--capture']:
            digest = next(m['digest'] for m in fetch('tags')['models'] if m['name'] == model)
            with file.open('x') as out:
                for slug, lang, prompt, h in prompts():
                    answer = fetch('generate', dict(model=model, prompt=prompt, stream=False, think=False,
                                   options=dict(temperature=0, seed=37, num_predict=190, num_ctx=4096)))
                    print(json.dumps(dict(slug=slug, lang=lang, prompt_sha256=h, model=digest,
                          answer=answer['response'], stop=answer['done_reason']), ensure_ascii=False), file=out, flush=True)
        for (slug, lang, _, h), row in zip(prompts(), map(json.loads, file.read_text().splitlines()), strict=True):
            if (slug, lang, h) != (row['slug'], row['lang'], row['prompt_sha256']):
                raise ValueError(slug)
            print(repeat, lang, row['stop'], row['answer'])
