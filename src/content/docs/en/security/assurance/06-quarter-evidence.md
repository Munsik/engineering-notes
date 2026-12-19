---
title: "How can you demonstrate that a control worked last quarter?"
description: "Reconcile the quarter-end screen with changes, exceptions and missing transaction records."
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
  label: "06. How can you demonstrate that a control worked last quarter?"
  order: 6
related:
  - security/assurance/01-enforcement-proof
  - security/assurance/02-log-receipts
---

All approval rules are enabled at quarter end. A deployment failed in May and an exception was extended in June. What can you show an auditor asking about the whole April–June period?

[Try the cases](#decision-36) · [Follow-up exercise](#recheck-36) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/plan.json)

## Conditions for the exercise

<section id="decision-36" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Quarter-end snapshot&quot;, &quot;Interval history&quot;, &quot;Reconcile outcomes&quot;]" data-outcomes="[&quot;Demonstrated&quot;, &quot;Mismatch&quot;, &quot;Unresolved&quot;]" data-start="1">

**Do decisions and outcomes agree for the interval?**

Divide a fictional quarter into six nonoverlapping intervals. Require a valid policy or authorized fallback, a complete transaction list and consistent decisions and outcomes. Here, demonstrated means the records agree. The next test separately checks whether the decision was correct. Every row carries the same quarter-end snapshot in the first column.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| April operations (A) | Enabled at close 1 · Control valid then 1 · Complete list 1 · Outcomes match 1 |
| May failed release (B) | Enabled at close 1 · Control valid then 0 · Complete list 1 · Outcomes match 0 |
| May after recovery (C) | Enabled at close 1 · Control valid then 1 · Complete list 1 · Outcomes match 1 |
| Early June log gap (D) | Enabled at close 1 · Control valid then 1 · Complete list Unknown · Outcomes match 1 |
| June approved fallback (E) | Enabled at close 1 · Control valid then 1 · Complete list 1 · Outcomes match 1 |
| Late June retry error (F) | Enabled at close 1 · Control valid then 1 · Complete list 1 · Outcomes match 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 6 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (6 cases) | Differs from policy |
| --- | --- | --- |
| Quarter-end snapshot | Demonstrated 6 · Mismatch 0 · Unresolved 0 | B, D, F |
| Interval history | Demonstrated 5 · Mismatch 1 · Unresolved 0 | D, F |
| Reconcile outcomes | Demonstrated 3 · Mismatch 2 · Unresolved 1 | None |

Applying the closing snapshot to all six intervals clears every interval. Change history exposes the failed May deployment in B. In late June (F) the policy was valid but the retry outcome diverged. Configuration history alone misses this discrepancy.

A, C and E have supporting evidence. B and F show discrepancies. D stays unresolved because the transaction list may be incomplete. Intervals can differ in duration and volume. Demonstrating three of six does not establish 50% effectiveness.

## Follow-up exercise · Two matching records can both be wrong

<section id="recheck-36" data-recheck="{&quot;methods&quot;:[&quot;Decision and storage&quot;,&quot;Include expected decision&quot;],&quot;outcomes&quot;:[&quot;Supported&quot;,&quot;Mismatch&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Normal order&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Limit 100 · Expected → actual → saved · 1 → 1 → 1&quot;,&quot;reference&quot;:&quot;Supported&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Incorrect approval&quot;,&quot;inputs&quot;:&quot;Amount 120 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Limit 100 · Expected → actual → saved · 0 → 1 → 1&quot;,&quot;reference&quot;:&quot;Mismatch&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Correct denial&quot;,&quot;inputs&quot;:&quot;Amount 120 · Input approval 0 · Saved 0 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Limit 100 · Expected → actual → saved · 0 → 0 → 0&quot;,&quot;reference&quot;:&quot;Supported&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Approved but missing&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 0 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Limit 100 · Expected → actual → saved · 1 → 1 → 0&quot;,&quot;reference&quot;:&quot;Mismatch&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Invalid policy&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 1 · Valid policy 0 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Limit 100 · Expected → actual → saved · 1 → 1 → 1&quot;,&quot;reference&quot;:&quot;Mismatch&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Decision missing&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 1 · Fallback limit 0&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Limit 100 · Expected → actual → saved · 1 → ? → 1&quot;,&quot;reference&quot;:&quot;Unresolved&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Approved fallback&quot;,&quot;inputs&quot;:&quot;Amount 120 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Limit 150 · Expected → actual → saved · 1 → 1 → 1&quot;,&quot;reference&quot;:&quot;Supported&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;At limit&quot;,&quot;inputs&quot;:&quot;Amount 100 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Limit 100 · Expected → actual → saved · 1 → 1 → 1&quot;,&quot;reference&quot;:&quot;Supported&quot;}},&quot;start&quot;:&quot;B&quot;}">

Each interval has one order. Orders, policies, decisions and final states occupy separate tables. Require a valid policy. Allow up to 100, or 150 only under G’s approved fallback. First compare decisions with storage. Then recalculate the expected decision from the amount. A missing flag removes the decision record regardless of its input value.

This separate set has 8 cases. IDs restart at A. For flags, 1 means yes, 0 means no and ? means unknown.

**Decision and storage → Include expected decision**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Normal order | Amount 80 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0 | Supported → Supported |
| B · Incorrect approval | Amount 120 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0 | Supported → Mismatch |
| C · Correct denial | Amount 120 · Input approval 0 · Saved 0 · Valid policy 1 · Decision missing 0 · Fallback limit 0 | Supported → Supported |
| D · Approved but missing | Amount 80 · Input approval 1 · Saved 0 · Valid policy 1 · Decision missing 0 · Fallback limit 0 | Mismatch → Mismatch |
| E · Invalid policy | Amount 80 · Input approval 1 · Saved 1 · Valid policy 0 · Decision missing 0 · Fallback limit 0 | Mismatch → Mismatch |
| F · Decision missing | Amount 80 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 1 · Fallback limit 0 | Unresolved → Unresolved |
| G · Approved fallback | Amount 120 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 1 | Supported → Supported |
| H · At limit | Amount 100 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0 | Supported → Supported |

</details>

</section>

B and G both approve and save 120. B violates the standard limit of 100. G meets its approved limit of 150. Supported intervals fall from five to four out of eight. F has an order but no decision record.

This synthetic test has one transaction per interval. The order list is assumed complete and was created by the same author. In an audit, reconcile the population with another business record and verify effective limits and exception IDs.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Do decisions and outcomes agree for the interval?"}
  A -->|Yes| D{"Does the decision match the policy in force at the time?"}
  D -->|Yes| B["Accept the evidence for this interval"]
  D -->|No| C
  A -->|No| C["Locate the first divergence and assess impact"]
```

Split the period at releases, exceptions and recoveries. Record the rule version and approval reference for each interval. Match the eligible population from an independent ledger to execution records. Return to the six intervals in the first exercise. Correct the transactions affected by the May release failure (B) and the late June retry error (F). Restore the missing records from early June (D), then reconcile the same intervals again.

The June exception (E) passes because the objective allows an approved fallback. An audit of uninterrupted automation would require separate disclosure of that fallback. Successful recovery in C cannot supply the missing assurance for B.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, AU-6, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run2.json) · [Trial code](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/trial.py) · [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)
