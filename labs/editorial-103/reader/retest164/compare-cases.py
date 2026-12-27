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
    "operations/04-disk-full.md": {
        "ko": "디스크를 비운 직후 쓰기가 다시 실패했습니다. A는 같은 인덱스의 다른 샤드가 있는 노드가 여전히 high 기준을 넘고 B는 모든 관련 노드가 기준 아래지만 차단 설정이 남아 있습니다. C는 차단도 사라졌습니다. 각각 무엇을 확인한 뒤 다음 단계로 넘어가나요?",
        "en": "A write failed immediately after space was freed. In A another node with a shard of this index is above the high watermark. In B all relevant nodes are below it but the block is still set. In C the block is gone too. What do you check before proceeding in each case?"
    },
    "operations/07-unstable-cluster.md": {
        "ko": "마스터가 남긴 이탈 사유가 disconnected입니다. A는 같은 노드의 합류 기록에 joining after restart가 있고 B는 종료와 합류 시각이 맞지 않습니다. C는 green을 확인한 직후 한 문서 조회에 실패했습니다. 각 경우 어떤 결론을 보류하고 무엇부터 확인하나요?",
        "en": "The master logged a departure as disconnected. In A the same node rejoined with joining after restart. In B the shutdown and rejoin times conflict. In C a document read failed just after a green health check. What conclusion would you defer and what would you check first in each case?"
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
