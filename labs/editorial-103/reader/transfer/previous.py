"""Recreate the initial diagnostic with the original passages and unchanged questions."""
from collections import Counter
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import evaluate

BASE = "7add8090f0c2a3c68840812962426c80c4937969"


# Later revisions replace responses in place. Reconstruct the initial trial
# against the first committed response set, including the unchanged prompts.
SNAPSHOT = "4c48bfe47498a5c2ad25afca83e56d52322d1689"


def historic(path):
    return subprocess.check_output(["git", "show", SNAPSHOT + ":" + path.as_posix()],
                                   cwd=evaluate.probe.ROOT)


def load(name):
    path = (evaluate.HERE / name).relative_to(evaluate.probe.ROOT)
    return [json.loads(line) for line in historic(path).splitlines()]


def check():
    revised = {(r["slug"],r["lang"]) for r in load("explain-earlier.jsonl")}
    if len(revised)!=14 or len({slug for slug, lang in revised})!=7:
        raise ValueError("revision inventory")
    with TemporaryDirectory() as folder:
        dest = Path(folder)
        source = evaluate.probe.ROOT
        for row, _ in evaluate.probe.tasks():
            slug,lang = row["slug"],row["lang"]
            path = Path("src/content/docs")/("en" if lang=="en" else "")/slug
            (dest/path).parent.mkdir(parents=True,exist_ok=True)
            if (slug,lang) in revised:
                content = subprocess.check_output(["git","show",BASE+":"+path.as_posix()],cwd=source)
            else:
                content = historic(path)
            (dest/path).write_bytes(content)
        for mode in ("explain","responses"):
            before = load(mode+"-earlier.jsonl")
            current = load(mode+".jsonl")
            old = {(r["slug"],r["lang"]):r for r in before}
            if len(before)!=14 or old.keys()!=revised:
                raise ValueError(mode)
            counts = Counter()
            for (slug,lang,_,h,t),entry in zip(evaluate.tasks(mode=="explain",root=dest),current,strict=True):
                value = old.get((slug,lang),entry)
                if (value["hash"],value["model"])!=(h,entry["model"]):
                    raise ValueError((slug,lang,h))
                if mode=="explain" and value["answer"]!=evaluate.letter(value["text"]):
                    raise ValueError(value)
                counts[lang] += value["answer"]==t
            print(BASE[:7],mode,dict(counts))


def first_holdout():
    rev = "96b24c010d3c0fa99d7967128edaaed7dce02286"
    old = {r["hash"]:r for r in load("holdout-earlier.jsonl")}
    scores = Counter()
    if len(old)!=6:
        raise ValueError("Missing initial audit-log cases")
    with TemporaryDirectory() as folder:
        dest = Path(folder)
        for row, _ in evaluate.probe.tasks():
            slug,lang = row["slug"],row["lang"]
            path = Path("src/content/docs")/("en" if lang=="en" else "")/slug
            (dest/path).parent.mkdir(parents=True, exist_ok=True)
            if slug == "access/03-audit-log.md":
                data = subprocess.check_output(["git","show",rev+":"+path.as_posix()],cwd=evaluate.probe.ROOT)
            else:
                data = historic(path)
            (dest/path).write_bytes(data)
        for (slug,lang,_,h,t),entry in zip(evaluate.tasks(True, True, dest),load("holdout.jsonl"),strict=True):
            value = old.pop(h,entry)
            if (value["hash"],value["model"],value["slug"],value["lang"])!=(h,entry["model"],slug,lang):
                raise ValueError((slug,lang,h))
            if value["answer"]!=evaluate.letter(value["text"]):
                raise ValueError(value)
            scores[lang] += value["answer"]==t
        if old:
            raise ValueError("unmatched question")
        print(rev[:7],"holdout at first use",dict(scores))


if __name__=="__main__":
    check()
    first_holdout()
