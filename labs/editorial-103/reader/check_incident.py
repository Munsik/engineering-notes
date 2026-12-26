"""Reconstruct only the Operations 09/10 excerpts and compare stored prompt digests."""
import csv
from collections import Counter
import hashlib
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
FIRST = "b97f603f963ea2dd128c3cf962df8966cc30a674"
RETEST = "4c4e708cc9e57ece22ba87996947eab07ae3c1ff"
PASSAGES = {
    "http-success": ("09-offline-diagnostics", "## HTTP 성공률이 더 높은데 replica가 없는 경우",
                     "## A higher HTTP success rate with a missing replica"),
    "search-ids": ("10-incident-runbook", "### 녹색으로 돌아온 뒤에도 문서가 한 건인 이유",
                   "### Why only one document appeared after health returned to green"),
}


def prompt(row):
    key = row["section"]
    revision = RETEST if key.endswith("-retest") else FIRST
    slug, ko, en = PASSAGES[key.removesuffix("-retest")]
    english = row["language"] == "en"
    path = "src/content/docs/" + ("en/" if english else "") + "operations/" + slug + ".md"
    raw = subprocess.check_output(["git", "show", revision + ":" + path], cwd=ROOT).decode()
    end = "\n[Return to the key takeaway]" if english else "\n[핵심 판단으로"
    excerpt = raw.split((en if english else ko) + "\n", 1)[1].split(end, 1)[0].strip()
    excerpt = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", excerpt)
    return "\n\n".join([row["instruction"], excerpt, row["question"]])


if __name__ == "__main__":
    with (ROOT / "planning/reviews/evidence-103/section-questions.tsv").open() as f:
        records = [r for r in csv.DictReader(f, delimiter="\t")
                   if r["article"] in {"operations/09", "operations/10"}
                   and r["section"].removesuffix("-retest") in PASSAGES]
    first = {}
    counts = Counter()
    seen = set()
    for row in records:
        key = (row["article"], row["language"], row["question"])
        if (key, row["section"]) in seen:
            raise ValueError("Duplicate observation")
        seen.add((key, row["section"]))
        if row["section"].endswith("-retest"):
            if first[key] != row["expected"]:
                raise ValueError("Changed reference answer")
        else:
            first[key] = row["expected"]
        if hashlib.sha256(prompt(row).encode()).hexdigest() != row["prompt_sha256"]:
            raise ValueError(key)
        counts[row["section"], row["expected"] == row["observed"]] += 1
    if len(first) != 12 or len(records) != 18:
        raise ValueError("Incomplete record")
    print("Recorded model agreement by passage and match", dict(counts))
