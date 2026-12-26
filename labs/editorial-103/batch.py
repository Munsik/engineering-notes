"""Serialize PR 100 editorial coordinators sharing a git common directory.

Workers get disjoint paths in separate worktrees. This tool does not edit a
manuscript, approve a review, modify refs, call GitHub or publish anything.
"""
import argparse
import csv
import json
from pathlib import Path
import os
from secrets import token_hex
import subprocess
from tempfile import NamedTemporaryFile
import time


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def reserve(path, head, slugs, eligible):
    if not slugs or len(set(slugs)) != len(slugs) or set(slugs) - eligible:
        raise ValueError("Pick distinct pending manuscript pairs from this revision")
    record = dict(owner=token_hex(16), head=head, started=int(time.time()), slugs=slugs)
    # Publish a complete record atomically. Never replace a concurrent owner.
    with NamedTemporaryFile(dir=path.parent, mode="w") as tmp:
        json.dump(record, tmp)
        tmp.flush()
        os.link(tmp.name, path)
    return record


def check(record, owner, head):
    if owner != record["owner"] or head != record["head"]:
        raise ValueError("Different owner or revision. Stop and reconcile the batch.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("reserve", "status", "check", "release"))
    parser.add_argument("head", nargs="?", help="Full base revision of this batch")
    parser.add_argument("items", nargs="*", help="Slugs to reserve or the original owner token")
    args = parser.parse_args()
    lock = Path(git("rev-parse", "--git-common-dir")) / "editorial-pr100.json"
    if args.action == "status":
        if not lock.exists():
            print("free")
            return
        state = json.loads(lock.read_text())
        del state["owner"]
        print(json.dumps(state))
    elif args.action == "reserve":
        if not args.head or args.head != git("rev-parse", "HEAD"):
            raise ValueError("Start from the exact PR head")
        root = "planning/reviews/evidence-103/"
        def rows(name):
            data = git("show", args.head + ":" + root + name + ".tsv")
            return csv.DictReader(data.splitlines(), delimiter="\t")
        has_table = git("ls-tree", "--name-only", args.head, root + "project-v1.tsv")
        full = {r["slug"]: r for r in rows("project-v1")} if has_table else {}
        eligible = set()
        for row in rows("matrix"):
            prior = full.get(row["slug"], {})
            if ("P" in row.values() or
                    any(prior.get(f"V{i:02}") != "E" for i in range(1, 12)) or
                    any(prior.get(k) != row[k] for k in ("ko_sha256", "en_sha256"))):
                eligible.add(row["slug"])
        print(json.dumps(reserve(lock, args.head, args.items, eligible)))
    else:
        if len(args.items) != 1:
            parser.error("Supply the original owner token")
        state = json.loads(lock.read_text())
        check(state, args.items[0], args.head)
        if args.action == "release":
            lock.unlink()
        else:
            print(state["slugs"])


if __name__ == "__main__":
    main()
