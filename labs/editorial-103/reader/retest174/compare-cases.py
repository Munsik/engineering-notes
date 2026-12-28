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
    "data/02-merge-and-force-merge.md": {
        "ko": "A는 쓰기를 다시 시작했습니다. B는 쓰기가 끝났지만 평균 지연이 짧아진 반면 목표로 삼은 p99는 나빠졌습니다. 두 경우에 강제 병합을 진행할까요? 다음에 무엇을 확인할까요?",
        "en": "A has resumed writing. B has stopped writing, but mean latency fell while p99, the target metric, got worse. Would you force merge either index? What would you check next?"
    },
    "ingest/07-collector-sizing.md": {
        "ko": "A는 프리셋을 바꾼 뒤 평균 CPU 사용률이 올랐습니다. B는 초당 입력 건수가 같은데도 전송 중단 중 큐가 일찍 찼습니다. 각각 무엇을 비교하고 언제 변경을 보류할까요?",
        "en": "In A, average CPU utilization rose after a preset change. In B, the queue filled sooner during an output outage even though the event rate stayed the same. What would you compare in each case, and when would you hold the change?"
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
