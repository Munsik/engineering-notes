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
    "change/01-change-map.md": {
        "ko": "A는 가져오기 응답이 200이지만 참조 오류가 있습니다. B는 가져오기에 성공하고 대시보드가 열리지만 주문이 보이지 않습니다. C는 템플릿을 되돌린 뒤 변경 중에 만든 인덱스의 필드 타입이 걱정됩니다. 각각 무엇을 확인하고 변경은 언제 재개할까요?",
        "en": "A returns HTTP 200 with a reference error. In B the import succeeds and the dashboard opens but expected orders are missing. In C we restored the template and worry about the field type in an index created during the change. What do you check in each case and when can the change resume?"
    },
    "data/01-segments.md": {
        "ko": "A는 ID 조회만 성공하고 검색은 0건입니다. B는 새 문서가 검색되는데 용량이 줄지 않습니다. C에서는 삭제 표시가 많고 쓰기가 계속됩니다. 각 경우의 첫 확인이나 보류할 조치는 무엇인가요?",
        "en": "In A, GET by ID works but search returns zero hits. In B new documents are searchable but disk usage stays high. In C there are many deletion markers and writes continue. What would you check or defer in each case?"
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
