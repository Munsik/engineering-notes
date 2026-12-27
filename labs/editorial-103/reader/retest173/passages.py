"""Verify new bilingual section questions against the access and migration articles.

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
REVISION = '9e431e6289f1974e204ffdb32ee9d4c53e336b49'
MODEL = 'gemma4:31b'
OPTIONS = {'temperature': 0, 'seed': 93, 'num_ctx': 4096, 'num_predict': 140}
QUESTIONS = [
    (
        'access/05-security-review.md',
        ('외부 AI 서비스', 'External AI services'),
        [
            ('지역 정책만 보고 특정 요청이 처리된 위치를 확정할 수 있나요?', 'Does the region policy alone establish where a specific request was processed?', 'N'),
            ('이 글의 검토를 위해 외부 모델에 요청을 보냈나요?', 'Was a request sent to an external model for this review?', 'N'),
        ],
    ),
    (
        'access/05-security-review.md',
        ('네 가지 권한 조합에서 반환된 문서와 필드', 'Documents and fields returned under four sets of permissions'),
        [
            ('DLS만 적용한 경우 A 티켓 두 건 모두에서 연락처가 보였나요?', 'Did DLS alone expose contact details on both A tickets?', 'Y'),
            ('반환 문서가 없을 때 연락처 노출률을 0%로 기록해도 될까요?', 'With no hits, can you record contact exposure as zero percent?', 'N'),
            ('감사 기록에 검색 허용이 16건이면 실제 검색도 16번이었나요?', 'Did the 16 grants in the audit records represent 16 searches?', 'N'),
        ],
    ),
    (
        'change/05-kibana-objects.md',
        ('두 번째 가져오기 후 남은 객체', 'Objects retained after a second import'),
        [
            ('두 번째 덮어쓰기에서 첫 번째 대상 ID가 유지됐나요?', 'Did the second overwrite preserve the first destination ID?', 'Y'),
            ('새 복사본을 두 번 만들고 나서 대상 공간에 데이터 뷰가 하나만 남았나요?', 'After importing two new copies, was there just one data view in that destination?', 'N'),
            ('이 시험으로 당직자에게 시험 알림이 도착했는지 확인할 수 있나요?', 'Does the test establish that the on-call engineer received a notification?', 'N'),
        ],
    ),
    (
        'change/05-kibana-objects.md',
        ('룰 종류에 따른 API 키 갱신 조건', 'Rules and API keys'),
        [
            ('Universal 알림 룰의 쿼리만 편집하면 키도 교체되나요?', 'Does editing only the query of a Universal Alerting rule replace its key?', 'N'),
            ('9.6.0에서 변경 없이 건너뛴 탐지 룰도 성공 건수에 들어가나요?', 'In 9.6.0 does an unchanged detection rule that was skipped still count as a successful import?', 'Y'),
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
    assert len(tasks) == len({t[3] for t in tasks}) == 20
    model = json.loads((HERE / 'second/open31-1.jsonl').read_text().splitlines()[0])['model_digest']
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
