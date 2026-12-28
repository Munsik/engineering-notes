---
title: "When does a security exception become a risk?"
description: "Identify when an exception must stop before expiry and what a renewal requires."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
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
  label: "05. Export exception renewals"
  order: 5
related:
  - security/identity/05-temporary-admin
  - security/assurance/01-enforcement-proof
tags: [audit, access]
measuredVersions: []
lastReviewed: '2026-12-27'
---

Your team can export data overnight on one condition. The owner must reconcile each export with the ledger the next day. The exception has three days left, but you can’t find the last two days of reconciliation records. Can you use the exception tonight?

[Try the cases](#decision-32) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · This exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/plan.json).

## Conditions for the exercise

<section id="decision-32" data-reasons="{&quot;A&quot;:&quot;Scope, deadline and reconciliation are verified for the initial grant.&quot;,&quot;B&quot;:&quot;The reconciliation record is missing. Ask the owner to verify completion.&quot;,&quot;C&quot;:&quot;The required reconciliation was skipped.&quot;,&quot;D&quot;:&quot;The grant has expired.&quot;,&quot;E&quot;:&quot;The renewal lacked a fresh review.&quot;,&quot;F&quot;:&quot;Renewal, scope and the additional safeguard were verified.&quot;,&quot;G&quot;:&quot;The expanded scope exceeds the exception.&quot;,&quot;H&quot;:&quot;Recovered evidence confirms reconciliation.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Deadline&quot;, &quot;Scope and safeguard&quot;, &quot;Review renewals&quot;]" data-outcomes="[&quot;Apply exception&quot;, &quot;Use standard control&quot;, &quot;Unresolved&quot;]" data-start="1">

**Do you have enough evidence to use the exception tonight?**

The export must be in scope and time must remain on the approval. The owner must also have completed the next-day ledger check. That check is the safeguard in the table. Zero days left means the exception has expired. Review the reason when renewing the exception. The “Reviewed” field applies only to renewals.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Initial approval (A) | Days left 3 · In scope yes · Safeguard verified yes · Renewals 0 · Review not applicable |
| Prior-day records (B) | Days left 3 · In scope yes · Safeguard verified unknown · Renewals 0 · Review not applicable |
| Overnight export review (C) | Days left 3 · In scope yes · Safeguard verified no · Renewals 0 · Review not applicable |
| Expiry review (D) | Days left 0 · In scope yes · Safeguard verified yes · Renewals 1 · Reviewed yes |
| Third renewal (E) | Days left 5 · In scope yes · Safeguard verified yes · Renewals 3 · Reviewed no |
| Renewal review (F) | Days left 5 · In scope yes · Safeguard verified yes · Renewals 3 · Reviewed yes |
| Scope review (G) | Days left 5 · In scope no · Safeguard verified yes · Renewals 1 · Reviewed yes |
| After recovery (H) | Days left 2 · In scope yes · Safeguard verified yes · Renewals 0 · Review not applicable |

</details>

</section>

<span id="what-changed"></span>

## Missing reconciliation records and skipped checks

We applied three rules to the same eight exceptions. The second rule still checks the deadline. For a renewed exception, the third rule also checks for a review of the latest extension.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Deadline | Apply exception 7 · Use standard control 1 · Unresolved 0 | B, C, E, G |
| Scope and safeguard | Apply exception 4 · Use standard control 3 · Unresolved 1 | E |
| Review renewals | Apply exception 3 · Use standard control 4 · Unresolved 1 | None |

A, B and C are separate initial approvals. All three are in scope with three days left. The owner completed the check in A. In B the record is missing, so we don’t know whether the check took place. In C we know the owner skipped it.

Both E and F have five days left on a third renewal. Only F qualifies because only F had a fresh review. These cases cannot tell us how risk changes with the number of renewals.

## Applying the decision

<aside id="key-takeaway" data-next="Match yesterday’s transactions to the reconciliation record and check the review behind any renewal." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If the owner skipped the required reconciliation, restore standard approval. In C, the owner skipped the check with three days left on the exception.**

First, the export owner should match the previous day’s transactions to the reconciliation log. A, B and C are all in scope with the same time left. The next-day ledger check determines what to do.

A has a record of the check and qualifies for the exception. B has no record. Put B on hold until you recover the evidence and verify the dates and scope again. For C, follow the standard approval process and investigate the impact of exports made during the gap.

Record the actual completion time of any late check. For a renewal, also verify that someone reviewed the reason for the extension.

</aside>

```mermaid
flowchart TD
  A{"Is the exception in scope and unexpired?"} -->|Yes| D
  A -->|No| A2["Apply the default control"]
  A -->|Unknown| A3["Check scope and expiry"]
  D{"Was the ledger checked the next day and any renewal reviewed?"} -->|Yes| D1["Apply the exception within scope"]
  D -->|No| D2["Apply the default control"]
  D -->|Unknown| D3["Recover reconciliation and renewal records"]
```

Use the standard control in D because zero days remain and in G because the export is out of scope. H is a separate case with two days left and a recovered record confirming the check. If you recover the record for B, check the scope and remaining time again.

A late reconciliation cannot establish that the check happened on time. If an urgent export cannot go through standard approval, seek separate authorization with a defined scope and end time.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The author designed both the synthetic cases and the reference decisions. The exercise did not stop or restart real exports or measure production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run2/observations.csv)

Checked December 19, 2026. CA-5 covers remediation plans and milestones. CA-7 covers continuous monitoring. AC-2(2) calls for automatically removing or disabling temporary and emergency accounts after a period the organization defines. The export deadline, next-day ledger check and renewal conditions come from the sample policy.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-5, CA-7, AC-2.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
