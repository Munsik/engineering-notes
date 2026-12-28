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
    ('ingest/05-count-reconciliation.md',
     '마감이 됐는데 송신 성공 목록 일부가 사라졌습니다. 수집률과 복구 목록을 확정할까요? 늦게 온 건은요?',
     'Part of the sender’s success list is missing at cutoff. Can we finalize the delivery rate and recovery list? How do we handle late arrivals?'),
    ('data/06-mappings-and-fields.md',
     '고객 번호가 필드 이름에 들어갑니다. 어떤 형태로 바꿀까요? 이전 문서에서 필수 값 하나를 찾지 못하면 어떻게 할까요?',
     'Customer numbers appear in field names. How should the input change? What if one required value is missing from searches of older documents?')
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
