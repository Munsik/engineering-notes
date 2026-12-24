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
    ("ml/anomaly-detection/08-hands-on-lab.md",
     ("**레코드 0건은", "Web logs 실습에서 복원 직후 몇 건이 남았나요? 합성 실험 수치를 써도 되나요?"),
     ("**We measured zero", "How many Web logs records remained immediately after revert? Can the synthetic count fill this gap?")),
    ("search/07-context-assembly.md",
     ("검색을 거치지 않고 로컬", "2절만 덧붙이면 기본 시간을 답하나요? 어떤 경우에 시간을 답했나요?"),
     ("we skipped retrieval", "Was adding section 2 enough to get the default duration? When did the answer give it?"))
]


def prompts(first=False, *, archived=False):
    for slug, ko, en in cases:
        for lang, (start, question) in [("ko", ko), ("en", en)]:
            source = docs / ("en" if lang == "en" else "") / slug
            text = source.read_text()
            if first or archived:
                text = text.replace("on 2026-12-18. Yet", "on December 18, 2026. Yet")
                text = text.replace("at 12 noon UTC on January 16, 2027", "at 12:00 UTC on January 16, 2027")
            if first:
                previous = {
                    "For Web logs, the only zero count we measured was after reset. Never use the synthetic count as the missing Web logs measurement.": "This still leaves the post-revert count for Web logs unknown.",
                    "Adding section 2 alone never produced the default duration. Only when we asked about hours explicitly and supplied section 2 did the model cite it and answer four hours.": "With it, the model cited section 2 and answered four hours."
                }
                for new, old in previous.items():
                    text = text.replace(new, old)
            blocks = text.split("\n\n")
            i, = [n for n, block in enumerate(blocks) if start in block]
            passage = "\n\n".join(blocks[i-1:i+2])
            assert "revert-and-context" in passage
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
        path = here / f"dates{n}.jsonl"
        previous = here / f"reading{n}.jsonl"
        for (slug, lang, _, h), row in zip(prompts(archived=True), map(json.loads, previous.read_text().splitlines()), strict=True):
            assert (row["slug"], row["lang"], row["prompt_sha256"]) == (slug, lang, h)
            weights.add(row["model"])
        first = here / f"first{n}.jsonl"
        for (slug, lang, _, h), row in zip(prompts(True), map(json.loads, first.read_text().splitlines()), strict=True):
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
