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
    "security/architecture/05-intervene.md": {
        "ko": "담당자가 지급 중단을 요청했습니다. 원장에는 그 직후 송금이 완료됐고 회수 검토 표시만 남아 있습니다. 이 건을 차단 실적으로 보고할 수 있나요? 무엇을 확인할까요?",
        "en": "A stop was requested. The ledger shows that payment settled immediately afterwards and only a recovery review marker was recorded. Should this count as a block? What should you verify?"
    },
    "security/architecture/06-restore-test.md": {
        "ko": "다시 접속해 보니 시험용 원장에 시험 거래와 잔액 75가 남았습니다. 다른 복원 파일은 잔액 80이고 거래 금액도 맞지만 명세의 2번이 9번으로 바뀌었습니다. 어느 파일로 쓰기 재개 승인을 요청할 수 있나요? 근거를 설명하세요.",
        "en": "A new connection shows the test entry and a balance of 75 on the test ledger. Another restored file has a balance of 80 and matching amounts, but entry 2 in the statement now has ID 9. Which file is eligible for approval to resume writes? Why?"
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
