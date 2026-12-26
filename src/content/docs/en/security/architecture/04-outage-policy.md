---
title: "Should a security outage stop the business?"
description: "Decide which reads may continue and which payments must wait during an approval outage."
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
  label: "04. Should a security outage stop the business?"
  order: 4
related:
  - security/architecture/01-control-placement
  - security/assurance/01-enforcement-proof
---

During an approval outage a customer wants a balance and treasury requests a payment. What breaks if both are stopped? Who should authorize the queued payment when service returns?

[Try the cases](#decision-13) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/plan.json).

## Conditions for the exercise

<section id="decision-13" data-reasons="{&quot;A&quot;:&quot;The approval service authorized the payment.&quot;,&quot;B&quot;:&quot;Valid fallback evidence permits a balance check only.&quot;,&quot;C&quot;:&quot;A balance check cannot authorize payment. Wait for the approval service and check again.&quot;,&quot;D&quot;:&quot;The fallback has expired. Wait for valid evidence.&quot;,&quot;E&quot;:&quot;After recovery the service explicitly denied the payment.&quot;,&quot;F&quot;:&quot;A fresh approval is available. Check for a prior payment before proceeding.&quot;,&quot;G&quot;:&quot;Recover the record showing whether the fallback is valid.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;]}" data-methods="[&quot;Allow during outage&quot;, &quot;Deny during outage&quot;, &quot;Limited fallback&quot;]" data-outcomes="[&quot;Proceed&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="2">

**Is the online decision available?**

Follow the approval service when it responds. During an outage, allow only a balance check backed by valid fallback evidence. Hold payments until the service recovers and approval can be verified.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Approved payment (A) | Service available yes · Approved yes · Payment · Fallback valid no |
| Balance view (B) | Service available no · Approved unknown · Balance check · Fallback valid yes |
| Queued payment (C) | Service available no · Approved unknown · Payment · Fallback valid yes |
| Expired fallback (D) | Service available no · Approved unknown · Balance check · Fallback valid no |
| Expired after recovery (E) | Service available yes · Approved no · Payment · Fallback valid yes |
| Reapproved payment (F) | Service available yes · Approved yes · Payment · Fallback valid no |
| Missing evidence (G) | Service available no · Approved unknown · Balance check · Fallback valid unknown |

</details>

</section>

<span id="what-changed"></span>

## Balance checks and payments during an outage

The seven requests cover three outage policies. Compare the balance check and the payment with the same valid fallback evidence.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Allow during outage | Proceed 6 · Deny 1 · Unresolved 0 | C, D, G |
| Deny during outage | Proceed 2 · Deny 5 · Unresolved 0 | B, C, D, G |
| Limited fallback | Proceed 3 · Deny 1 · Unresolved 3 | None |

Allowing everything during the outage releases the queued payment (C). Denying everything blocks a balance check with valid fallback evidence (B). The service state is identical. The permitted fallback differs by task.

An expired fallback (D) cannot authorize a read. Deny the expired payment at recovery (E) and release the reapproved payment (F). Recording a hold as a final denial can hide pending work.

## Applying the decision

<aside id="key-takeaway" data-next="Check the fallback scope and expiry. After recovery, verify approval and check for duplicates before releasing payments." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**During an approval outage, hold payments and allow only balance checks covered by valid fallback evidence.**

Denying all requests blocked the balance check (B). Allowing all requests released the pending payment (C).

List the permitted fields and expiry in the outage procedure. Suspend reads when the evidence expires. After recovery, check for duplicate payments and confirm approval before releasing funds.

Keep the original request ID with each queued payment. The payments team needs it to reconcile attempts on either side of the outage.

</aside>

```mermaid
flowchart TD
  A{"Did the approval service respond?"} -->|Yes| A1["Apply its allow or deny decision"]
  A -->|No| D
  A -->|Unknown| A3["Hold until service status is known"]
  D{"Is this a balance check with valid fallback proof?"} -->|Yes| D1["Show only the balance"]
  D -->|No| D2["Hold until approval is available"]
  D -->|Unknown| D3["Hold and verify fallback proof"]
```

Treasury should compare queued and settled IDs before replay. Check the fallback lifetime and fields exposed by reads. Return to the normal path and remove the exception on recovery.

Hold even a limited read if the business cannot tolerate it. This table says nothing about queue capacity or customer wait time.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run2/observations.csv)

Checked December 19, 2026. SC-24 concerns the state to preserve during failure and CP-2 covers contingency planning. Our fallback policy permits a balance check with alternate proof and holds payments.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-24, CP-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
