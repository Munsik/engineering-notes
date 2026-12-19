---
title: "How should you investigate a transfer during an employee’s notice period?"
description: "Check the files and recipients against the handover scope regardless of departure dates."
translatedFrom: 037f4b9b70915cce7d22a78a54418672bd409b20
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
  label: "05. How should you investigate a transfer during an employee’s notice period?"
  order: 5
related:
  - security/data-loss/02-small-exports
  - security/data-loss/04-receipt-evidence
---

An employee hands over 300 records. A colleague sends one of the same documents to a personal address. Would you rank them the same way with departure dates hidden?

[Try the cases](#decision-27) · [Key takeaway](#key-takeaway) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/27-handover/plan.json)

## Conditions for the exercise

<section id="decision-27" data-reasons="{&quot;A&quot;:&quot;Both files and recipient were approved. Departure alone does not trigger review.&quot;,&quot;B&quot;:&quot;Even one record went to an unauthorized personal address.&quot;,&quot;C&quot;:&quot;The destination is outside scope regardless of departure.&quot;,&quot;D&quot;:&quot;All 300 records belong to an approved handover.&quot;,&quot;E&quot;:&quot;The recipient matches but the files exceed the handover scope.&quot;,&quot;F&quot;:&quot;Recover the handover list to check the file scope.&quot;,&quot;G&quot;:&quot;The restored list confirms the files and recipient.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Departure flag&quot;, &quot;Volume ≥100&quot;, &quot;Check handover grant&quot;]" data-outcomes="[&quot;Investigate&quot;, &quot;In scope&quot;, &quot;Unresolved&quot;]" data-start="0">

**Do the files and recipient match the handover?**

All deliveries are confirmed business transfers. Investigate deviations from approved files or recipients. Departure status is a synthetic comparison for bias. Intent, disciplinary action and legal conclusions are outside scope.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Approved handover (A) | Leaving yes · Files approved yes · Recipient approved yes · Count 300 |
| Personal address (B) | Leaving no · Files approved yes · Recipient approved no · Count 1 |
| Matched transfer (C) | Leaving yes · Files approved yes · Recipient approved no · Count 1 |
| Team transfer (D) | Leaving no · Files approved yes · Recipient approved yes · Count 300 |
| Unrelated file (E) | Leaving yes · Files approved no · Recipient approved yes · Count 2 |
| Missing inventory (F) | Leaving yes · Files approved unknown · Recipient approved yes · Count 10 |
| Inventory restored (G) | Leaving yes · Files approved yes · Recipient approved yes · Count 10 |

</details>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Departure flag | Investigate 5 · In scope 2 · Unresolved 0 | A, B, F, G |
| Volume ≥100 | Investigate 2 · In scope 5 · Unresolved 0 | A, B, C, D, E, F |
| Check handover grant | Investigate 3 · In scope 3 · Unresolved 1 | None |

The personal deliveries (B and C) differ only in departure status. A departure filter selects just one. The approved handover (A) and team transfer (D) are large but both remain in scope.

An unrelated file (E) needs investigation even at the right destination. A missing inventory (F) prevents comparison. Recovered evidence (G) confirms the files were approved.

## Applying the decision

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Apply the same test to personal-address transfers regardless of departure plans.**

Screening only departing employees missed one of two otherwise identical transfers. Some large handovers were authorized.

Match the data ID to the approved recipient. If the handover is in scope, volume alone does not warrant expanding the investigation. Follow the scheduled offboarding process separately.

</aside>

```mermaid
flowchart TD
  A{"Are the files and recipient both approved for handover?"} -->|Yes| A1["Retain the approval"]
  A -->|No| A2["Investigate the out-of-scope transfer"]
  A -->|Unknown| A3["Recover the handover list and receipts"]
```

Begin with record IDs and the destination information needed for the review. Record the reason and authority for access. Restore an approved handover route if further transfers were restricted.

Carry out scheduled offboarding separately from a transfer investigation. The paired examples test whether one changed field affects a decision. They cannot measure real-world discrimination.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/27-handover/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/27-handover/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-21, PS-4, IR-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
