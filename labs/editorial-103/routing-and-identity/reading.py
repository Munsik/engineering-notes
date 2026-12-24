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
    ('data/04-shards-and-bulk.md',
     '기본 샤드 수를 늘렸습니다. 쓰기 분산을 어떻게 확인하고 결과에 따라 무엇을 살필까요?',
     'After adding primaries, how would you verify write distribution and decide what to investigate next?'),
    ('change/10-data-migration.md',
     '건수는 같은데 매출이 다릅니다. 누가 무엇을 대조하고 언제 전환을 다시 검토하나요?',
     'Counts match but revenue differs. Who checks which records and when should the team reconsider cutover?'),
    ('data/04-shards-and-bulk.md',
     '409면 routing이 맞나요? 최초 값으로 한 건을 찾으면 끝인가요?',
     'Does a 409 establish correct routing? Is one hit with the original routing value enough?'),
    ('change/10-data-migration.md',
     '양쪽 모두 두 건에 합계 50입니다. 거래가 같은가요? 네 건을 보존한 방법은 무엇인가요?',
     'Both destinations have two transactions totaling 50. Are they the same transactions? How did the test preserve all four?')
]


def fetch(route, req=None):
    data = json.dumps(req).encode() if req else None
    with urlopen(Request('http://127.0.0.1:11434/api/' + route, data,
                         {'Content-Type': 'application/json'}), timeout=150) as response:
        return json.load(response)


def prompts():
    for i, (slug, ko, en) in enumerate(cases):
        for lang, question in [('ko', ko), ('en', en)]:
            text = (docs / ('en' if lang == 'en' else '') / slug).read_text()
            excerpt = text.split('id="key-takeaway"', 1)[1].split('</p>', 1)[1].split('</aside>', 1)[0].strip()
            if i >= 2:
                excerpt = next(line for line in text.splitlines() if '/labs/editorial-103/routing-and-identity)' in line)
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
