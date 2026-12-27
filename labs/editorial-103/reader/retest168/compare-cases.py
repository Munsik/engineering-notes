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
    "change/02-change-process.md": {
        "ko": "A는 템플릿 저장 후 기존 인덱스에만 쓰고 있습니다. B는 새 쓰기 인덱스에 첫 주문이 저장됐지만 몇 건의 응답이 없습니다. C에서는 첫 주문이 거절됐고 복구 개시 시한이 다가옵니다. 당직자는 각각 무엇을 결정하고 어떤 증거를 확인해야 하나요?",
        "en": "In A, all writes still go to the old index after a template change. In B, the first order reached the new write index but some responses are missing. In C, the first order was rejected and the deadline to start recovery is approaching. In each case, what should the on-call engineer decide and check?"
    },
    "change/03-managed-assets.md": {
        "ko": "업데이트 뒤 필수 마스킹이 빠졌습니다. A는 사용자 파이프라인을 조회할 수 있습니다. B는 시험 표식이 보입니다. C는 저장된 시험 문서에서 원래 값이 그대로 보입니다. 각 단계에서 무엇을 확인해야 하며 언제 배포를 재개할 수 있나요?",
        "en": "Required masking disappeared after an update. In A you can retrieve the custom pipeline. In B you see a test marker. In C the stored test document still shows the original value. What do you need to check at each stage, and when can rollout resume?"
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
