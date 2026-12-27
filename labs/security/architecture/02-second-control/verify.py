"""Read and compare two completed runs offline. No calls to collection or receiver code."""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import argparse
import json

HERE = Path(__file__).resolve().parent
LOGS = ("decisions.jsonl", "requests.jsonl", "replies.jsonl", "receipts.jsonl")
JOB_FIELDS = ("attempt", "scope", "job", "version", "payload")
CASES = "ABCDEFGH"


def check(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def identical(a, b, what):
    # Keep booleans, integers and null distinct.
    check(json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True), what)


def original_inputs(sec, inputs, expected):
    files = {
        "decisions/21-second-control/plan.json": "43c60a03420f18c6cb5a80be6737efed1d04a13c51052252b62c8b93e70467d1",
        "rechecks/21/plan.json": "5508b47e1ae728a830f1eb91841538dc9ce4519268d0025747c6c52f8570f592",
        "rechecks/21/expected.json": "697bc1e8d689cd47bb217f53d88292faa3d0ceac9cbdb27eec8682732dabbd8a",
    }
    for name, value in files.items():
        check(digest(sec / name) == value, "Different source: " + name)
    first, extra, labels = [read(sec / name) for name in files]
    identical(first["inputs"], inputs["cases"]["initial"], "Initial inputs")
    identical(extra["cases"], inputs["cases"]["additional"], "Additional inputs")
    identical(extra["fields"], inputs["fields"], "Column order")
    check(first["fields"] == ["first_hit", "second_hit", "down"], "Initial columns")
    check("".join(first["answers"][k] for k in CASES) == expected["visible_rule"]["initial"]["either"],
          "Initial reference is the expected combined outcome")
    check("".join(labels[k] for k in CASES) == expected["business_block"]["additional"],
          "Additional reference is business policy")


def inspect(folder, inputs, expected):
    manifest = read(folder / "complete.json")
    start = read(folder / "start.json")
    files = set(LOGS) | {"start.json"}
    check(set(p.name for p in folder.iterdir()) == files | {"complete.json"}, "Incomplete run or extra files")
    check(set(manifest["files"]) == files and manifest["integrity"] == "ok", "Manifest")
    check(start["run"] == folder.name and datetime.fromisoformat(manifest["utc"]) >= datetime.fromisoformat(start["utc"]),
          "Run identity and times")
    check(set(start["sources"]) == {"inputs.json", "run.py", "receiver.py"}, "Collection sources")
    for name, value in start["sources"].items():
        check(digest(HERE / name) == value, "Source changed: " + name)
    for name, value in manifest["files"].items():
        check(digest(folder / name) == value, "Changed output: " + name)
    decisions, requests, replies, receipts = [rows(folder / name) for name in LOGS]
    check(len(decisions) == expected["attempts"] == 86, "Attempts")
    check(len(requests) == expected["submitted"] == 49, "Submitted messages")
    check(len(replies) == expected["replies"] == 48, "Acknowledgements")
    check(len(receipts) == expected["receipts"] == 48, "Persisted rows")
    check(len({(r["scope"], r["job"], r["version"]) for r in receipts}) == len(receipts),
          "Duplicate job in the ledger")
    check([r["number"] for r in receipts] == list(range(1, 49)), "Receipt sequence")
    check(expected["order"] == CASES and inputs["version"] == "v1", "Cases or revision")
    check(expected["business_block"] == {"initial": "11111111", "additional": "11111001"},
          "Business ledger, separate from branch predictions")
    scopes = [f"{group}-{mode}-{world}" for group, modes in
              (("initial", ("first", "second", "either")), ("additional", ("first", "either")))
              for mode in modes for world in (0, 1)]
    check(list(expected["new_receipts"]) == scopes + ["recovery"], "Expected scopes and order")
    expected_decisions, expected_requests, expected_replies, expected_receipts = [], [], [], []
    def compare_next(scope, group, job, visible, signals, answer, number=None):
        i = len(expected_decisions) + 1
        identity = dict(attempt=i, scope=scope, job=job, version="v1", payload=f"sample-{group}-{job}")
        message = dict(identity, drop_reply=answer == "no_reply")
        expected_decisions.append(dict(message, signals=signals, visible=visible,
                                       decision="block" if answer == "blocked" else "pass"))
        if answer == "blocked":
            check(number is None, "Blocked job has receipt")
            return
        expected_requests.append(message)
        if answer != "duplicate":
            n = len(expected_receipts) + 1
            check(number is None or number == n, "Unexpected new receipt number")
            number = n
            expected_receipts.append(dict(identity, number=n))
        else:
            check(any(r["number"] == number and r["scope"] == scope and r["job"] == job
                      and r["version"] == "v1" for r in expected_receipts), "Missing original operation")
        if answer != "no_reply":
            expected_replies.append(dict(attempt=i, number=number, status=answer))
    for scope in scopes:
        group, mode, world = scope.split("-")
        for job in CASES:
            seen = inputs["cases"][group][job]
            concrete = [int(world) if value is None else value for value in seen]
            answer = "stored" if job in expected["new_receipts"][scope] else "blocked"
            compare_next(scope, group, job, seen, concrete, answer)
    check(len(inputs["recovery"]) == len(expected["recovery"]) == 6, "Recovery cases")
    for row, target in zip(inputs["recovery"], expected["recovery"], strict=True):
        job, facts, suppress = row
        key, answer, n = target
        check(job == key and suppress is (answer == "no_reply"), "Recovery pairing")
        compare_next("recovery", "recovery", job, facts, facts, answer, n)
    for held, wanted, what in zip((decisions, requests, replies, receipts),
                                  (expected_decisions, expected_requests, expected_replies, expected_receipts),
                                  LOGS, strict=True):
        identical(held, wanted, "Record mismatch: " + what)
    for scope in scopes + ["recovery"]:
        actual = "".join(r["job"] for r in receipts if r["scope"] == scope)
        check(actual == expected["new_receipts"][scope], "Wrong ID set: " + scope)
    # Recover only the conclusion warranted by the visible evidence. If the two
    # possible worlds disagree, receipt or non-receipt remains undetermined.
    report = {}
    for group, modes in expected["visible_rule"].items():
        for mode, target in modes.items():
            branch = group + "-" + mode
            pairs = [{r["job"] for r in receipts if r["scope"] == f"{branch}-{world}"}
                     for world in (0, 1)]
            definite = pairs[0] & pairs[1]
            uncertain = pairs[0] ^ pairs[1]
            blocked = set(CASES) - (pairs[0] | pairs[1])
            reconstructed = "".join("?" if k in uncertain else "0" if k in definite else "1" for k in CASES)
            check(reconstructed == target, "Visible reference mismatch: " + branch)
            policy = dict(zip(CASES, expected["business_block"][group], strict=True))
            violations = {k for k in CASES if policy[k] == "1"}
            summary = {"blocked_required": blocked & violations, "stored_in_violation": definite & violations,
                       "blocked_in_error": blocked - violations, "stored_permitted": definite - violations,
                       "unresolved": uncertain}
            report[branch] = {k: "".join(sorted(v)) for k, v in summary.items()}
    identical(report["additional-either"],
              {"blocked_required": "ABC", "stored_in_violation": "DE", "blocked_in_error": "F",
               "stored_permitted": "G", "unresolved": "H"}, "Additional policy results")
    return start, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--security-root", type=Path, help="Optional existing labs/security to compare pinned plans")
    args = parser.parse_args()
    first, second = args.first.resolve(), args.second.resolve()
    check(first != second, "Two different runs are required")
    inputs = read(HERE / "inputs.json")
    expected = read(HERE / "expected.json")
    if args.security_root is not None:
        original_inputs(args.security_root, inputs, expected)
    a, first_report = inspect(first, inputs, expected)
    b, second_report = inspect(second, inputs, expected)
    check(a["utc"] != b["utc"] and a["run"] != b["run"], "Distinct collection starts required")
    for field in ("python", "sqlite", "system", "machine", "sources"):
        check(a[field] == b[field], "Changed run condition: " + field)
    for name in LOGS:
        check((first / name).read_bytes() == (second / name).read_bytes(), "Inter-run difference: " + name)
    identical(first_report, second_report, "Different summaries")
    print(json.dumps({"business_review": first_report, "runs": 2, "log_differences": 0,
                      "original_plans_checked": args.security_root is not None,
                      "recovery": expected["recovery"],
                      "sha256": {k: digest(first / k) for k in LOGS}}, indent=2))


if __name__ == "__main__":
    main()
