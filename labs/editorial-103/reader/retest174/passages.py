"""Verify bilingual section questions for force merge and collector sizing.

Run without arguments for offline verification. Use --collect only in an
empty output directory with the local model available. The expected
answers are for review and are never passed to the model.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REVISION = 'b36daab57ade67dfb46a5dc2f0e13b0aa5060121'
MODEL = 'gemma4:31b'
OPTIONS = {'temperature': 0, 'seed': 93, 'num_ctx': 4096, 'num_predict': 140}
QUESTIONS = [('data/02-merge-and-force-merge.md',
  ('핵심 판단', 'Key takeaway'),
  [('쓰기가 재개됐어도 평균 지연이 짧아진다면 지금 강제 병합을 진행해도 되나요?',
    'Writes have resumed. Should we go ahead with the force merge because mean latency fell?',
    'N')]),
 ('data/02-merge-and-force-merge.md',
  ('병합 직후 통계가 그대로라면', 'When the size reading stays flat'),
  [('직후 저장 크기가 같다는 이유만으로 병합을 다시 실행해야 하나요?',
    'Should you repeat the merge solely because the immediate size reading stayed the same?',
    'N'),
   ('목표를 2로 둔 경우 두 회차 모두 세그먼트가 두 개 남았나요?',
    'Did both runs end with two segments for a target of two?',
    'Y'),
   ('한 시간 뒤 실제로 절약된 용량이 1KB 이상인가요?', 'Did the actual saving reach at least 1 KB an hour later?', 'U'),
   ('목표가 1일 때 원래 정수 하나가 검색에서 사라졌나요?',
    'Was an original integer missing from search with a target of one?',
    'N')]),
 ('data/02-merge-and-force-merge.md',
  ('평균이 낮아져도 p99는 높아질 수 있다', 'A lower mean can hide a slower tail'),
  [('두 회차 모두 병합 직후 p99가 낮아졌나요?', 'Did p99 drop immediately after the merge in both runs?', 'N'),
   ('남아 있는 질의별 시간 기록으로 p99를 다시 계산할 수 있나요?',
    'Can you recalculate p99 from retained individual query times?',
    'N')]),
 ('ingest/07-collector-sizing.md',
  ('핵심 판단', 'Key takeaway'),
  [('이 두 회차에서 업무 애플리케이션의 응답 지연도 줄었나요?',
    'Did application response time also improve in these two runs?',
    'U')]),
 ('ingest/07-collector-sizing.md',
  ('영속 큐(PQ)의 디스크 용량', 'Persistent queue disk'),
  [('이미 큐에 기록된 이벤트 크기로 계산할 때도 1.10을 다시 곱해야 하나요?',
    'Must you multiply by 1.10 again if you start with the size already written to the queue?',
    'N'),
   ('같은 디스크에 여러 파이프라인이 있다면 큐 한도의 합을 확인해야 하나요?',
    'Should you add up the queue limits for pipelines sharing one disk?',
    'Y')]),
 ('ingest/07-collector-sizing.md',
  ('같은 크기의 로그를 수집할 때 프리셋별 자원 사용량', 'Resource use by preset for equal-sized batches'),
  [('두 회차 모두 throughput이 balanced보다 총 CPU 시간을 적게 썼나요?',
    'Did throughput consume less total CPU time than balanced in both runs?',
    'Y'),
   ('두 번째 회차에 두 큐 중 어느 쪽에서 먼저 전체 문서를 검색할 수 있게 됐는지 확정할 수 있나요?',
    'Can we establish which queue made all the documents searchable first in the second run?',
    'N')])]


def inputs():
    instructions = (
        '아래 본문만 보고 근거를 한 문장으로 적은 다음, 마지막 줄에 예는 Y, 아니요는 N, 정보 부족은 U를 쓰세요.',
        'Use only this passage. Give one sentence of evidence, then put Y for yes, N for no or U for insufficient information on the last line.',
    )
    for slug, headings, questions in QUESTIONS:
        for i, lang in enumerate(('ko', 'en')):
            prefix = 'en/' if i else ''
            doc = subprocess.check_output(
                ['git', 'show', f'{REVISION}:src/content/docs/{prefix}{slug}'], cwd=ROOT
            ).decode()
            if headings[0] == '핵심 판단':
                assert doc.count('<aside id="key-takeaway"') == 1
                part = doc.split('<aside id="key-takeaway"', 1)[1].split('</p>', 1)[1].split('</aside>', 1)[0]
            else:
                markers = [f'\n{h} {headings[i]}\n' for h in ('##', '###')]
                marker, = [m for m in markers if m in doc]
                assert doc.count(marker) == 1
                part = re.split(r'\n#{2,3} ', doc.split(marker, 1)[1], maxsplit=1)[0]
            result = part.split('](#key-takeaway)', 1)[0].strip()
            result = re.sub(r'\n\n\[(핵심 판단|Key takeaway)$', '', result)
            result = re.sub(r'<span id="[^"]+"></span>', '', result)
            passage = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', result).replace('**', '')
            for question in questions:
                prompt = '\n\n'.join([instructions[i], passage, question[i]])
                yield slug, lang, prompt, hashlib.sha256(prompt.encode()).hexdigest(), question[2]


def collect(path, tasks):
    with urlopen('http://127.0.0.1:11434/api/tags', timeout=10) as res:
        digest = next(m['digest'] for m in json.load(res)['models'] if m['name'] == MODEL)
    with path.open('x') as out:
        for slug, lang, prompt, key, _ in tasks:
            body = dict(model=MODEL, options=OPTIONS, prompt=prompt, think=False, stream=False)
            request = Request('http://127.0.0.1:11434/api/generate', data=json.dumps(body).encode(),
                              headers={'Content-Type': 'application/json'})
            with urlopen(request, timeout=150) as res:
                result = json.load(res)
            row = dict(slug=slug, lang=lang, prompt_sha256=key, model_digest=digest,
                       answer=result['response'].strip(), stop=result['done_reason'])
            print(json.dumps(row, ensure_ascii=False), file=out, flush=True)


def main():
    if sys.argv[1:] not in ([], ['--collect']):
        raise SystemExit('Use no arguments to verify or --collect for fresh responses.')
    tasks = list(inputs())
    assert len(tasks) == len({t[3] for t in tasks}) == 24
    model = json.loads((HERE / 'revision/open31-1.jsonl').read_text().splitlines()[0])['model_digest']
    paths = [HERE / f'passages-{n}.ndjson' for n in (1, 2)]
    if sys.argv[1:]:
        if any(p.exists() for p in paths):
            raise SystemExit('Results already exist.')
        for p in paths:
            collect(p, tasks)
    for path in paths:
        rows = map(json.loads, path.read_text().splitlines())
        for (slug, lang, _, key, expected), row in zip(tasks, rows, strict=True):
            assert (row['slug'], row['lang'], row['prompt_sha256']) == (slug, lang, key)
            assert row['answer'] and row['model_digest'] == model and row['stop'] == 'stop'
            print(path.name, slug, lang, expected, row['answer'].splitlines()[-1].strip(' .-*[]()`'))
    print('identical passes', paths[0].read_bytes() == paths[1].read_bytes())


if __name__ == '__main__':
    main()
