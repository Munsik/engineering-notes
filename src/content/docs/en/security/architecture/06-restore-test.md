---
title: "Does a successful backup mean you can recover?"
description: "Restore a backup and test for missing transactions, incorrect balances and failed new writes."
translatedFrom: fb81a67ed42dfd1ff3f04e849c8e192460bb9e45
head:
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/recheck.mjs
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/compare.mjs
  - tag: link
    attrs:
      rel: stylesheet
      href: /engineering-notes/labs/security-decisions/compare.css
sidebar:
  label: "06. Does a successful backup mean you can recover?"
  order: 6
related:
  - security/architecture/04-outage-policy
  - security/assurance/01-enforcement-proof
---

Last night’s backup succeeded. The restored database opens. Can the business reopen if the last transaction is missing or a new order cannot be recorded?

[Try the cases](#decision-35) · [Follow-up exercise](#recheck-35) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/plan.json)

## Conditions for the exercise

<section id="decision-35" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Backup completed&quot;, &quot;Database opens&quot;, &quot;Reconcile and post&quot;]" data-outcomes="[&quot;Reopen&quot;, &quot;Keep offline&quot;, &quot;Unresolved&quot;]" data-start="1">

**Do closing entries and the balance match, and does a new transaction persist?**

This ledger needs two closing transactions and a balance of 80. After restore, compare the transaction list and balance independently. Post a test debit of 5. The last field shows whether the new entry and balance change persisted together. Require every check to reopen.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Complete close (A) | Backup ready 1 · Opens 1 · History matches 1 · Balance matches 1 · Test write 1 |
| Early backup (B) | Backup ready 1 · Opens 1 · History matches 0 · Balance matches 0 · Test write 1 |
| Incorrect balance (C) | Backup ready 1 · Opens 1 · History matches 1 · Balance matches 0 · Test write 1 |
| Writes disabled (D) | Backup ready 1 · Opens 1 · History matches 1 · Balance matches 1 · Test write 0 |
| Damaged copy (E) | Backup ready 1 · Opens 0 · History matches Unknown · Balance matches Unknown · Test write Unknown |
| Clean retry (F) | Backup ready 1 · Opens 1 · History matches 1 · Balance matches 1 · Test write 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 6 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (6 cases) | Differs from policy |
| --- | --- | --- |
| Backup completed | Reopen 6 · Keep offline 0 · Unresolved 0 | B, C, D, E |
| Database opens | Reopen 5 · Keep offline 1 · Unresolved 0 | B, C, D |
| Reconcile and post | Reopen 2 · Keep offline 4 · Unresolved 0 | None |

Five archives supported six restore attempts, including one retry. Five restored ledgers opened. B captured only the first credit of 100. Posting a debit of 5 left 95. In A and F the correct closing balance fell from 80 to 75.

C contains both transactions but starts at 81 and ends at 76. The new write preserves the error. D has the right closing records but rejects the debit, leaving 80. A damaged working copy in E prevented reconciliation altogether.

## Follow-up exercise · Same balance and count, different transactions

<section id="recheck-35" data-recheck="{&quot;methods&quot;:[&quot;Count, balance and write&quot;,&quot;Include individual entries&quot;],&quot;outcomes&quot;:[&quot;Ready&quot;,&quot;Hold&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Statement matches&quot;,&quot;inputs&quot;:&quot;First entry 100 · Second entry -20&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Restored entries 100, -20 · Balance 80 → 75&quot;,&quot;reference&quot;:&quot;Ready&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Offsetting errors&quot;,&quot;inputs&quot;:&quot;First entry 90 · Second entry -10&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Restored entries 90, -10 · Balance 80 → 75&quot;,&quot;reference&quot;:&quot;Hold&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Correct input repeated&quot;,&quot;inputs&quot;:&quot;First entry 100 · Second entry -20&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Restored entries 100, -20 · Balance 80 → 75&quot;,&quot;reference&quot;:&quot;Ready&quot;}},&quot;start&quot;:&quot;B&quot;}">

Create a fresh file for each pair, back it up and restore to another file. The closing statement specifies +100 and −20. Check for two entries, a balance of 80 and a persisted debit of 5 leaving 75 after reopening. Then compare each closing amount.

This separate set has 3 cases. IDs restart at A.

**Count, balance and write → Include individual entries**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Statement matches | First entry 100 · Second entry -20 | Ready → Ready |
| B · Offsetting errors | First entry 90 · Second entry -10 | Ready → Hold |
| C · Correct input repeated | First entry 100 · Second entry -20 | Ready → Ready |

</details>

</section>

The +90 and −10 in B still total 80. The test entry persisted and the reopened balance was 75. All three trials passed the first check. Comparing individual amounts held back B alone.

These trials are separate from the six earlier attempts. C repeats the correct input as a control. Compare the restore with a separately held closing statement, then check the actual time and data loss objectives.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Do closing entries and the balance match, and does a new transaction persist?"}
  A -->|Yes| B["Reopening criteria met"]
  A -->|No| C["Investigate in isolation and restore again"]
```

Preserve the archive and restore a working copy in isolation. Reconcile against the closing statement, post a test entry and reopen the database. In the first exercise, we discarded the damaged working copy (E) and restored from the intact archive again (F). Keep test entries out of production.

If read access can resume separately, consider the write-restricted case in the first exercise (D) for read-only access. This test requires reads and writes on one ledger. It does not test payment integrations, recovery time or tolerable data loss.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CP-9.1, CP-10.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

We ran the file-based restore suite twice. At the end of each run, we checked the observed flags against the planned inputs. The restore CSVs matched across runs.

[restore.py](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore.py) · [README](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/README.md) · [CSV 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore1.csv) · [CSV 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore2.csv)

[SQLite Online Backup API](https://www.sqlite.org/backup.html) · [Python 3.12 Connection.backup](https://docs.python.org/3.12/library/sqlite3.html#sqlite3.Connection.backup)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/run2.json) · [Trial code](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/trial.py)
