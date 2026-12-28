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
    "change/04-data-definitions.md": {
        "ko": "A는 변환값이 같은데 이전 세대에서만 저장에 실패했고 B는 두 세대 모두 실패했습니다. C는 지금 저장되지만 지난달과 이번 달을 합친 평균이 나오지 않습니다. 각 경우에 무엇부터 확인하고 배포 재개 여부를 어떻게 판단하나요?",
        "en": "In A, identical output fails only on the older generation. In B both generations reject it. In C writes now succeed but the combined average for last month and this month is missing. What would you check first and when would you resume the rollout in each case?"
    },
    "operations/08-recoverability.md": {
        "ko": "현재 주문은 B와 C, 복원본은 A와 B입니다. A 삭제가 실수인 경우와 승인된 경우, 원인을 알 수 없는 경우에 각각 어떤 작업을 진행하거나 보류하나요? 재시작한 노드가 돌아왔지만 사본이 하나만 활성 상태라면 다음 노드를 내려도 될까요?",
        "en": "The live index holds B and C. The restored index holds A and B. What should proceed or wait if A was deleted by mistake, deliberately with approval, or for an unknown reason? Can the next node be stopped if a restarted node has rejoined but only one copy is active?"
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
