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
    "access/01-roles-and-spaces.md": {
        "ko": "부서 이동 후 A에서는 이전 대시보드가 사라졌지만 예전 팀의 문서가 보입니다. B에서는 양쪽 팀의 문서가 모두 보이지 않습니다. 각각 무엇을 확인하고 이관을 언제 끝낼 수 있을까요?",
        "en": "After a transfer, the old dashboard is gone but the former team's document is visible in A. Neither team's document is visible in B. What should you check in each case, and when can you sign off?"
    },
    "access/04-api-keys.md": {
        "ko": "A는 정기 교체 중이고 새 키로 한 번 수동 조회한 상태입니다. B는 유출이 의심되지만 다음 예약 실행은 내일입니다. 각각 어떤 순서로 대응하고 무엇으로 판단하겠습니까?",
        "en": "In A, a manual search succeeded once during routine key rotation. In B, exposure is suspected and the next scheduled job is tomorrow. What should happen first in each case and what evidence would guide the decision?"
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
