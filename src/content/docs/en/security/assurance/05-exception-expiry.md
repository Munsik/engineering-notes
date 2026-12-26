---
title: "When does a security exception become a risk?"
description: "Identify when an exception must stop before expiry and what a renewal requires."
translatedFrom: 0484fa5a28e211443bfeef835eb7a6b6492b36a7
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
  label: "05. When does a security exception become a risk?"
  order: 5
related:
  - security/identity/05-temporary-admin
  - security/assurance/01-enforcement-proof
---

A temporary overnight export requires reconciliation the next morning. Three days remain on the approval, but two days of review records are missing. Does tonight’s export still qualify?

[Try the cases](#decision-32) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/plan.json).

## Conditions for the exercise

<section id="decision-32" data-reasons="{&quot;A&quot;:&quot;Scope, deadline and reconciliation are verified for the initial grant.&quot;,&quot;B&quot;:&quot;The reconciliation record is missing. Ask the owner to verify completion.&quot;,&quot;C&quot;:&quot;The required reconciliation was skipped.&quot;,&quot;D&quot;:&quot;The grant has expired.&quot;,&quot;E&quot;:&quot;The renewal lacked a fresh review.&quot;,&quot;F&quot;:&quot;Renewal, scope and the additional safeguard were verified.&quot;,&quot;G&quot;:&quot;The expanded scope exceeds the exception.&quot;,&quot;H&quot;:&quot;Recovered evidence confirms reconciliation.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Deadline&quot;, &quot;Scope and safeguard&quot;, &quot;Review renewals&quot;]" data-outcomes="[&quot;Apply exception&quot;, &quot;Use standard control&quot;, &quot;Unresolved&quot;]" data-start="1">

**Are the scope, deadline, safeguards and any required renewal review verified?**

This exception requires a ledger check the next day. Verify the scope, the remaining time and the check itself. Review the reason again on renewal. Initial grants need no renewal review. Zero days left means expired.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Initial approval (A) | Days left 3 · In scope yes · Safeguard verified yes · Renewals 0 · Reviewed unknown |
| Missing review log (B) | Days left 3 · In scope yes · Safeguard verified unknown · Renewals 0 · Reviewed unknown |
| Review skipped (C) | Days left 3 · In scope yes · Safeguard verified no · Renewals 0 · Reviewed unknown |
| Renewal expired (D) | Days left 0 · In scope yes · Safeguard verified yes · Renewals 1 · Reviewed yes |
| Automatic renewal (E) | Days left 5 · In scope yes · Safeguard verified yes · Renewals 3 · Reviewed no |
| Reviewed renewal (F) | Days left 5 · In scope yes · Safeguard verified yes · Renewals 3 · Reviewed yes |
| Scope expanded (G) | Days left 5 · In scope no · Safeguard verified yes · Renewals 1 · Reviewed yes |
| Log recovered (H) | Days left 2 · In scope yes · Safeguard verified yes · Renewals 0 · Reviewed unknown |

</details>

</section>

<span id="what-changed"></span>

## Missing reconciliation records and skipped checks

Two of the eight exceptions, E and F, have the same number of renewals and days left. Only the renewal review differs.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Deadline | Apply exception 7 · Use standard control 1 · Unresolved 0 | B, C, E, G |
| Scope and safeguard | Apply exception 4 · Use standard control 3 · Unresolved 1 | E |
| Review renewals | Apply exception 3 · Use standard control 4 · Unresolved 1 | None |

A, B and C all have three days left. A has a completed reconciliation. B lacks the evidence needed to decide whether the check ran. In C the reviewer confirmed it was skipped. The deadline admits all three.

E and F are both on their third renewal with five days left. Only F has a fresh justification. These cases cannot quantify how risk changes with the number of renewals.

## Applying the decision

<aside id="key-takeaway" data-next="Match yesterday’s transactions to the reconciliation record and check the review behind any renewal." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Return today’s exports to standard approval if the promised reconciliation was skipped, even while the exception is current.**

Three exceptions had three days left. Only one had evidence of the previous day’s reconciliation.

Match the transaction list to the review record. If the record is unavailable, hold the exception until you recover the evidence and reassess. If the review was skipped, assess the affected period as well.

If the reconciliation was late, record when it actually finished. Timely checks and eventual cleanup answer different audit questions.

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

Route tonight’s transfer through standard approval while the owner compares yesterday’s transactions with the review log. Recovered evidence allows another decision as in H. For C, complete the missed review and check its impact.

If urgent work cannot use the standard process, seek separate authorization with an explicit scope and end time. Automatic expiry rules for temporary accounts cannot set the duration of every business exception.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run2/observations.csv)

Checked December 19, 2026. CA-5 addresses remediation plans and CA-7 covers monitoring. AC-2.2 concerns temporary and emergency accounts. The expiry and next-day reconciliation for the overnight export exception come from our sample policy.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-5, CA-7, AC-2.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
