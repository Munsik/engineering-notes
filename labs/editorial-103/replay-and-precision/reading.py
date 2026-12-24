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
    ('change/08-major-upgrade.md',
     '처음에 결제 3이 잘못 들어갔습니다. 취소 3에 409가 왔다면 전환해도 될까요? 시험에서 어떻게 바로잡았나요?',
     'Revision 3 first recorded paid by mistake. Is it safe to switch after the 409 on canceled at 3? How did the test correct it?'),
    ('data/07-time-series.md',
     '두 번째 시각의 25가 처음 빠진 이유는 무엇인가요? 생산자가 미리 시각을 밀리초로 잘랐다면 매핑 변경으로 복구할 수 있나요?',
     'Why was 25 missing at first? Could the mapping change recover it if the producer already truncated timestamps to milliseconds?')
]


def fetch(route, req=None):
    data = json.dumps(req).encode() if req else None
    with urlopen(Request('http://127.0.0.1:11434/api/' + route, data,
                         {'Content-Type': 'application/json'}), timeout=150) as response:
        return json.load(response)


def prompts():
    for slug, ko, en in cases:
        for lang, question in [('ko', ko), ('en', en)]:
            path = docs / ('en' if lang == 'en' else '') / slug
            text = (subprocess.check_output(['git', 'show', 'c519524d2335a4acff5601ab88604cfdf71f1c81:' + str(path.relative_to(docs.parents[2]))],
                    cwd=docs.parents[2]).decode() if '--before' in sys.argv else path.read_text())
            start = next(i for i, line in enumerate(text.splitlines()) if 'replay-and-precision' in line)
            excerpt = '\n'.join(text.splitlines()[start:start + 3])
            instruction = '발췌만 근거로 세 문장 이내로 답하세요.' if lang == 'ko' else 'Use only the excerpt. Answer in at most three sentences.'
            prompt = '\n\n'.join([instruction, excerpt, question])
            yield slug, lang, prompt, hashlib.sha256(prompt.encode()).hexdigest()


if __name__ == '__main__':
    for repeat in (1, 2):
        file = (here / 'before' if '--before' in sys.argv else here) / f'reading{repeat}.jsonl'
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
