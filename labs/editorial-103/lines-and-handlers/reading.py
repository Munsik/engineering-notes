"""Two local model passes over four revised sections. No editorial grading."""
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.request import Request, urlopen

here = Path(__file__).resolve().parent
docs = here.parents[2] / "src/content/docs"
model = "gemma4:latest"
host = "http://127.0.0.1:11434/api/"
cases = [
    ("ml/anomaly-detection/09-manufacturing-aiops.md",
     ("집계 키를 확인한 합성 실험", "서비스 합계가 같으면 2라인도 정상인가요? 어떤 기록을 비교해야 하나요?"),
     ("synthetic test of the grouping keys", "Do unchanged service totals establish that line 2 is healthy? Which records should you compare?")),
    ("ingest/02-where-to-parse.md",
     ("별도 모의 실험", "패턴이 맞지 않는데 후속 표시가 있습니다. 오류를 어디서 처리했고 이름도 복원됐나요?"),
     ("separate simulation", "Malformed input got the continuation marker. Where was the error handled, and was the username recovered?"))
]


def prompts(first=False, second=False):
    for slug, ko, en in cases:
        for lang, (start, question) in [("ko", ko), ("en", en)]:
            source = docs / ("en" if lang == "en" else "") / slug
            text = source.read_text()
            if first or second:
                for old, new in [('정상 입력에는 두 경로 모두 이름과 후속 표시가 남았습니다. 형식이 틀린 메시지에는 두 번 모두 사용자명이 없었습니다. 이때 `continued`가 남았다면 `grok` 처리기가 오류를 처리한 것입니다. 파이프라인 수준에서 처리하면 후속 단계가 실행되지 않아 표시도 없습니다. ', '정상 입력에서는 오류 처리 위치와 관계없이 사용자명과 후속 표시가 모두 남았습니다. 형식이 틀린 메시지의 결과는 두 번 모두 다음과 같았습니다.\n\n| 오류 처리 위치 | 후속 표시 `continued` | 사용자명 복원 |\n| --- | --- | --- |\n| `grok` 처리기 | 있음 | 실패 |\n| 파이프라인 | 없음 | 실패 |\n\n후속 표시가 있어도 사용자명은 복원되지 않았습니다. 이 표시는 다음 단계가 실행됐다는 뜻입니다. '), ('Valid input produced a username and the marker on both paths. Neither run recovered a username from malformed input. For that input, a `continued` marker means the `grok` processor handled the error. The pipeline-level handler skipped the next step, leaving no marker. ', 'Valid input produced both a username and the marker on either path. Malformed input gave these results in both runs.\n\n| Error handler | Continuation marker (`continued`) | Username recovered |\n| --- | --- | --- |\n| `grok` processor | Yes | No |\n| Pipeline | No | No |\n\nFor malformed input, the marker means the `grok` processor handled the error and the next step ran. The username was still missing. ')]:
                    text = text.replace(new, old)
            if first:
                for old, new in [('정상 입력은 두 경로 모두 이름과 표시가 남았습니다. 패턴에 맞지 않는 입력은 두 번 모두 `grok`에서 오류를 처리했을 때만 후속 표시가 남았고, 어느 경로에서도 이름은 생기지 않았습니다.', '정상 입력에는 두 경로 모두 이름과 후속 표시가 남았습니다. 형식이 틀린 메시지에는 두 번 모두 사용자명이 없었습니다. 이때 `continued`가 남았다면 `grok` 처리기가 오류를 처리한 것입니다. 파이프라인 수준에서 처리하면 후속 단계가 실행되지 않아 표시도 없습니다.'), ('Valid input produced a username and the marker on both paths. In both runs, malformed input got the marker only when `grok` handled the error. Neither path produced a username for that input.', 'Valid input produced a username and the marker on both paths. Neither run recovered a username from malformed input. For that input, a `continued` marker means the `grok` processor handled the error. The pipeline-level handler skipped the next step, leaving no marker.')]:
                    text = text.replace(new, old)
            blocks = text.split("\n\n")
            i, = [n for n, block in enumerate(blocks) if start in block]
            passage = "\n\n".join(blocks[i-1:i+2])
            assert "lines-and-handlers" in passage
            passage = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", passage)
            intro = ("본문만 근거로 두 문장으로 답하세요." if lang == "ko"
                     else "Answer in two sentences based only on the passage.")
            prompt = "\n\n".join([intro, passage, question])
            yield slug, lang, prompt, hashlib.sha256(prompt.encode()).hexdigest()


def fetch(route, req=None):
    data = json.dumps(req).encode() if req else None
    with urlopen(Request(host + route, data, {"Content-Type": "application/json"}), timeout=160) as r:
        return json.load(r)


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B reading.py [--capture]")
    weights = set()
    for n in (1, 2):
        path = here / f"reading{n}.jsonl"
        first = here / f"first{n}.jsonl"
        for (slug, lang, _, h), row in zip(prompts(True), map(json.loads, first.read_text().splitlines()), strict=True):
            assert (row["slug"], row["lang"], row["prompt_sha256"]) == (slug, lang, h)
            weights.add(row["model"])
        second = here / f"second{n}.jsonl"
        for (slug, lang, _, h), row in zip(prompts(second=True), map(json.loads, second.read_text().splitlines()), strict=True):
            assert (row["slug"], row["lang"], row["prompt_sha256"]) == (slug, lang, h)
            weights.add(row["model"])
        if sys.argv[1:]:
            digest = next(m["digest"] for m in fetch("tags")["models"] if m["name"] == model)
            with path.open("x") as f:
                for slug, lang, prompt, h in prompts():
                    res = fetch("generate", dict(model=model, prompt=prompt, stream=False, think=False,
                                options=dict(temperature=0, seed=37, num_predict=145, num_ctx=4096)))
                    print(json.dumps(dict(slug=slug, lang=lang, model=digest, prompt_sha256=h,
                          answer=res["response"], stop=res["done_reason"]), ensure_ascii=False), file=f, flush=True)
        for (slug, lang, _, h), r in zip(prompts(), map(json.loads, path.read_text().splitlines()), strict=True):
            weights.add(r["model"])
            assert (r["slug"], r["lang"], r["prompt_sha256"]) == (slug, lang, h) and r["answer"].strip()
            print(n, lang, r["stop"], r["answer"])
    assert len(weights) == 1
