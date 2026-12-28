"""Two local model passes over four revised sections. No editorial grading."""
import hashlib
import json
import re
import sys
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

here = Path(__file__).resolve().parent
docs = here.parents[2] / "src/content/docs"
model = "gemma4:latest"
host = "http://127.0.0.1:11434/api/"
cases = [
    ("search/06-retrieval-layer.md",
     ("## hybrid:", "반환 수가 2일 때 결합 창을 2로 지정한 경우와 생략한 경우의 1위는 무엇인가요? 기본값을 확정할 수 있나요?"),
     ("## Hybrid:", "Which document won with a window of 2 versus an omitted window for two results? Can we infer the exact default?")),
    ("ml/anomaly-detection/07-scenarios.md",
     ("## 호스트 자원", "두 번째 시간에서 10분 평균이 25%인 구간은 예외에 걸리나요? 이상 기록이 반드시 생기나요?"),
     ("## Host resource", "Does the 25% ten-minute bucket in the second example match the exception? Must there be an anomaly record?"))
]


def prompts(initial=False):
    for slug, ko, en in cases:
        for lang, (start, question) in [("ko", ko), ("en", en)]:
            source = docs / ("en" if lang == "en" else "") / slug
            text = source.read_text()
            if initial:
                text = subprocess.check_output(["git","show","8589c8c995b2724983b74176884405cd76681c30:"+str(source.relative_to(here.parents[2]))], cwd=here).decode()
            passage = text.split(start, 1)[1].split("\n## ", 1)[0].split("\n", 1)[1].strip()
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
        prior = (here / f"initial{n}.jsonl").read_text().splitlines()
        for (slug, lang, _, h), r in zip(prompts(True), map(json.loads, prior), strict=True):
            weights.add(r["model"])
            assert (r["slug"], r["lang"], r["prompt_sha256"]) == (slug, lang, h) and r["answer"].strip()
        path = here / f"reading{n}.jsonl"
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
