---
title: "Does a successful backup mean you can recover?"
description: "Match transaction IDs, amounts and the restored balance to the closing statement. Verify a test entry on a new connection and select a copy for review before resuming writes."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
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
  label: "06. Transaction recovery and restart approval"
  order: 6
related:
  - security/architecture/04-outage-policy
  - security/assurance/01-enforcement-proof
tags: [incidents, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

Last night’s backup finished and the restored ledger opens. New transactions will arrive as soon as the business reopens. What records should the recovery team show the person authorizing the restart?

[Try the cases](#decision-35) · [Follow-up exercise](#recheck-35) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 6 restore attempts using 5 backups of simulated ledgers with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/plan.json).

## Conditions for the exercise

<section id="decision-35" data-reasons="{&quot;A&quot;:&quot;Entries and balance match. A new transaction persisted.&quot;,&quot;B&quot;:&quot;A closing entry is missing. Restore a copy from the correct cutoff.&quot;,&quot;C&quot;:&quot;The entries match but the balance is 81 instead of 80.&quot;,&quot;D&quot;:&quot;Closing data matches but a new write failed.&quot;,&quot;E&quot;:&quot;The damaged copy cannot be opened. Restore again from the preserved backup.&quot;,&quot;F&quot;:&quot;The second restore passed the entry, balance and write checks.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Backup completed&quot;, &quot;Database opens&quot;, &quot;Reconcile and post&quot;]" data-outcomes="[&quot;Reopen&quot;, &quot;Keep offline&quot;, &quot;Unresolved&quot;]" data-start="1">

**Can the business resume both reads and writes on this restored ledger?**

Each row represents one restore attempt. The closing statement lists +100 for entry 1, −20 for entry 2 and a balance of 80. Check the restored entries and the stored balance separately.

“Test write” passes when a new connection finds entry 3 for −5 and a balance 5 lower than the starting balance on that copy. A correct closing balance of 80 would leave 75. In the first exercise, “reopen” means the test copy passed all five checks. The team must select a separate copy for service. Never put the copy containing the test entry into service.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Ledger restore (A) | Backup ready yes · Opens yes · History matches yes · Balance matches yes · Test write yes |
| Ledger restore (B) | Backup ready yes · Opens yes · History matches no · Balance matches no · Test write yes |
| Ledger restore (C) | Backup ready yes · Opens yes · History matches yes · Balance matches no · Test write yes |
| Ledger restore (D) | Backup ready yes · Opens yes · History matches yes · Balance matches yes · Test write no |
| Ledger restore (E) | Backup ready yes · Opens no · History matches unknown · Balance matches unknown · Test write unknown |
| Ledger restore (F) | Backup ready yes · Opens yes · History matches yes · Balance matches yes · Test write yes |

</details>

</section>

<span id="what-changed"></span>

<span id="restored-entries-and-the-first-test-write"></span>

## What the restore and test debit showed

In each run, we tried six restores from five backups. Five ledgers opened. Every backup had completed successfully. “Keep offline” means a check failed. “Unresolved” means there is too little evidence to decide.

| Rule | Decisions (6 cases) | Differs from policy |
| --- | --- | --- |
| Backup completed | Reopen 6 · Keep offline 0 · Unresolved 0 | B, C, D, E |
| Database opens | Reopen 5 · Keep offline 1 · Unresolved 0 | B, C, D |
| Reconcile and post | Reopen 2 · Keep offline 4 · Unresolved 0 | None |

B was backed up before the close. Only the first entry, +100, was present, so the test debit left 95. C had both correct entries but started at 81 and finished at 76. Both ledgers accepted the new entry and retained the earlier discrepancy.

In D, the closing entries and balance matched. The connection used for the test rejected the write, leaving 80. The damaged working copy in E would not open. A and the retry in F matched the statement. A new connection showed both the test entry and a balance of 75 in each.

<span id="follow-up-exercise--same-balance-and-count-different-transactions"></span>

## Follow-up exercise · Check the restored entries against the closing statement

<section id="recheck-35" data-recheck="{&quot;methods&quot;:[&quot;Count, balance and write&quot;,&quot;Include individual entries&quot;],&quot;outcomes&quot;:[&quot;Ready&quot;,&quot;Hold&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Closing review&quot;,&quot;inputs&quot;:&quot;First entry 100 · Second entry -20&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Restored entries 100, -20 · Balance 80 → 75&quot;,&quot;reference&quot;:&quot;Ready&quot;,&quot;display&quot;:&quot;First entry 100 · Second entry -20&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Closing review&quot;,&quot;inputs&quot;:&quot;First entry 90 · Second entry -10&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Restored entries 90, -10 · Balance 80 → 75&quot;,&quot;reference&quot;:&quot;Hold&quot;,&quot;display&quot;:&quot;First entry 90 · Second entry -10&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Closing review&quot;,&quot;inputs&quot;:&quot;First entry 100 · Second entry -20&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Restored entries 100, -20 · Balance 80 → 75&quot;,&quot;reference&quot;:&quot;Ready&quot;,&quot;display&quot;:&quot;First entry 100 · Second entry -20&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

These three cases are separate from the six restore attempts. The IDs start again at A. The statement specifies +100 for entry 1 and −20 for entry 2. For each case, we wrote two entries to a fresh file, backed it up and restored it to a separate file.

The first rule checks for two entries and a balance of 80. After a test debit of 5, it checks that the new entry and a balance of 75 persist on reopening. The second rule also matches each amount to its entry ID on the statement.

**Count, balance and write → Include individual entries**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Closing review | First entry 100 · Second entry -20 | Ready → Ready |
| B · Closing review | First entry 90 · Second entry -10 | Ready → Hold |
| C · Closing review | First entry 100 · Second entry -20 | Ready → Ready |

</details>

</section>

In follow-up B, entry 1 was 10 below the expected amount and entry 2 was 10 above it. The differences canceled out, leaving 80 at the close. All three ledgers reopened at 75 after the test debit. Only B failed the check against individual entries.

The discrepancy in follow-up B was already present at backup time. Follow-up C repeated A’s input in a fresh file.

### Selecting a ledger copy for review

In a separate test, we restored one archive to three files. We posted the test debit to just one copy. A new connection confirmed entry 3 for −5 and a balance of 75. The candidate for reopening must exclude that entry and retain the closing balance of 80. All four checks used the same archive.

| Check | Candidate | Result |
| --- | --- | --- |
| R1 | Ledger opened, statement withheld | Unresolved |
| R2 | Same file as R1, checked against the statement | Eligible for review |
| R3 | Test entry still present, balance 75 | Keep offline |
| R4 | Only entry ID 2 changed to 9 | Keep offline |

In R4, we deliberately changed the ID after restoration. The amounts and balance still matched, but entry 2 was missing and entry 9 had appeared. R2 qualified for review. We did not test write access on R2, reopen the service or post a new transaction to that file.

## Applying the decision

<aside id="key-takeaway" data-next="Match each entry to the statement. Verify the test entry and balance on a new connection." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Keep writes on hold if any transaction ID or amount differs from the closing statement, even when balances match.**

In follow-up B, entry 1 was +90 instead of +100, and entry 2 was −10 instead of −20. Both pairs totaled 80. The ledger still reopened at 75 after the test debit.

Match each transaction ID to a separately retained closing statement. Give the approver the IDs and both amounts for each discrepancy. Restore a copy from the correct cutoff and verify the entries and balance.

Use a fresh connection to verify the test entry and the balance of 75 on the test copy. Choose a different copy with no test entry. Check the transaction IDs, individual amounts and closing balance of 80 against the statement again before asking for approval to resume writes. If the entries and balance match and only writes are restricted, consider read-only access separately.

</aside>

In the first exercise, E failed to open. That alone rules out reopening. In R1 the ledger opened, but the missing statement prevented reconciliation. We withheld the statement in R1. Recovery of a lost statement was outside the test.

```mermaid
flowchart TD
  A{"Does the restored ledger open?"} -->|Yes| D
  A -->|No| A2["Restore again in isolation"]
  A -->|Unknown| A3["Verify restore records"]
  D{"Do individual closing entries and the balance match?"} -->|Yes| G
  D -->|No| D2["Hold reopening and reconcile entries"]
  D -->|Unknown| D3["Check the closing statement"]
  G{"Does a new connection to the test copy show the test entry and a balance of 75?"} -->|Yes| G1["Recheck the separate candidate’s IDs, amounts and closing balance of 80"]
  G -->|No| G2["Hold and retest writes"]
  G -->|Unknown| G3["Reopen to verify the entry and balance"]
```

Preserve the original backup and create a working copy in isolation. In the first exercise, F restored a fresh working copy from the backup retained in E. Keep test data out of production.

In the first exercise, the write restriction in D applied only to the test connection. The exercise covers resuming reads and writes together on one ledger. It does not test payment integrations, recovery time or acceptable data loss. If the ledger and statement contain the same error, comparing the two alone will miss it.

## Experiment and sources

We applied three rules to six simulated restore scenarios using Python 3.12.16 and SQLite 3.55.0. Both runs produced byte-for-byte identical CSV files with 18 decisions each.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run2/observations.csv)

Checked December 19, 2026. CP-9.1 covers backup reliability and integrity testing. CP-10.2 covers transaction recovery. We test the restore check with offsetting errors that preserve the closing balance.

[NIST SP 800-53 Rev. 5 (5.2.0) · CP-9.1, CP-10.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

We also ran two file-based trials in temporary directories. After six restore attempts per run, we checked the five observed fields against the plan. The two restore CSVs matched.

[restore.py](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore.py) · [README](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/README.md) · [CSV 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore1.csv) · [CSV 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore2.csv)

[SQLite Online Backup API](https://www.sqlite.org/backup.html) · [Python 3.12 Connection.backup](https://docs.python.org/3.12/library/sqlite3.html#sqlite3.Connection.backup)

Two separate processes each ran the three follow-up cases once. Both produced identical JSON records. The exercise displays the recorded results.

[Protocol](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/run2.json) · [Trial code](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/trial.py)

On December 27, 2026, we ran the R1–R4 selection checks twice. Each run restored one backup to three files and compared candidates under four conditions.

The test ran on Darwin arm64 with Python 3.15.0 and SQLite 3.54.0. The two JSON records were byte-for-byte identical and matched the preregistered predictions. The author chose the synthetic inputs and expected outcomes. The results cannot establish a production recovery rate.

[Korean plan](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/PLAN.ko.md) · [English plan](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/PLAN.md) · [Runner and verifier](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/run.py) · [Fixed inputs](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/inputs.json) · [Predictions](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/expected.json) · [Run 1 record](https://github.com/Munsik/engineering-notes/blob/834ac7df60fe2a0f6b3d50c3c3f4a2b7128be6f2/labs/security/architecture/05-06-ledger-checks/run1/capture.json) · [Run 2 record](https://github.com/Munsik/engineering-notes/blob/834ac7df60fe2a0f6b3d50c3c3f4a2b7128be6f2/labs/security/architecture/05-06-ledger-checks/run2/capture.json)
