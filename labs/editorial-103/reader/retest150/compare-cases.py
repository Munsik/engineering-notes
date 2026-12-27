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
    'security/architecture/03-network-boundary.md': {
        'ko': '한 직원의 원장 직접 연결을 막았습니다. 이 직원이 보고서 서비스에 담당 지점과 다른 지점의 자료를 각각 요청했습니다. 어떤 응답을 기대하며, 다른 지점 요청을 거절한 뒤 그 지점의 자료가 도착하면 검사를 통과한 것인가요? 무엇을 대조할지 적으세요.',
        'en': 'An employee cannot connect to the ledger directly. The employee requests a report for the assigned branch and one for another branch through the reporting service. What should each request return? Does the test pass if the second request is denied but records from that branch arrive later? Which records would you compare?'
    },
    'security/architecture/04-outage-policy.md': {
        'ko': '승인 장애 중 같은 고객이 잔액 조회와 지급을 요청했습니다. 대체 증명은 오늘까지 유효하고 잔액 조회가 그 범위에 있습니다. 각 요청은 어떻게 처리하나요? 복구 후 지급 원장에서 이전 시도의 처리 완료가 확인되면 어떻게 하나요?',
        'en': 'During an approval outage the same customer requests a balance check and a payment. The fallback evidence is valid through today and covers the balance check. What should happen to each request? After recovery the ledger shows the previous payment attempt completed. What should happen next?'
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
