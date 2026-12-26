---
title: "Does a successful backup mean you can recover?"
description: "Restore a backup and test for missing transactions, incorrect balances and failed new writes."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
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

[Try the cases](#decision-35) · [Follow-up exercise](#recheck-35) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 6 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/plan.json).

## Conditions for the exercise

<section id="decision-35" data-reasons="{&quot;A&quot;:&quot;Entries and balance match. A new transaction persisted.&quot;,&quot;B&quot;:&quot;A closing entry is missing. Restore a copy from the correct cutoff.&quot;,&quot;C&quot;:&quot;The entries match but the balance is 81 instead of 80.&quot;,&quot;D&quot;:&quot;Closing data matches but a new write failed.&quot;,&quot;E&quot;:&quot;The damaged copy cannot be opened. Restore again from the preserved backup.&quot;,&quot;F&quot;:&quot;The second restore passed the entry, balance and write checks.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Backup completed&quot;, &quot;Database opens&quot;, &quot;Reconcile and post&quot;]" data-outcomes="[&quot;Reopen&quot;, &quot;Keep offline&quot;, &quot;Unresolved&quot;]" data-start="1">

**Do closing entries and the balance match, and does a new transaction persist?**

Check both closing entries and a balance of 80. Before reopening for reads and writes, verify that a test debit of 5 and the new balance of 75 were saved together.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Complete close (A) | Backup ready yes · Opens yes · History matches yes · Balance matches yes · Test write yes |
| Early backup (B) | Backup ready yes · Opens yes · History matches no · Balance matches no · Test write yes |
| Incorrect balance (C) | Backup ready yes · Opens yes · History matches yes · Balance matches no · Test write yes |
| Writes disabled (D) | Backup ready yes · Opens yes · History matches yes · Balance matches yes · Test write no |
| Damaged copy (E) | Backup ready yes · Opens no · History matches unknown · Balance matches unknown · Test write unknown |
| Clean retry (F) | Backup ready yes · Opens yes · History matches yes · Balance matches yes · Test write yes |

</details>

</section>

<span id="what-changed"></span>

## Restored entries and the first test write

The 6 attempts include a retry from the same archive. We selected successful backups only, so this exercise cannot estimate backup failure rates.

| Rule | Decisions (6 cases) | Differs from policy |
| --- | --- | --- |
| Backup completed | Reopen 6 · Keep offline 0 · Unresolved 0 | B, C, D, E |
| Database opens | Reopen 5 · Keep offline 1 · Unresolved 0 | B, C, D |
| Reconcile and post | Reopen 2 · Keep offline 4 · Unresolved 0 | None |

Five archives supported six restore attempts, including one retry. Five restored ledgers opened. B captured only the first credit of 100. Posting a debit of 5 left 95. In A and F the correct closing balance fell from 80 to 75.

C contains both transactions but starts at 81 and ends at 76. The new write preserves the error. D has the right closing records but rejects the debit, leaving 80. A damaged working copy in E prevented reconciliation altogether.

## Follow-up exercise · Same balance and count, different transactions

<section id="recheck-35" data-recheck="{&quot;methods&quot;:[&quot;Count, balance and write&quot;,&quot;Include individual entries&quot;],&quot;outcomes&quot;:[&quot;Ready&quot;,&quot;Hold&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Statement matches&quot;,&quot;inputs&quot;:&quot;First entry 100 · Second entry -20&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Restored entries 100, -20 · Balance 80 → 75&quot;,&quot;reference&quot;:&quot;Ready&quot;,&quot;display&quot;:&quot;First entry 100 · Second entry -20&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Offsetting errors&quot;,&quot;inputs&quot;:&quot;First entry 90 · Second entry -10&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Restored entries 90, -10 · Balance 80 → 75&quot;,&quot;reference&quot;:&quot;Hold&quot;,&quot;display&quot;:&quot;First entry 90 · Second entry -10&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Correct input repeated&quot;,&quot;inputs&quot;:&quot;First entry 100 · Second entry -20&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Restored entries 100, -20 · Balance 80 → 75&quot;,&quot;reference&quot;:&quot;Ready&quot;,&quot;display&quot;:&quot;First entry 100 · Second entry -20&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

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

<aside id="key-takeaway" data-next="Reconcile individual amounts with the closing statement, post a test transaction and reopen the ledger." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Keep writes on hold if transaction amounts differ, even when the balances match.**

The original entries (+100, −20) and the altered entries (+90, −10) both yielded 80. After a test debit of 5, both ledgers reopened at 75. The balance check missed the error.

If an entry is missing or an amount differs, keep writes on hold. Verify that the backup covers the close, restore it and repeat the test transaction. If the entries match and only writes are unavailable, assess read-only access separately.

The two amount errors cancel in the total. Give the person authorizing reopening the affected transaction IDs and both amounts for each entry.

</aside>

The ledger in case E of the first exercise would not open. That alone rules out reopening even though the entries are unknown. Now suppose the ledger opens but the closing statement is missing. Defer the decision until you recover it. This hypothetical loss is outside the measured cases.

```mermaid
flowchart TD
  A{"Does the restored ledger open?"} -->|Yes| D
  A -->|No| A2["Restore again in isolation"]
  A -->|Unknown| A3["Verify restore records"]
  D{"Do individual closing entries and the balance match?"} -->|Yes| G
  D -->|No| D2["Hold reopening and reconcile entries"]
  D -->|Unknown| D3["Recover closing records"]
  G{"Do the test entry and balance of 75 persist after reopening?"} -->|Yes| G1["Exclude test data and review reopening"]
  G -->|No| G2["Hold and retest writes"]
  G -->|Unknown| G3["Reopen to verify the entry and balance"]
```

Preserve the archive and restore a working copy in isolation. Reconcile against the closing statement, post a test entry and reopen the database. In the first exercise, we discarded the damaged working copy (E) and restored from the intact archive again (F). Keep test entries out of production.

If read access can resume separately, consider the write-restricted case in the first exercise (D) for read-only access. This test requires reads and writes on one ledger. It does not test payment integrations, recovery time or tolerable data loss.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run2/observations.csv)

Checked December 19, 2026. CP-9.1 covers backup reliability and integrity testing. CP-10.2 covers transaction recovery. We test the restore check with offsetting errors that preserve the closing balance.

[NIST SP 800-53 Rev. 5 (5.2.0) · CP-9.1, CP-10.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

We ran the file-based restore suite twice. At the end of each run, we checked the observed flags against the planned inputs. The restore CSVs matched across runs.

[restore.py](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore.py) · [README](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/README.md) · [CSV 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore1.csv) · [CSV 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore2.csv)

[SQLite Online Backup API](https://www.sqlite.org/backup.html) · [Python 3.12 Connection.backup](https://docs.python.org/3.12/library/sqlite3.html#sqlite3.Connection.backup)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/run2.json) · [Trial code](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/trial.py)
