---
title: "How can you demonstrate that a control worked last quarter?"
description: "Reconcile the quarter-end screen with changes, exceptions and missing transaction records."
translatedFrom: 5d41c848217e79ca4620d513ea39cee42bd38620
head:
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

[Try the cases](#decision-36) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/plan.json)

## Conditions for the exercise

<section id="decision-36" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Quarter-end snapshot&quot;, &quot;Interval history&quot;, &quot;Reconcile outcomes&quot;]" data-outcomes="[&quot;Demonstrated&quot;, &quot;Mismatch&quot;, &quot;Unresolved&quot;]" data-start="1">

**Can all transactions be reconciled with the applicable control, with no mismatch?**

Divide a fictional quarter into six nonoverlapping intervals. Require a valid policy or authorized fallback, a complete transaction list and consistent decisions and outcomes. Every row carries the same quarter-end snapshot in the first column.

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

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Can all transactions be reconciled with the applicable control, with no mismatch?"}
  A -->|Yes| B["Retain evidence for the interval"]
  A -->|No| C["Locate the first divergence and assess impact"]
```

Split the period at releases, exceptions and recoveries. Record the rule version and approval reference for each interval. Match the eligible population from an independent ledger to execution records. Correct affected transactions in B and F and repeat the reconciliation once D’s records return.

E passes because the objective allows an approved fallback. An audit of uninterrupted automation would require separate disclosure of that fallback. Successful recovery in C cannot supply the missing assurance for B.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, AU-6, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
