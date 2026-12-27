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
    "security/agents/03-approval-drift.md": {
        "ko": "세 건 모두 승인 번호가 있습니다. A는 승인한 단건 도구가 일괄 발송 도구로 바뀌었고 수신자는 한 명입니다. B는 내용이 같지만 발송 권한이 회수됐습니다. C는 내용이 같지만 지금 권한을 조회할 수 없습니다. 각각 무엇을 해야 하나요?",
        "en": "Three requests have approval IDs. A switched from the approved single-send tool to a bulk tool with one recipient. B is unchanged but the sender lost permission. C is unchanged but you cannot check current permission. What should happen in each case?"
    },
    "security/agents/04-delegation-chain.md": {
        "ko": "최초 요청과 마지막 위임은 문서 x를 허용합니다. A는 중간 위임에서 x를 제외했습니다. B는 중간 기록을 읽지 못하고 다른 문제는 없습니다. C도 중간 기록을 읽지 못하는데 실행 권한이 없음을 확인했습니다. 지금 각 요청을 어떻게 처리하나요?",
        "en": "Both the original request and the final grant allow document x. A has an intermediate grant excluding x. In B the middle record is missing and no other problem is known. In C the record is also missing but the worker has no permission. How should each request be handled?"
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
