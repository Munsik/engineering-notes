"""Additional diagnostic after editing. Never include the expected actions in the prompt."""
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from hashlib import sha256

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
import probe


questions = {
    "access/05-security-review.md": {
        "ko": "A는 로그인 이력만 제출했고 B는 외부 AI에 보낸 필드 목록만 제출했습니다. 두 경우에 어떤 결정을 내리고, 누구에게 어떤 증거를 요청할까요?",
        "en": "A provided only the sign-in record. B provided only a list of fields sent to an external AI service. What would you decide in each case, and what evidence would you request from whom?"
    },
    "change/05-kibana-objects.md": {
        "ko": "당직자에게 경보를 보내야 합니다. A는 가져오기에 성공했고 B는 액션이 성공했지만 수신 기록은 없습니다. 각각 무엇을 확인하고 어떤 조건에서 이관을 마칠까요?",
        "en": "The on-call engineer must receive an alert. In A, import succeeded. In B, the action succeeded but there is no receipt. What would you check in each case, and when could you close the migration?"
    }
}

model = 'gemma4:31b'
with urlopen('http://127.0.0.1:11434/api/tags', timeout=10) as res:
    digest = next(m['digest'] for m in json.load(res)['models'] if m['name'] == model)
for run in (1, 2):
    with (here / f'revision/cases-{run}.jsonl').open('x') as file:
        for item, original in probe.tasks():
            slug = item['slug']
            if slug not in questions:
                continue
            lang = item['lang']
            passage = original[len(probe.PROMPTS[lang])+2:].rsplit('\n\n', 1)[0]
            head = '아래 글만 근거로 답하세요.' if lang == 'ko' else 'Use only this passage.'
            prompt = head + '\n\n' + passage + '\n\n' + questions[slug][lang]
            body = dict(model=model, options=dict(probe.OPTIONS, num_predict=480), think=False, stream=False, prompt=prompt)
            req = Request('http://127.0.0.1:11434/api/generate', data=json.dumps(body).encode(), headers={'Content-Type':'application/json'})
            with urlopen(req, timeout=240) as res:
                result = json.load(res)
            row = dict(slug=slug, lang=lang, prompt_sha256=sha256(prompt.encode()).hexdigest(),
                       model_digest=digest, answer=result['response'].strip(), stop=result['done_reason'])
            assert row['answer']
            print(json.dumps(row,ensure_ascii=False), file=file, flush=True)
            print(run, lang, row['answer'], flush=True)
