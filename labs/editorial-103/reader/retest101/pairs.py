"""Additional model probes. Do not grade automatically or send the key."""
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'transfer'))
import evaluate

questions = {
    'data/03-storage-footprint.md': [
        ('앱 동작이 깨지면 용량 목표를 채워도 원문을 유지할까?', 'If the app breaks, keep the original source even if the size target is met?'),
        ('키 구조가 달라져도 모든 앱이 정상이라면 키 변경만으로 전환을 막을까?', 'If every app handles the new key structure correctly, does that change alone block migration?'),
        ('모든 앱이 정상이다. 실제 운영 로그로 두 배 보관이 가능한가?', 'Every app works. Will our production logs fit for twice as long?')],
    'ingest/06-flow-dashboard.md': [
        ('수신 대비 ACK가 100%라면 송신 기록 없이 완료로 판정할까?', 'Do ACKs for all received events establish completeness without sender records?'),
        ('입력과 색인이 줄었다. 원인은 전송 경로인가?', 'Input and indexing fell. Did the network cause it?'),
        ('같은 부하에서 전송 경로와 출력에는 여유가 있고 입력이 반복해서 포화되면 증설을 다시 검토할까?', 'Reconsider adding collectors if input repeatedly saturates at the same load while the network and output have headroom?')]
}
endpoint = 'http://127.0.0.1:11434/api/'
model = evaluate.MODEL
with urlopen(endpoint+'tags', timeout=10) as res:
    identity = next(m['digest'] for m in json.load(res)['models'] if m['name'] == model)
for n in (1, 2):
    with Path(f'pairs{n}.jsonl').open('x') as f:
        for slug, lang, original, _, _ in evaluate.tasks(explain=True):
            for i, pair in enumerate(questions.get(slug, [])):
                prompt = original.rsplit('\n\n', 1)[0] + '\n\n' + pair[int(lang == 'en')]
                body = dict(model=model, prompt=prompt, stream=False, think=False,
                            options=dict(temperature=0, seed=93, num_ctx=2048, num_predict=128))
                req = Request(endpoint+'generate', data=json.dumps(body).encode(),
                              headers={'Content-Type': 'application/json'})
                with urlopen(req, timeout=120) as res:
                    response = json.load(res)
                row = dict(slug=slug, lang=lang, question=i+1, model=identity,
                           prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                           text=response['response'], stop=response['done_reason'])
                print(json.dumps(row, ensure_ascii=False), file=f, flush=True)
