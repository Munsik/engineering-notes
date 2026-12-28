"""Verify new bilingual section questions against the edited access articles.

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
ROOT = HERE.parents[4]
REVISION = '301c4436de063762692f8d2a34af034cba130f49'
MODEL = 'gemma4:31b'
OPTIONS = {'temperature': 0, 'seed': 93, 'num_ctx': 4096, 'num_predict': 140}
QUESTIONS = [
    (
        'access/01-roles-and-spaces.md',
        ('한 인덱스에 적용되는 두 역할', 'Combining roles on the same index'),
        [
            ('두 키의 지정 공간과 기본 공간 검사 결과가 같으면 반환 문서 수도 같습니까?', 'Did matching checks in the assigned and default spaces imply equal document counts?', 'N'),
            ('두 역할을 함께 부여한 조건에서 부서 0 문서에도 extra가 보였습니까?', 'Did department 0 documents show extra when both roles applied?', 'Y'),
            ('이 결과로 실제 메뉴가 보였는지 확인할 수 있습니까?', 'Can we tell from these results whether the menu was visible?', 'N'),
        ],
    ),
    (
        'access/04-api-keys.md',
        ('담당자가 바뀔 때', 'When the owner changes'),
        [
            ('새 키의 수동 조회가 성공했을 때 모의 작업도 이미 새 키를 사용했습니까?', 'When the manual search succeeded with the new key, was the simulated job already using that key?', 'N'),
            ('모의 작업의 마지막 200으로 실제 예약 작업이 끝났다고 확인할 수 있습니까?', 'Does the last 200 from the simulated job confirm that an actual scheduled job completed?', 'N'),
            ('유출이 의심되고 다음 예약은 내일입니다. 오늘 차단부터 해야 합니까?', 'Exposure is suspected and the next run is tomorrow. Should containment start today?', 'Y'),
        ],
    ),
]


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
            marker = '\n## ' + headings[i] + '\n'
            assert doc.count(marker) == 1
            part = doc.split(marker, 1)[1].split('\n## ', 1)[0]
            assert '](#key-takeaway)' in part
            result = part.split('](#key-takeaway)', 1)[0].strip()
            result = re.sub(r'\n\n\[(핵심 판단|Key takeaway)$', '', result)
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
    assert len(tasks) == len({t[3] for t in tasks}) == 12
    model = json.loads((HERE.parent / 'second/open31-1.jsonl').read_text().splitlines()[0])['model_digest']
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
