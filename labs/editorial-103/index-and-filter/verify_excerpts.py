"""Reconstruct the 12 model inputs. Check provenance without grading the articles."""
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "planning/reviews/evidence-103"
REV = "1128371d5c016325279ee1bbe55f43ccb02ec974"
SAMPLES = {
    "section53-search": ("search/03-esql.md", 6, "[여러 index]", "When you [search multiple indices]"),
    "section53-scoped": ("ml/anomaly-detection/05-noise-and-exceptions.md", 4,
                          "[필터 목록 하나를", "[Multiple jobs can use"),
}


def excerpt(path, start, length):
    raw = subprocess.check_output(["git", "show", REV + ":" + path], cwd=ROOT).decode()
    passage = "\n\n".join(raw[raw.index(start):].split("\n\n", length)[:-1])
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", passage)


def verify():
    with (EVIDENCE / "section-questions.tsv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for key, (slug, length, ko, en) in SAMPLES.items():
        prompts = [x for x in rows if x["section"] == key]
        captured = (EVIDENCE / (key + "-reader.jsonl")).read_text(encoding="utf-8")
        if len(prompts) != 6:
            raise ValueError(key)
        for i, (q, row) in enumerate(zip(prompts, map(json.loads, captured.splitlines()), strict=True)):
            lang, prefix, start = ("en", "en/", en) if i % 2 else ("ko", "", ko)
            body = excerpt("src/content/docs/" + prefix + slug, start, length)
            prompt = "\n\n".join((q["instruction"], body, q["question"]))
            digest = hashlib.sha256(prompt.encode()).hexdigest()
            if not (q["prompt_sha256"] == digest == row["prompt_sha256"]
                    and q["language"] == lang == row["language"]
                    and q["model_digest"] == row["model"] and row["stop"] == "stop"
                    and row["article"] == i // 2 + 1
                    and row["text"].splitlines()[-1].strip(" .*") == q["observed"]):
                raise ValueError((key, i))
        print(key, len(prompts), "model inputs and output labels checked")


if __name__ == "__main__":
    verify()
