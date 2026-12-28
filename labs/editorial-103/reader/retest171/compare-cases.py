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
    "operations/09-offline-diagnostics.md": {
        "ko": "A에서는 진단 파일을 가렸지만 외부에 전달할 수 있는 범위가 불분명합니다. B에서는 수집 요청이 모두 성공했습니다. 각각 어떤 조치를 하고 무엇을 더 확인해야 할까요?",
        "en": "In A, you masked the diagnostic archive but the scope of permission to share it is unclear. In B, all collection requests succeeded. What would you do in each case and what else would you check?"
    },
    "operations/10-incident-runbook.md": {
        "ko": "A에서는 혼자 대응 중이고 재시작을 늦출수록 피해가 커집니다. B에서는 상태가 녹색으로 돌아왔지만 기존 요청을 그대로 반복하는 것은 위험합니다. 각각 어떻게 대응하고 어떤 근거로 복구를 판단할까요?",
        "en": "In A, you are working alone and delaying a restart increases the harm. In B, health is green again but repeating the original request would be unsafe. How would you respond and what evidence would you use to judge recovery?"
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
