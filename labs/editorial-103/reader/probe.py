"""Run one stateless reading task per language and note. Requires a local Ollama model."""
from pathlib import Path
import hashlib
import json
import re
import sys
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MODEL = 'gemma4:latest'
OPTIONS = dict(temperature=0, seed=37, num_predict=110, num_ctx=2048)
PROMPTS = {
    'ko': '아래 글만 처음 읽었다. 글에 있는 정보만 사용해서 질문에 답하라. 내릴 결정과 가장 먼저 확인할 구체적 기록이나 조건을 두 문장, 110자 이내로 쓴다. 근거가 부족하면 무엇이 빠졌는지 밝힌다.',
    'en': 'You are reading this note for the first time. Use only this passage. Answer in two sentences, at most 45 words. Give your decision and the specific record or condition you would check first. If evidence is insufficient, say what is missing.'
}


def tasks(root=ROOT):
    for line in (HERE/'questions.tsv').read_text().splitlines():
        slug, ko, en = line.split('\t')
        for lang, question in (('ko', ko), ('en', en)):
            source = root/'src/content/docs'/('en' if lang=='en' else '')/slug
            text = source.read_text().split('id="key-takeaway"',1)[1].split('</p>',1)[1].split('</aside>',1)[0]
            passage = re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',text.replace('**','')).strip()
            prompt = f'{PROMPTS[lang]}\n\n{passage}\n\n{question}'
            yield dict(slug=slug,lang=lang,prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest()),prompt


CHALLENGE = (1, 6, 25, 46, 57, 60, 61, 70, 74, 79, 82, 94, 98, 99, 102)

def run(path, challenge=False):
    name = 'gemma4:31b' if challenge else MODEL
    with urlopen('http://127.0.0.1:11434/api/tags',timeout=10) as res:
        model = next(m['digest'] for m in json.load(res)['models'] if m['name']==name)
    seen = {json.loads(line)['prompt_sha256'] for line in path.read_text().splitlines()} if path.exists() else set()
    with path.open('a') as out:
        for j, (item, prompt) in enumerate(tasks()):
            if challenge and j//2 not in CHALLENGE:
                continue
            if item['prompt_sha256'] in seen:
                continue
            body = dict(model=name, options=OPTIONS, think=False, stream=False, prompt=prompt)
            req = Request('http://127.0.0.1:11434/api/generate',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
            with urlopen(req,timeout=180) as res:
                result = json.load(res)
            if not result['response'].strip():
                raise ValueError(item)
            item.update(model_digest=model,answer=result['response'].strip(),stop=result['done_reason'])
            print(json.dumps(item,ensure_ascii=False),file=out,flush=True)


if __name__=='__main__':
    run(Path(sys.argv[1]), '--challenge' in sys.argv[2:])
