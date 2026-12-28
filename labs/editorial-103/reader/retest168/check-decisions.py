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
        "ko": [
            "첫 주문 한 건이 거절됐습니다. 아직 다음 시도에 대한 정보는 없습니다. 지금 당장 할 일은 무엇입니까? 한 문장으로 답하세요.",
            "여러 주문이 계속 거절되고 있습니다. 복구 개시 시한이 다가오면 당직자는 어떻게 해야 합니까? 한 문장으로 답하세요.",
            "첫 주문은 저장됐지만 이후 쓰기 몇 건의 응답을 받지 못했습니다. 배포 범위를 어떻게 해야 합니까? 한 문장으로 답하세요."
        ],
        "en": [
            "The first order was rejected. There is no information about further attempts. What is the immediate next step? Answer in one sentence.",
            "Orders keep getting rejected. The deadline to begin recovery is approaching. What should the on-call engineer do? Answer in one sentence.",
            "The first order landed, but some later writes have no responses. What should happen to the rollout? Answer in one sentence."
        ]
    },
    "change/03-managed-assets.md": {
        "ko": ["사용자 파이프라인 정의가 있고 표식도 보입니다. 저장한 로그의 원문 사본에서는 민감한 값이 읽힙니다. 배포해도 됩니까? 한 문장으로 답하세요."],
        "en": ["The custom pipeline exists and its marker appears. A copy of the original message in the stored log still exposes a sensitive value. Can rollout resume? Answer in one sentence."]
    }
}
model = 'gemma4:31b'
with urlopen('http://127.0.0.1:11434/api/tags', timeout=10) as res:
    digest = next(m['digest'] for m in json.load(res)['models'] if m['name'] == model)
for run in (1, 2):
    with (here / f'boundaries-{run}.jsonl').open('x') as file:
        for item, original in probe.tasks():
            slug = item['slug']
            if slug not in questions:
                continue
            lang = item['lang']
            passage = original[len(probe.PROMPTS[lang])+2:].rsplit('\n\n', 1)[0]
            head = '아래 글만 근거로 답하세요.' if lang == 'ko' else 'Use only this passage.'
            for order,question in enumerate(questions[slug][lang],1):
                prompt = head + '\n\n' + passage + '\n\n' + question
                body = dict(model=model, options=dict(probe.OPTIONS, num_predict=180), think=False, stream=False, prompt=prompt)
                req = Request('http://127.0.0.1:11434/api/generate', data=json.dumps(body).encode(), headers={'Content-Type':'application/json'})
                with urlopen(req, timeout=240) as res:
                    result = json.load(res)
                row = dict(question=order, slug=slug, lang=lang, prompt_sha256=sha256(prompt.encode()).hexdigest(),
                           model_digest=digest, answer=result['response'].strip(), stop=result['done_reason'])
                assert row['answer']
                print(json.dumps(row,ensure_ascii=False), file=file, flush=True)
                print(run, lang, row['answer'], flush=True)
