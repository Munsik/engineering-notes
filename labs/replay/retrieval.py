"""Replay public synthetic questions on two local embedding models and a local LLM."""

import json
import time
from pathlib import Path

import requests

from signals import output, req

base = "http://127.0.0.1:11434/api/"
models = ["bge-m3:latest", "embeddinggemma-2:270m"]
generator = "gemma4:latest"
fixture = json.loads(Path("../search/retrieval-layer/corpus.json").read_text())
qa = json.loads(Path("../search/context-assembly/results/ech-9.5.5.json").read_text())[
    "unit_experiment"
]["rows"]
parts = {
    x["doc_id"] + "#" + str(x["section"]): x["title"]
    + " "
    + x["heading"]
    + " "
    + x["text"]
    for x in fixture["sections"]
}
docs = {x["id"]: x["body"] for x in fixture["docs"]}
queries = fixture["queries"] + [{"q": q["q"], "relevant": []} for q in qa]


def post(path, obj):
    r = requests.post(base + path, json=obj, timeout=360)
    if not r.ok:
        raise ValueError(r.status_code, r.text[:230])
    return r.json()


def build(r):
    alias = f"replay-read-{r}"
    row = {"changes": [], "models": {}}
    indices = []
    for i, model in enumerate(models):
        idx = f"replay-search-{r}-{i}"
        t = time.monotonic()
        vectors = []
        texts = list(parts.values()) + [x["q"] for x in queries]
        for pos in range(0, len(texts), 12):
            vectors += post(
                "embed",
                {"model": model, "input": texts[pos : pos + 12], "truncate": False},
            )["embeddings"]
        dim = len(vectors[0])
        req(
            "PUT",
            idx,
            {
                "settings": {"number_of_replicas": 0},
                "mappings": {
                    "properties": {
                        "body": {"type": "text"},
                        "v": {"type": "dense_vector", "index": False, "dims": dim},
                    }
                },
            },
        )
        indices.append(idx)
        lines = []
        for (key, body), v in zip(parts.items(), vectors):
            lines.extend(
                [
                    json.dumps({"create": {"_id": key}}),
                    json.dumps({"body": body, "v": v}),
                ]
            )
        assert not req(
            "POST",
            idx + "/_bulk?refresh=true",
            data="\n".join(lines) + "\n",
            headers={"Content-Type": "application/x-ndjson"},
        )["errors"]
        info = {
            "dim": dim,
            "build_ms": round(1000 * (time.monotonic() - t), 1),
            "rows": [],
        }
        row["models"][model] = info

        def swap(src, dst):
            actions = ([{"remove": {"index": src, "alias": alias}}] if src else []) + [
                {"add": {"index": dst, "alias": alias}}
            ]
            t = time.monotonic()
            ok = req("POST", "_aliases", {"actions": actions})["acknowledged"]
            ms = round(1000 * (time.monotonic() - t), 2)
            count = req("GET", alias + "/_count")["count"]
            row["changes"].append([dst, ok, ms, count])

        swap(indices[i - 1] if i else None, idx)
        for q, v in zip(queries, vectors[len(parts) :]):

            def search(query):
                a = req(
                    "POST",
                    alias + "/_search?request_cache=false",
                    {"size": 10, "_source": False, "query": query},
                )
                assert not a["timed_out"] and not a["_shards"]["failed"]
                return [x["_id"] for x in a["hits"]["hits"]]

            lex = search({"match": {"body": q["q"]}})
            vec = search(
                {
                    "script_score": {
                        "query": {"match_all": {}},
                        "script": {
                            "source": "cosineSimilarity(params.q, 'v')+1.0",
                            "params": {"q": v},
                        },
                    }
                }
            )
            fused = sorted(
                dict.fromkeys(lex + vec),
                key=lambda k: -sum(1 / (61 + l.index(k)) for l in [lex, vec] if k in l),
            )
            info["rows"].append(
                {
                    "q": q["q"],
                    "gold": q["relevant"],
                    "lex": lex,
                    "vec": vec,
                    "rrf": fused[:10],
                }
            )
        print(r, model, dim, info["build_ms"])
    swap(indices[1], indices[0])
    output("rank" + str(r), row)
    for idx in indices:
        req("DELETE", idx)


def answer(r):
    rows = []
    ranks = json.loads(Path(f"results/rank{r}.json").read_text())["models"][models[0]][
        "rows"
    ][36:]
    for i, (q, rank) in enumerate(zip(qa, ranks)):
        for n in [1, 3, 10, 0] if r == 1 else [0, 10, 3, 1]:
            ids = rank["rrf"][:n] if n else [rank["rrf"][0].split("#")[0]]
            ctx = "\n".join(
                "[" + key + "] " + (parts if n else docs)[key] for key in ids
            )
            prompt = (
                "아래 사내 문서만 사용해 질문에 한국어 한 문장으로 답하세요. 근거 ID를 붙이세요. 근거가 없으면 문서에서 찾지 못했습니다 라고만 답하세요.\n"
                + ctx
                + "\n질문: "
                + q["q"]
            )
            result = post(
                "chat",
                {
                    "model": generator,
                    "messages": [{"role": "user", "content": prompt}],
                    "stream": False,
                    "think": False,
                    "options": {
                        "temperature": 0,
                        "seed": 17,
                        "num_ctx": 8192,
                        "num_predict": 96,
                    },
                },
            )
            text = result["message"]["content"]
            a = {
                "q": q["q"],
                "n": n,
                "ids": ids,
                "answer": text,
                "expected": q["fact"],
                "hit": q["fact"].replace(" ", "") in text.replace(" ", ""),
                "ms": round(result["total_duration"] / 1e6, 1),
                "in": result.get("prompt_eval_count"),
                "stop": result.get("done_reason"),
            }
            print(r, i, n, a["ms"], a["hit"])
            rows.append(a)
            output("answer" + str(r), rows)


if __name__ == "__main__":
    assert req("GET", "")["cluster_name"] == "replay-ad"
    output(
        "models",
        {
            "version": requests.get(base + "version").json(),
            "digests": {
                m["name"]: m["digest"]
                for m in requests.get(base + "tags").json()["models"]
                if m["name"] in models + [generator]
            },
        },
    )
    for r in (1, 2):
        build(r)
    for r in (1, 2):
        answer(r)
