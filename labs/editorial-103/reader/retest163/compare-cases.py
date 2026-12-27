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
    "security/agents/05-trace-outcomes.md": {
        "ko": "승인액 100인 요청 세 건입니다. A는 원장에 90 한 건, B는 100 한 건과 대기 중인 같은 요청 한 건이 보이고, C는 은행 입금을 확인할 수 없습니다. 각 건에서 확인 안내나 재시도 전에 무엇을 확인해야 하나요?",
        "en": "Three refunds were approved for 100 each. A has one posting for 90. B has one for 100 and another attempt pending. For C you cannot verify the bank credit. What should you check before issuing a confirmation or retrying each request?"
    },
    "security/agents/06-agent-stop.md": {
        "ko": "에이전트가 멈추고 대기열은 비었습니다. A는 작업자가 요청을 가져가 아직 처리 중이고, B는 처리가 끝났지만 외부 결과가 없습니다. 이미 종결한 C에서는 예약 시각 뒤 발송이 확인됐습니다. 각각 어떻게 대응하나요?",
        "en": "The agent has stopped and the queue is empty. In A a worker is still processing a job. In B work ended but no external result is available. In C a late send is discovered after closure. What do you do for each case?"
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
