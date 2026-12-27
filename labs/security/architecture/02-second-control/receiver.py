"""Offline receiver. Read one request per line on stdin, acknowledge only after commit."""
from contextlib import closing
from pathlib import Path
import json
import sqlite3
import sys


def main():
    # The parent process starts this service with a new, empty working directory.
    ledger = Path("receipts.sqlite")
    if ledger.exists():
        raise ValueError("A fresh receiver database is required")
    with closing(sqlite3.connect(ledger)) as db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("""CREATE TABLE receipts (
            number INTEGER PRIMARY KEY,
            scope TEXT NOT NULL,
            job TEXT NOT NULL,
            version TEXT NOT NULL,
            payload TEXT NOT NULL,
            attempt INTEGER NOT NULL UNIQUE,
            UNIQUE(scope, job, version)
        )""")
        for line in sys.stdin.buffer:
            msg = json.loads(line)
            if set(msg) != {"scope", "job", "version", "payload", "attempt", "drop_reply"}:
                raise ValueError("Unexpected message fields")
            identity = (msg["scope"], msg["job"], msg["version"])
            with db:
                write = db.execute(
                    """INSERT INTO receipts(scope,job,version,payload,attempt)
                       VALUES (?,?,?,?,?) ON CONFLICT(scope,job,version) DO NOTHING""",
                    (*identity, msg["payload"], msg["attempt"]))
                number, payload = db.execute(
                    "SELECT number,payload FROM receipts WHERE scope=? AND job=? AND version=?",
                    identity).fetchone()
                if payload != msg["payload"]:
                    raise ValueError("One operation ID cannot represent two payloads")
                created = write.rowcount == 1
            # The commit is complete. The no-reply case deliberately leaves no stdout record.
            if not msg["drop_reply"]:
                result = {"attempt": msg["attempt"], "number": number,
                          "status": "stored" if created else "duplicate"}
                print(json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
