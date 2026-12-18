---
title: "When does a security exception become a risk?"
description: "Identify when an exception must stop before expiry and what a renewal requires."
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
  label: "05. When does a security exception become a risk?"
  order: 5
related:
  - security/identity/05-temporary-admin
  - security/assurance/01-enforcement-proof
---

A temporary overnight export requires reconciliation the next morning. Three days remain on the approval, but two days of review records are missing. Does tonight’s export still qualify?

[Try the cases](#decision-32) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/plan.json)

## Conditions for the exercise

<section id="decision-32" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Deadline&quot;, &quot;Scope and safeguard&quot;, &quot;Review renewals&quot;]" data-outcomes="[&quot;Apply exception&quot;, &quot;Use standard control&quot;, &quot;Unresolved&quot;]" data-start="1">

**Are the scope, deadline, safeguards and any required renewal review verified?**

Apply the exception only within scope, before expiry and with a verified compensating control. Renewals require a fresh review of the reason. The renewal review field is unused for an initial grant. Zero remaining days means expired.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Initial approval (A) | Days left 3 · In scope 1 · Safeguard verified 1 · Renewals 0 · Reviewed Unknown |
| Missing review log (B) | Days left 3 · In scope 1 · Safeguard verified Unknown · Renewals 0 · Reviewed Unknown |
| Review skipped (C) | Days left 3 · In scope 1 · Safeguard verified 0 · Renewals 0 · Reviewed Unknown |
| Renewal expired (D) | Days left 0 · In scope 1 · Safeguard verified 1 · Renewals 1 · Reviewed 1 |
| Automatic renewal (E) | Days left 5 · In scope 1 · Safeguard verified 1 · Renewals 3 · Reviewed 0 |
| Reviewed renewal (F) | Days left 5 · In scope 1 · Safeguard verified 1 · Renewals 3 · Reviewed 1 |
| Scope expanded (G) | Days left 5 · In scope 0 · Safeguard verified 1 · Renewals 1 · Reviewed 1 |
| Log recovered (H) | Days left 2 · In scope 1 · Safeguard verified 1 · Renewals 0 · Reviewed Unknown |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Deadline | Apply exception 7 · Use standard control 1 · Unresolved 0 | B, C, E, G |
| Scope and safeguard | Apply exception 4 · Use standard control 3 · Unresolved 1 | E |
| Review renewals | Apply exception 3 · Use standard control 4 · Unresolved 1 | None |

A, B and C all have three days left. A has a completed reconciliation. B lacks the evidence needed to decide whether the check ran. In C the reviewer confirmed it was skipped. The deadline admits all three.

E and F are both on their third renewal with five days left. Only F has a fresh justification. These cases cannot quantify how risk changes with the number of renewals.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Are the scope, deadline, safeguards and any required renewal review verified?"}
  A -->|Yes| B["Apply within scope"]
  A -->|No| C["Restore the standard process and reassess"]
```

Route tonight’s transfer through standard approval while the owner compares yesterday’s transactions with the review log. Recovered evidence allows another decision as in H. For C, complete the missed review and check its impact.

If urgent work cannot use the standard process, seek separate authorization with an explicit scope and end time. Automatic expiry rules for temporary accounts cannot set the duration of every business exception.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-5, CA-7, AC-2.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
