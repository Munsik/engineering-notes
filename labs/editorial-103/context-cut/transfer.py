"""Repeat the two articles' archived transfer questions. No grading or table edits."""
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "reader/transfer"))
import evaluate

selected = ("search/07-context-assembly.md", "ml/anomaly-detection/08-hands-on-lab.md")
original = evaluate.tasks


def subset(*args):
    yield from (item for item in original(*args) if item[0] in selected)


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B transfer.py [--capture]")
    evaluate.tasks = subset
    for explain, holdout, name in [(False, False, "short"), (False, True, "extra"),
                                   (True, False, "why"), (True, True, "extra-why")]:
        for n in (1, 2):
            path = here / f"{name}{n}.jsonl"
            if sys.argv[1:]:
                if path.exists():
                    raise FileExistsError(path)
                evaluate.run(path, explain, holdout)
            rows = map(json.loads, path.read_text().splitlines())
            for (slug, lang, _, digest, expected), row in zip(subset(explain, holdout), rows, strict=True):
                assert (slug, lang, digest) == (row["slug"], row["lang"], row["hash"])
                print(name, n, slug.split("/")[0], lang, expected, row["answer"])
