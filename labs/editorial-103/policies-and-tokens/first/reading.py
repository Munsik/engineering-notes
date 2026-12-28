"""Two local model passes over four revised sections. No editorial grading."""
import hashlib
import json
import re
import sys, subprocess
from pathlib import Path
from urllib.request import Request, urlopen

here = Path(__file__).resolve().parent
docs = here.parents[3] / "src/content/docs"
model = "gemma4:latest"
host = "http://127.0.0.1:11434/api/"
cases = [
    ("detection/02-universal-alerting.md",
     ("## 실험 구성", "두 라우팅 태그 중 하나만 일치하고 KQL 조건은 거짓입니다. 이 정책의 범위를 통과하나요? 룰의 일반 태그를 추가하면 달라지나요?"),
     ("## Test setup", "One of two routing tags matches, but KQL is false. Does the alert pass this policy’s scope? Can adding a regular rule tag change that?")),
    ("search/11-agent-traces.md",
     ("### 토큰 수가", "둘째 출력이 누락되면 두 방식 중 어떤 합계가 10만을 넘나요? 이때 실제 총량은 얼마인가요?"),
     ("### When a token", "With the second output missing, which total exceeds 100,000? What is the actual total?"))
]


def prompts():
    for slug, ko, en in cases:
        for lang, (start, question) in [("ko", ko), ("en", en)]:
            source = docs / ("en" if lang == "en" else "") / slug
            text = subprocess.check_output(["git","show","29be415e3cdcb9f10f1cf500ed139fa909a05fdf:"+source.relative_to(here.parents[3]).as_posix()],cwd=here).decode()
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
