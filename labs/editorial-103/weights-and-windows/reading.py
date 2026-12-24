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
     ("mapping-doc-count-field", "실패 문서와 성공 문서가 각각 하나입니다. 실패율이 50%인가요? 무엇을 확인해야 하나요?"),
     ("mapping-doc-count-field", "With one failure document and one success document, is the failure rate 50%? What must you verify?")),
    ("search/06-retrieval-layer.md",
     ("windows-and-buckets/check.py", "A가 두 번째 목록에서 11위입니다. 창을 10에서 11로 바꾸면 이 사례의 1위가 어떻게 달라지며 왜 그런가요?"),
     ("windows-and-buckets/check.py", "A ranks eleventh in the second list. Who wins at windows 10 and 11 in this example, and why?"))
]


def prompts():
    for slug, ko, en in cases:
        for lang, (start, question) in [("ko", ko), ("en", en)]:
            source = docs / ("en" if lang == "en" else "") / slug
            text = source.read_text()
            blocks = text.split("\n\n")
            i, = [n for n, block in enumerate(blocks) if start in block]
            passage = "\n\n".join(blocks[i-1:i+2])
            assert "weights-and-windows/compare.py" in passage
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
