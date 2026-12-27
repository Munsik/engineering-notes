"""New diagnostic question after editing. Keep the three named cases together, without answer options."""
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from hashlib import sha256

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
import probe

slug = 'security/assurance/05-exception-expiry.md'
tasks = {
    'ko': '다음 문단만 읽고, 오늘 반출할 때 A, B, C 각각 어떤 승인 절차를 밟을지 사유와 함께 한 문장씩 적으세요. 근거가 부족한 경우에는 필요한 기록을 밝히세요.',
    'en': 'Use only this passage. For each of A, B and C, state how to handle approval for today’s export and why. Use one sentence per case. If evidence is missing, identify the record needed.'
}
model = 'gemma4:31b'
with urlopen('http://127.0.0.1:11434/api/tags', timeout=10) as res:
    digest = next(m['digest'] for m in json.load(res)['models'] if m['name'] == model)
for run in (1, 2):
    with (here / f'revision/cases-{run}.jsonl').open('x') as file:
        for item, original in probe.tasks():
            if item['slug'] != slug:
                continue
            lang = item['lang']
            passage = original[len(probe.PROMPTS[lang])+2:].rsplit('\n\n', 1)[0]
            prompt = tasks[lang] + '\n\n' + passage
            body = dict(model=model, options=dict(probe.OPTIONS, num_predict=280), think=False, stream=False, prompt=prompt)
            req = Request('http://127.0.0.1:11434/api/generate', data=json.dumps(body).encode(), headers={'Content-Type':'application/json'})
            with urlopen(req, timeout=240) as res:
                result = json.load(res)
            row = dict(slug=slug, lang=lang, prompt_sha256=sha256(prompt.encode()).hexdigest(),
                       model_digest=digest, answer=result['response'].strip(), stop=result['done_reason'])
            assert row['answer']
            print(json.dumps(row,ensure_ascii=False), file=file, flush=True)
            print(run, lang, row['answer'], flush=True)
