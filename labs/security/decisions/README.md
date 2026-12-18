# Security decision exercises

Each numbered directory holds one synthetic decision problem. The prefix is the writing order in [the plan](../../../planning/SECURITY.md). Use [the Korean hub](../../../src/content/docs/security/index.md) or [the English hub](../../../src/content/docs/en/security/index.md) for the walkthroughs.

## Protocol

Each plan fixes a policy, named inputs in field order, alternative predicates and the editorial reference decision before execution. The first rule is the baseline. The unit is one labeled scenario under one rule. A retry, restored record or alternative observation is its own snapshot. Do not treat related snapshots as independent transactions. One disagreement, including an unresolved decision silently converted to a definite one, suffices to reject equivalence on these inputs.

Run from this directory on Linux x86_64 using Python 3.12.16 and SQLite 3.55.0 (standard library, in-memory database). Times are logical inputs. No credentials, external services or products are exercised. The plan files are code. Inspect predicates before executing local modifications.

```sh
case_dir=03-path-length
tmp=$(mktemp -d)
python3 run.py "$case_dir" "$tmp/a" "$tmp/b"
diff -ru "$case_dir/run1" "$tmp/a"
diff -ru "$case_dir/run2" "$tmp/b"
for d in [0-9][0-9]-*/; do
  python3 run.py --verify "$d" "${d}run1" "${d}run2"
done
```

The first command pair creates fresh output. The loop checks stored pairs, input digests and reference disagreements without re-executing predicates. Each run writes observations.csv with case, rule and decision. The first label in each language denotes 1, the second 0, and ? means unknown. SQL NULL denotes missing evidence. A decisive false operand can settle AND even when another operand is missing. A decisive true operand can settle OR. See [SQLite expressions, section 2](https://sqlite.org/lang_expr.html#operators_and_parse_affecting_attributes).

The scorer reads the answer key after each run. SQL has no answer column. The author chose both the rules and the key, so agreement tests internal consistency only. No operational success rate, prevalence, timing, authorization guarantee or comparative product performance can be inferred. See the review notes in planning/reviews for reversals and missing evidence. The browser compares frozen results and never sends a request to a protected service.

For the browser check, serve the production build at http://127.0.0.1:4719/engineering-notes/ as in the existing detection lab. From the repository root run `node labs/security/decisions/browser.cjs` with playwright-core on NODE_PATH and Chrome installed or CHROME_PATH set. Optional numeric arguments select an inclusive range such as 3 8. Set SECURITY_SHOTS to an existing directory to save mobile previews.

## Reproduce all 34 comparisons

From this directory, run `python3 -B verify.py`. The verifier runs each plan twice in fresh temporary directories and compares both observations and SHA-256 digests with the recorded pairs. It checks the complete case × rule grid per article. It also runs the [isolated file restore](35-restore-test/README.md) twice and compares its separate CSVs.

The browser shows one short explanation per predicate from [criteria.mjs](../../../public/labs/security-decisions/criteria.mjs). Update both languages in plan order when a predicate changes. The browser test checks the language and distinct explanations, compares the selected explanation before and after revealing a decision, and checks the stored data against observations. Review meaning separately against plan.json.
