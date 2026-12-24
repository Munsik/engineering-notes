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
    ("search/09-agents-in-production.md",
     ("## 어느 회차를", "A와 B가 한 건씩 보내야 하는데 A만 두 건이 보이고 B의 수신처를 조회할 수 없다면 B를 다시 보내나요? 이유는 무엇인가요?"),
     ("## Which runs", "A and B must send one report each. You see two from A but cannot check B’s destination. Should you resend B? Why?")),
    ("ml/anomaly-detection/11-many-jobs.md",
     ("### 실시간 처리 재개 확인", "최근 다섯 개에 10:00이 없을 때 그 구간을 어떻게 확인했나요? 확정 건수가 같으면 모든 ID가 도착했다고 볼 수 있나요?"),
     ("### Checking for a return", "How did the test check 10:00 when the latest five omitted it? Do equal final counts prove that every ID arrived?"))
]


def prompts():
    for slug, ko, en in cases:
        for lang, (start, question) in [("ko", ko), ("en", en)]:
            source = docs / ("en" if lang == "en" else "") / slug
            text = source.read_text()
            passage = text.split(start, 1)[1].split("\n## ", 1)[0].split("\n", 1)[1].strip()
            passage = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", passage)
            if focused:
                if slug.startswith("search/"):
                    passage = passage.split("\n|", 1)[0].strip()
                else:
                    marker = "최근 확정 버킷 5개" if lang == "ko" else "Hold off on restarting a job"
                    passage = passage[passage.index(marker):].strip().rsplit("\n\n", 1)[0].strip()
            intro = ("본문만 근거로 두 문장으로 답하세요." if lang == "ko"
                     else "Answer in two sentences based only on the passage.")
            prompt = "\n\n".join([intro, passage, question])
            yield slug, lang, prompt, hashlib.sha256(prompt.encode()).hexdigest()


def fetch(route, req=None):
    data = json.dumps(req).encode() if req else None
    with urlopen(Request(host + route, data, {"Content-Type": "application/json"}), timeout=160) as r:
        return json.load(r)


if __name__ == "__main__":
    focused = "--focused" in sys.argv
    if focused:
        sys.argv.remove("--focused")
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B reading.py [--focused] [--capture]")
    weights = set()
    for n in (1, 2):
        path = here / (("focused" if focused else "reading") + f"{n}.jsonl")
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
