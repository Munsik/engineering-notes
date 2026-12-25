"""Supplementary transfer test on the revised change 11 takeaway, after seeing the first probe."""
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import probe

questions = {
    'ko': '두 문서에서 기대한 좌표가 복원됐다. 시뮬레이션에 msg: ok가 보이고 PUT은 400이다. 다음 점검 때 전환할까? 어떤 조건에서 결정을 바꾸는가?',
    'en': 'Both documents yielded the expected coordinates. Simulation shows msg: ok and PUT returned 400. Should we cut over at the next window? What would change that decision?'
}

with urlopen('http://127.0.0.1:11434/api/tags',timeout=10) as res:
    model = next(m['digest'] for m in json.load(res)['models'] if m['name']==probe.MODEL)
for n in (1, 2):
    with Path(f'reversal{n}.jsonl').open('x') as out:
        for item, prompt in probe.tasks():
            if item['slug'] != 'change/11-upgrade-95-96.md':
                continue
            lang = item['lang']
            passage = prompt.split('\n\n',1)[1].rsplit('\n\n',1)[0]
            query = passage + '\n\n' + questions[lang]
            body = dict(model=probe.MODEL, options=dict(probe.OPTIONS,num_predict=1536),
                        think=False, stream=False, prompt=query)
            request = Request('http://127.0.0.1:11434/api/generate',data=json.dumps(body).encode(),
                              headers={'Content-Type':'application/json'})
            with urlopen(request, timeout=120) as res:
                result = json.load(res)
            item.update(prompt_sha256=hashlib.sha256(query.encode()).hexdigest(),model_digest=model,
                        answer=result['response'],stop=result['done_reason'])
            print(json.dumps(item,ensure_ascii=False),file=out,flush=True)
            print(lang,item['answer'],flush=True)
