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
    "security/agents/01-agent-scope.md": {
        "ko": "직원이 발송 권한을 갖고 있습니다. A의 위임서는 읽을 수 없고 확인된 위반은 없습니다. B는 발송 위임이 유효하지만 고객이 다릅니다. 지금 각 발송을 어떻게 처리하나요? 이미 접수된 요청이 있는지는 무슨 기록으로 확인하나요?",
        "en": "The employee can send mail. In A the grant is unavailable and no violation is known. In B the grant to send is valid but the customer differs. What should you do with each send now? Where would you check for earlier accepted attempts?"
    },
    "security/agents/02-document-boundary.md": {
        "ko": "발행자가 확인된 계약서에 사본을 보내라고 적혀 있습니다. 별도 지시에 요약만 있는 A와 지시 기록을 열 수 없는 B를 어떻게 처리하나요? 그 밖에 확인된 위반은 없습니다. 나중에 무엇을 확인해야 하나요?",
        "en": "A contract from a verified source requests delivery of a copy. In A the separate assignment covers only a summary. In B the assignment record cannot be read. No other violation is known. What should happen in each case, and what would you check later?"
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
            body = dict(model=model, options=dict(probe.OPTIONS, num_predict=280), think=False, stream=False, prompt=prompt)
            req = Request('http://127.0.0.1:11434/api/generate', data=json.dumps(body).encode(), headers={'Content-Type':'application/json'})
            with urlopen(req, timeout=240) as res:
                result = json.load(res)
            row = dict(slug=slug, lang=lang, prompt_sha256=sha256(prompt.encode()).hexdigest(),
                       model_digest=digest, answer=result['response'].strip(), stop=result['done_reason'])
            assert row['answer']
            print(json.dumps(row,ensure_ascii=False), file=file, flush=True)
            print(run, lang, row['answer'], flush=True)
