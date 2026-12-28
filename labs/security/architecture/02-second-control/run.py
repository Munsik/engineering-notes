"""Collect one local run. Run twice using two different new output directories."""
from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import platform
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def stamp():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, obj):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(obj, stream, indent=2, sort_keys=True)
        stream.write("\n")


def json_lines(path, items):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for item in items:
            stream.write(json.dumps(item, sort_keys=True) + "\n")


def attempts(inputs):
    # No policy targets, original run outputs or expected receipt IDs are loaded.
    attempt = 0

    def decide(scope, group, mode, job, signals, observed, drop):
        nonlocal attempt
        attempt += 1
        first, second, down = signals
        if any(type(v) is not int or v not in (0, 1) for v in signals):
            raise ValueError("A concrete world requires three binary values")
        matched = {"first": first, "second": second, "either": first or second}[mode]
        blocked = bool(matched and not down)
        return dict(scope=scope, job=job, attempt=attempt, version=inputs["version"],
                    payload="sample-" + group + "-" + job, signals=signals,
                    visible=observed, decision="block" if blocked else "pass",
                    drop_reply=drop)

    for group, modes in inputs["rounds"].items():
        for mode in modes:
            for completion in inputs["completions"]:
                scope = f"{group}-{mode}-{completion}"
                for job, visible in inputs["cases"][group].items():
                    actual = list(visible)
                    if actual[1] is None:
                        actual[1] = completion
                    yield decide(scope, group, mode, job, actual, visible, False)
    # These are distinct hypothetical follow-on operations. Keep them out of both sets of eight.
    for job, actual, drop in inputs["recovery"]:
        yield decide("recovery", "recovery", "either", job, actual, actual, drop)


def collect(out):
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    source = {name: digest(HERE / name) for name in ("inputs.json", "run.py", "receiver.py")}
    save(out / "start.json", dict(utc=stamp(), sources=source, run=out.name,
                                   python=platform.python_version(), sqlite=sqlite3.sqlite_version,
                                   system=platform.system(), machine=platform.machine()))
    records = list(attempts(json.loads((HERE / "inputs.json").read_bytes())))
    json_lines(out / "decisions.jsonl", records)
    messages = [{key: row[key] for key in ("attempt", "scope", "job", "version", "payload", "drop_reply")}
                for row in records if row["decision"] == "pass"]
    json_lines(out / "requests.jsonl", messages)
    with TemporaryDirectory(prefix="receiver-", dir=out) as temp:
        # No socket, web server, broker, or external database. One pass over a private pipe.
        service = subprocess.run([sys.executable, "-I", "-B", str(HERE / "receiver.py")],
                                 cwd=temp, input=(out / "requests.jsonl").read_bytes(),
                                 stdout=subprocess.PIPE, timeout=60, check=True)
        with (out / "replies.jsonl").open("xb") as f:
            f.write(service.stdout)
        # The receiver has exited. Read the persisted state via a separate, read-only connection.
        uri = (Path(temp).resolve() / "receipts.sqlite").as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.execute("PRAGMA query_only=ON")
            if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Receiver ledger integrity check failed")
            db.row_factory = sqlite3.Row
            rows = db.execute("SELECT number,scope,job,version,payload,attempt FROM receipts ORDER BY number")
            json_lines(out / "receipts.jsonl", (dict(row) for row in rows))
    if any(digest(HERE / n) != h for n, h in source.items()):
        raise ValueError("Source changed during collection")
    files = {p.name: digest(p) for p in sorted(out.iterdir())}
    save(out / "complete.json", dict(utc=stamp(), integrity="ok", files=files))
    print(f"Captured {out.name}. Compare both runs with verify.py before drawing conclusions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="A new directory in an existing parent")
    options = parser.parse_args()
    collect(options.output.resolve())
