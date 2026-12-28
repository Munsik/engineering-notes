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
    ("search/01-query-languages.md",
     ("### 두 날짜에", "어제의 a와 b를 받았다. 결제 오류 검색을 교체할까? 어떤 문서가 문제인가?"),
     ("### When two daily", "We got yesterday’s a and b. Should we switch the payment search? Which document matters?")),
    ("ml/anomaly-detection/06-operations.md",
     ("## 장애와 복구", "중단 중 들어온 문서가 마지막 입력과 같은 시각이다. 시작을 앞당기면 처리되나? 판단에 영향을 준다면 어떻게 해야 하나?"),
     ("## Failures and recovery", "A document indexed during the stop has the last record’s timestamp. Will an earlier start recover it? What if it affects the incident assessment?"))
]


def prompts():
    for slug, ko, en in cases:
        for lang, (start, question) in [("ko", ko), ("en", en)]:
            text = (docs / ("en" if lang == "en" else "") / slug).read_text()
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
