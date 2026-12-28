"""Complete only the Korean rollout answers cut off by the case probe's 280-token limit.

Run without arguments to verify. With --collect, record two longer answers to
the same question, using the same model, input and settings except for the cap.
Keep the short answers as part of the historical probe.
"""
import ast
import json
import sys
from hashlib import sha256
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import probe


def main():
    if sys.argv[1:] not in ([], ['--collect']):
        raise SystemExit('Use no arguments to verify or --collect to record.')
    slug, lang = 'change/04-data-definitions.md', 'ko'
    short = []
    paths = []
    for n in (1, 2):
        rows = list(map(json.loads, (HERE / f'revision/cases-{n}.jsonl').read_text().splitlines()))
        assert len(rows) == 4
        cut, = [row for row in rows if row['stop'] != 'stop']
        assert (cut['slug'], cut['lang'], cut['stop']) == (slug, lang, 'length')
        short.append(cut)
        paths.append(HERE / f'rollout-long-{n}.ndjson')
    assert short[0] == short[1]
    code = ast.parse((HERE / 'compare-cases.py').read_text())
    questions, = [ast.literal_eval(node.value) for node in code.body
                  if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == 'questions']
    original, = [prompt for item, prompt in probe.tasks()
                 if (item['slug'], item['lang']) == (slug, lang)]
    passage = original[len(probe.PROMPTS[lang])+2:].rsplit('\n\n', 1)[0]
    prompt = '\n\n'.join(['아래 글만 근거로 답하세요.', passage, questions[slug][lang]])
    assert sha256(prompt.encode()).hexdigest() == cut['prompt_sha256']
    if sys.argv[1:]:
        if any(path.exists() for path in paths):
            raise SystemExit('Results already exist.')
        name = 'gemma4:31b'
        with urlopen('http://127.0.0.1:11434/api/tags', timeout=10) as res:
            digest = next(m['digest'] for m in json.load(res)['models'] if m['name'] == name)
        assert digest == cut['model_digest']
        body = dict(model=name, options=dict(probe.OPTIONS, num_predict=560), think=False,
                    stream=False, prompt=prompt)
        for path in paths:
            req = Request('http://127.0.0.1:11434/api/generate', data=json.dumps(body).encode(),
                          headers={'Content-Type': 'application/json'})
            with urlopen(req, timeout=240) as response:
                result = json.load(response)
            row = dict(slug=slug, lang=lang, prompt_sha256=sha256(prompt.encode()).hexdigest(),
                       model_digest=digest, answer=result['response'].strip(), stop=result['done_reason'])
            with path.open('x') as f:
                print(json.dumps(row, ensure_ascii=False), file=f)
    for path in paths:
        row = json.loads(path.read_text())
        assert all(row[k] == cut[k] for k in ['slug', 'lang', 'prompt_sha256', 'model_digest'])
        assert row['stop'] == 'stop' and row['answer'].startswith(cut['answer'])
        assert len(row['answer']) > len(cut['answer'])
    assert paths[0].read_bytes() == paths[1].read_bytes()
    print('verified two complete answers with identical prefixes')


if __name__ == '__main__':
    main()
