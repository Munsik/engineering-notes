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
    ("search/10-rag-evaluation.md",
     ("## 같은 일치율에서", "사람과 GPT-5.2의 통과 건수가 같다면 긴급 변경 등록 오류에 대한 두 판정도 같았나요? 어떤 문항을 확인해야 하나요?"),
     ("## What equal agreement", "Given equal pass counts, did the reviewer and GPT-5.2 agree on the emergency change error? Which items should we inspect?")),
    ("ml/anomaly-detection/03-memory-and-scale.md",
     ("## 규모를 키울 때", "상한을 32mb로 낮추면 앞의 64mb 두 작업은 어떻게 되나요? 어느 작업이 32mb인가요?"),
     ("## Settings to check", "After lowering the cap to 32mb, what happened to the two 64mb jobs? Which job got 32mb?"))
]


def prompts(initial=False):
    for slug, ko, en in cases:
        for lang, (start, question) in [("ko", ko), ("en", en)]:
            source = docs / ("en" if lang == "en" else "") / slug
            if initial:
                ref = "b4b487f5262cb601b4dbdc361a9312e0de157ca3:"
                text = subprocess.check_output(["git", "show", ref + str(source.relative_to(here.parents[2]))],
                                               cwd=here).decode()
            else:
                text = source.read_text()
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
    for n in (1, 2):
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
