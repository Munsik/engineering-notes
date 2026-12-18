"""Count the exact section inputs used in search/06 without making inference calls."""
import hashlib
import json
import sys
from pathlib import Path
from statistics import median
import tokenizers

root = Path(__file__).resolve().parent
corpus = root.parent / "search/retrieval-layer/corpus.json"
model = Path(sys.argv[1])
digest = hashlib.sha256(model.read_bytes()).hexdigest()
if digest != "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4":
    raise ValueError("Unexpected tokenizer revision")

result = {"tokenizers": tokenizers.__version__, "python": sys.version.split()[0],
          "model": "jinaai/jina-embeddings-v5-text-small", "revision": "dd76d535f5447ca3897a9c893fb1e612ead98192",
          "tokenizer_sha256": digest, "corpus_sha256": hashlib.sha256(corpus.read_bytes()).hexdigest(), "runs": []}
for run in range(2):
    tok = tokenizers.Tokenizer.from_file(str(model))
    tok.no_truncation()
    tok.no_padding()
    rows = []
    for s in json.loads(corpus.read_text())["sections"]:
        bare = s["text"]
        titled = f"{s['title']} > {s['heading']}\n{bare}"
        row = {"id": f"{s['doc_id']}#{s['section']}"}
        for label, content in [("bare", bare), ("title", titled)]:
            row[label] = {"words": len(content.split()), "tokens": len(tok.encode(content, add_special_tokens=False).ids)}
        rows.append(row)
    result["runs"].append(rows)
if len(rows) != 65 or result["runs"][0] != result["runs"][1]:
    raise ValueError("Check input or repeatability")
for key in ["bare", "title"]:
    counts = [r[key]["tokens"] for r in rows]
    print(key, sum(r[key]["words"] for r in rows), sum(counts), min(counts), median(counts), max(counts))
print("median paired increase", median(r["title"]["tokens"] - r["bare"]["tokens"] for r in rows))
(root/"local-tokens.json").write_text(json.dumps(result, indent=2)+"\n")
