"""Check prompt identity or capture two serial local runs. No automatic grading."""
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

here = Path(__file__).resolve().parent
docs = here.parents[2] / 'src/content/docs'
model = 'gemma4:latest'
cases = [
    ('ingest/04-syslog-udp.md',
     '송신 기록이 없고 입력 드롭은 0입니다. 유실률을 어떻게 보고하며 어떤 조건에서 버퍼를 바꾸나요?',
     'Sender records are missing and the input reports zero drops. What loss rate do you report and when would you change the buffer?'),
    ('ml/anomaly-detection/01-job-design.md',
     '합계가 그대로인데 한 고객의 급증을 조사합니다. 어떤 기록을 비교하나요? 동료 중 유독 많이 쓴 사람을 찾을 때는요?',
     'Total usage is flat. Which records tell you whether one customer had a spike? What changes if you want to find an outlier among peers?')
]


def fetch(route, req=None):
    data = json.dumps(req).encode() if req else None
    with urlopen(Request('http://127.0.0.1:11434/api/' + route, data,
                         {'Content-Type': 'application/json'}), timeout=150) as response:
        return json.load(response)


def prompts():
    for slug, ko, en in cases:
        for lang, question in [('ko', ko), ('en', en)]:
            text = (docs / ('en' if lang == 'en' else '') / slug).read_text()
            excerpt = text.split('id="key-takeaway"', 1)[1].split('</p>', 1)[1].split('</aside>', 1)[0].strip()
            instruction = '발췌만 근거로 세 문장 이내로 답하세요.' if lang == 'ko' else 'Use only the excerpt. Answer in at most three sentences.'
            prompt = '\n\n'.join([instruction, excerpt, question])
            yield slug, lang, prompt, hashlib.sha256(prompt.encode()).hexdigest()


if __name__ == '__main__':
    for repeat in (1, 2):
        file = here / f'reading{repeat}.jsonl'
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
