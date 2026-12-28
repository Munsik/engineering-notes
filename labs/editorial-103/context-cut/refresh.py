"""Refresh changed prompts only. Run from repo root after transfer.py."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
reader = here.parent / "reader"
sys.path.insert(0, str(reader))
import probe

slugs = {"search/07-context-assembly.md", "ml/anomaly-detection/08-hands-on-lab.md"}


def update(path, records):
    rows = list(map(json.loads, path.read_text().splitlines()))
    if not records:
        return
    key = "hash" if "hash" in records[0] else "prompt_sha256"
    field = "model" if key == "hash" else "model_digest"
    assert {row[field] for row in rows} == {row[field] for row in records}
    target = [i for i, row in enumerate(rows) if row["slug"] in slugs]
    for i, item in zip(target, records, strict=True):
        assert (rows[i]["slug"], rows[i]["lang"]) == (item["slug"], item["lang"])
        if rows[i][key] != item[key]:
            rows[i] = item
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] != ["--capture"]:
        raise SystemExit("Run refresh.py --capture in a clean copy of the review checkout")
    for name, raw in (("responses", "short1"), ("explain", "why1"), ("holdout", "extra-why1")):
        update(reader / "transfer" / (name + ".jsonl"),
               list(map(json.loads, (here / (raw + ".jsonl")).read_text().splitlines())))
    for name in ("challenge", "after"):
        path = reader / (name + ".jsonl")
        old = list(map(json.loads, path.read_text().splitlines()))
        hashes = {row["prompt_sha256"] for row in old}
        temp = here / (name + ".tmp")
        with temp.open("x") as out:
            for task, _ in probe.tasks():
                if task["slug"] not in slugs or task["prompt_sha256"] in hashes:
                    print(json.dumps(task), file=out)
        probe.run(temp, name == "challenge")
        rows = [row for row in map(json.loads, temp.read_text().splitlines()) if "answer" in row]
        update(path, rows)
        temp.unlink()
        print(name, [row["answer"] for row in rows])
