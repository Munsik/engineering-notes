# Agent authorization and local receipts

[한국어](README.ko.md) · [Plan and exclusions](PLAN.md)

This supplementary, offline exercise separates the right decision under a sample policy, the decision a rule actually returned and what an in-memory SQLite database recorded. It makes no network calls. No email is sent and no money moves. The other exercises and their identifiers are independent.

1. Read the [inputs](inputs.py), [reference decisions](expected.json) and [runner](run.py). Keep the inputs and criteria unchanged after capture.
2. From this directory use Python 3.12 or newer with the SQLite standard library and assertions enabled. Use new paths for each run.

```sh
out=$(mktemp -d)
python3 -B run.py "$out/one.json"
python3 -B run.py "$out/two.json"
python3 -B verify.py "$out/one.json" "$out/two.json"
```

The two files must come from separate processes on the same runtime. The verifier includes runtime and source fingerprints in the comparison. It cannot establish independence from identical bytes alone. The runner refuses to overwrite an existing output.

- Read each string in case order A onward. A means permit the action, D means decline it, R means seek a fresh approval and H means hold for missing evidence. A letter in a receipt string is a case identifier, not a decision. Compare baseline and full separately.
- In 01–04 the local receipt records a proposed action, its target and applicable payload. An empty receipt can also result from an unavailable destination. The same employee permission does not establish employee identity.
- In 05 the action is issuing a local confirmation. The ledger fixtures represent constructed postings. The two additional variants test the agent message and the original linked count rule. The full rule also checks the amount and pending work. None of these actions credits a customer. In 06 use [the separate worker trial](../../rechecks/34/trial.py) to inspect a controlled queue checkpoint.
