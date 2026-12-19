# Counterchecks for the Security series

These are small, synthetic, offline checks. Each two-digit folder follows the publication order in planning/SECURITY.md. The first exercise in each article remains a frozen historical comparison. The second exercise replays these new records. Letters restart at A. Never add the two populations.

## Reproduce

From the repository root with Python 3.12.16 and SQLite 3.55.0 on Linux x86_64, run the following in a trusted checkout. No credentials, network access, external services or third-party packages are required.

```sh
python3 -B labs/security/rechecks/replay.py
```

The runner starts two new processes. It compares the full JSON bytes from both processes and both archives, checks the labels and stops on drift. To capture a new plan in a new directory use the same command with `--record`. Existing records are never replaced. The recorded inputs include hashes of the case files. The article links pin the runner and the raw data to one commit.

## Read the evidence

- Before execution, plan.json fixes the hypothesis, inputs in fields order and two decision rules. expected.json gives the author's separate policy labels. A row is one constructed scenario, including retries. Repetition checks determinism, not statistical significance. Labels are withheld from evaluation logic. A second author did not independently adjudicate them.
- A 1 denotes the affirmative decision specified by the goal. A 0 denotes the negative. A null or ? leaves evidence unresolved. Compare the original and changed rule on the same input. One difference rejects equivalence on that input. A disagreement with a fixed policy label requires review. The flags in the first exercise and in this extension can describe different decisions.
- For predicted blocks and alerts, the target is the independently specified need for action. Count confirmed misses and false positives separately. Unknown outcomes remain separate even when the policy label is known. A rule can match its specification and still miss a violation.
- The default engine executes both predicates in SQLite using the input columns only. Missing fields use SQL NULL. Field values, logical times and failure scenarios are constructed. No vendor product or production control is exercised. Custom trial.py modules, where present, run local operations instead. Their raw JSON retains the relevant event IDs, checkpoints or ledger rows.
- In the local queue experiment, a worker thread and a barrier force the order of events. Stopping intake, grant revocation, a scheduled retry and external effects are represented by local state. This tests a possible ordering, not the frequency of a race. The file restore uses new temporary files. The audit example uses a small independent order list with one transaction per interval and a local policy table. The destination rule is a local SQL condition, not a managed SIEM rule.
- The articles and stage reviews document the meaning of each observation, reversal and limit. Report uncertainty separately from denials. No operating effectiveness, risk reduction, product comparison or capacity estimate follows from these data.
