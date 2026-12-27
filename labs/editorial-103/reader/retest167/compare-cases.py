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
    "access/02-dls-fls.md": {
        "ko": "자기 부서의 모든 문서만 보여야 하고 급여는 비공개입니다. A는 다른 부서 문서가 없지만 급여 평균이 보입니다. B는 급여가 가려졌지만 허용된 문서도 하나 빠졌습니다. C에서는 권한을 조정했습니다. 각 경우에 어떤 판단을 내리고 무엇을 확인해야 하나요?",
        "en": "The policy allows all and only a team’s documents and hides salaries. A shows no other team’s documents but reveals mean pay. B hides salaries but omits one permitted document. In C the grants have changed. What would you decide or check in each case?"
    },
    "access/03-audit-log.md": {
        "ko": "A에는 허용 기록 두 건만 남았습니다. B에는 같은 요청의 응답에 인덱스 이름과 문서 ID만 있습니다. C에는 요청 ID가 없는 권한 변경 기록 두 건이 있습니다. 각 경우에 무엇을 확인할 수 있고 무엇은 미확인인가요?",
        "en": "A has just two grant events. B also has the response to the same request with an index name and document ID only. C has two permission change events without request IDs. What can and cannot be established in each case?"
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
