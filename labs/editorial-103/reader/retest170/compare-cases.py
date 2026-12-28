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
    "operations/03-node-failure-triage.md": {
        "ko": "A에서 컨테이너가 코드 137로 끝났고 같은 시각에 HTTP 429가 있었습니다. B에서 노드가 목록에서 사라졌지만 이전 프로세스가 계속 실행 중입니다. 각 상황에서 무엇을 확인하고 어떤 결론을 유보해야 할까요?",
        "en": "In A, a container exited with code 137 at the same time as an HTTP 429. In B, a node disappeared from the list but its original process is still running. What would you check in each case, and which conclusions should you withhold?"
    },
    "operations/05-slow-cluster.md": {
        "ko": "A에서는 지연 당시 한 노드의 대기열만 늘었고 429가 있었습니다. 지금은 대기열이 비었습니다. B에서는 서버 처리 시간이 짧지만 대시보드는 여전히 느립니다. 각각 어디서 조사를 시작하고 어떤 기록을 비교할까요?",
        "en": "In A, only one node’s queue grew during a slowdown and some requests returned 429. The queue is empty now. In B, server time was short but the dashboard remains slow. Where should each investigation start and which records would you compare?"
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
