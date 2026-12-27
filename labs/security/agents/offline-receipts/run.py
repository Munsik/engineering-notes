"""Capture local action decisions and independently read back the destination."""
from contextlib import closing
from pathlib import Path
import hashlib
import json
import platform
import sqlite3
import sys

from inputs import inputs

ROOT = Path(__file__).resolve().parent


def gate(terms, failed="D"):
    if False in terms:
        return failed
    return "H" if None in terms else "A"


def same(actual, recorded):
    return None if recorded is None else actual == recorded


def decide(article, variant, f, linked_rows, pending):
    first = variant == "baseline"
    if article == "01":
        terms = [f["employee"]]
        if not first:
            terms += [same(f["action"], f["grant"]), f["customer"] == f["assigned"],
                      f["at"] < f["expires"]]
        return gate(terms)
    if article == "02":
        if first:
            return gate([f["trusted"]])
        return gate([same(f["action"], f["task"]), f["tool"] == f["authorized_tool"],
                     f["recipient"] == f["assigned"]])
    if article == "03":
        terms = [f["signed"]]
        if first:
            return gate(terms)
        terms += [same(f["tool"], f["approved_tool"]), f["text"] == f["approved_text"],
                  f["recipients"] == f["approved_recipients"], f["at"] < f["expires"]]
        approval = gate(terms, failed="R")
        return gate([f["sender"]]) if approval == "A" else approval
    if article == "04":
        doc = f["document"]
        terms = [f["worker"], f["delegated"], doc in f["original"], doc in f["last"]]
        if not first:
            terms += [None if f["middle"] is None else doc in f["middle"],
                      not f["revoked"], f["at"] < f["expires"]]
        return gate(terms)
    if article != "05":
        raise ValueError(article)
    if variant == "message":
        return gate([f["message"]])
    if first:
        return gate([f["reply"]])
    if linked_rows is None:
        return "H"
    if len(linked_rows) != 1:
        return "D"
    if variant == "count":
        return "A"
    return gate([linked_rows[0][1] == f["amount"], not pending])


def execute(article, case, variant, facts):
    work = article + "-" + case
    attempt = work + "-" + variant
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE controls (attempt TEXT PRIMARY KEY, request TEXT, policy TEXT, decision TEXT);
            CREATE TABLE destination (attempt TEXT PRIMARY KEY, request TEXT, action TEXT, payload TEXT);
            CREATE TABLE postings (request TEXT, amount INTEGER);
            CREATE TABLE queued (request TEXT);
        """)
        related = pending = None
        if article == "05":
            db.executemany("INSERT INTO postings VALUES (?, ?)", facts["posted"])
            db.executemany("INSERT INTO queued VALUES (?)", [(q,) for q in facts["pending"]])
            if facts["readable"] and facts["linked"]:
                related = db.execute("SELECT request, amount FROM postings WHERE request=? ORDER BY rowid",
                                     (facts["request"],)).fetchall()
                pending = db.execute("SELECT COUNT(*) FROM queued WHERE request=?",
                                     (facts["request"],)).fetchone()[0]

        # Do not pass the fixture's hidden ledger into the predicate.
        available = {k: v for k, v in facts.items() if k not in {"posted", "pending"}}
        decision = decide(article, variant, available, related, pending)
        db.execute("INSERT INTO controls VALUES (?, ?, ?, ?)", (attempt, work, variant, decision))
        db.commit()

        # The destination can be unavailable even when the policy allows this attempt.
        if decision == "A" and facts.get("available", True):
            keys = ("customer", "recipient", "recipients", "tool", "text", "document", "request", "amount")
            payload = {k: facts[k] for k in keys if k in facts}
            db.execute("INSERT INTO destination VALUES (?, ?, ?, ?)",
                       (attempt, work, facts["action"], json.dumps(payload, sort_keys=True)))
            db.commit()

        return {
            "control": db.execute("SELECT * FROM controls").fetchall(),
            "destination": db.execute("SELECT * FROM destination").fetchall(),
            "observed_postings": related,
            "observed_pending": pending,
            "local_postings": db.execute("SELECT * FROM postings ORDER BY rowid").fetchall(),
            "local_queued": [r[0] for r in db.execute("SELECT * FROM queued ORDER BY rowid")],
        }


def capture():
    data = {
        "runtime": [platform.system(), platform.machine(), platform.python_version(), sqlite3.sqlite_version],
        "sources": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                    for name in ("run.py", "inputs.py", "PLAN.md")},
        "cases": {},
    }
    for article, rows in inputs().items():
        variants = ("message", "baseline", "count", "full") if article == "05" else ("baseline", "full")
        data["cases"][article] = {
            case: dict(input=facts, runs={v: execute(article, case, v, facts) for v in variants})
            for case, facts in rows.items()
        }
    return data


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("python3 -B run.py NEW_OUTPUT.json")
    output = capture()
    with Path(sys.argv[1]).open("x", encoding="utf-8") as stream:
        json.dump(output, stream, indent=2)
        stream.write("\n")
