"""Separate local completion test with one changed section. No live retrieval."""
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

here = Path(__file__).resolve().parent
corpus = json.loads((here.parents[1] / "search/retrieval-layer/corpus.json").read_text())
sections = {s["section"]: s for s in corpus["sections"] if s["doc_id"] == "db-access"}
questions = ["운영 DB에서 데이터 좀 조회해야 합니다", "운영 DB에서 데이터 좀 조회해야 합니다. 기본 승인 시간은 몇 시간인가요?"]
host = "http://127.0.0.1:11434/api/"
model = "gemma4:latest"
options = dict(temperature=0, seed=37, num_ctx=4096, num_predict=240)


def fetch(route, data=None):
    body = json.dumps(data).encode() if data else None
    with urlopen(Request(host + route, body, {"Content-Type": "application/json"}), timeout=180) as r:
        return json.load(r)


def build(q, ids):
    rows = []
    for i in ids:
        s = sections[i]
        rows.append(f"[db-access#{i}] {s['title']} > {s['heading']} (갱신 {s['updated']})\n{s['text']}")
    ctx = "\n\n".join(rows)
    p = '아래 사내 문서만 근거로 질문에 한국어로 짧게 답하세요. 답 끝에 근거 문서 ID를 [문서ID] 형식으로 적으세요. 문서에 답이 없으면 "문서에서 찾지 못했습니다"라고만 답하세요.'
    return f"{p}\n\n# 문서\n{ctx}\n\n# 질문\n{q}"


if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--capture"])
    cases = [(q, ids) for q in questions for ids in ([3, 1, 4], [3, 1, 4, 2])]
    weights = set()
    for n in (1, 2):
        path = here / f"context{n}.jsonl"
        ordered = cases if n == 1 else cases[::-1]
        if sys.argv[1:]:
            digest = next(m["digest"] for m in fetch("tags")["models"] if m["name"] == model)
            with path.open("x") as out:
                for q, ids in ordered:
                    prompt = build(q, ids)
                    result = fetch("generate", dict(prompt=prompt, model=model, options=options, stream=False, think=False))
                    print(json.dumps(dict(model=digest, question=q, ids=ids,
                          sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                          answer=result["response"], stop=result["done_reason"]), ensure_ascii=False), file=out, flush=True)
        for (q, ids), row in zip(ordered, map(json.loads, path.read_text().splitlines()), strict=True):
            assert row["question"] == q and row["ids"] == ids
            assert row["sha256"] == hashlib.sha256(build(q, ids).encode()).hexdigest()
            weights.add(row["model"])
            print(n, questions.index(q), len(ids), row["stop"], row["answer"])
    assert len(weights) == 1
