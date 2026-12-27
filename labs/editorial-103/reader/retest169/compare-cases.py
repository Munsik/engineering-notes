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
    "operations/01-daily-checks.md": {
        "ko": "A에서는 힙 사용률이 한 번 급등했지만 사용자 지연은 없습니다. B에서는 사용자 검색이 429로 실패하고 검색 풀 거부는 0건입니다. 두 경우에 당직자는 언제 대응하고 어떤 기록부터 확인해야 하나요?",
        "en": "In A, heap usage spiked once with no user delays. In B, users see searches fail with HTTP 429 while the search pool reports zero rejections. In each case, when should the on-call team act and which records should it check first?"
    },
    "operations/02-red-yellow.md": {
        "ko": "A에서는 복제본만 미할당입니다. B에서는 기본 샤드가 미할당인데 검색은 200을 반환했습니다. C에서는 복제본 수를 0으로 낮춰 녹색이 됐고 정비할 노드에 유일한 사본이 있습니다. 각각 읽기 결과를 어떻게 해석하고 정비 여부를 어떻게 결정할까요?",
        "en": "In A, only a replica is unassigned. In B, a primary is unassigned but a search returns HTTP 200. In C, setting replicas to zero turned the index green and its only copy is on the node due for maintenance. In each case, how should you interpret reads and decide whether to proceed?"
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
