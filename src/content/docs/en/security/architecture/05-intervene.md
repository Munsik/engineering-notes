---
title: "When should you block an action and when should you investigate?"
description: "Check the ledger when a payment alert fires. Separate payments that can still be stopped from settled transfers that require investigation and recovery."
translatedFrom: 86c30abf1f3fbf16fd112accf0d1aa8cc1a8c395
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
  label: "05. When should you block an action and when should you investigate?"
  order: 5
related:
  - security/architecture/04-outage-policy
  - security-detection/05-alert-exceptions
---

Two suspicious payments are flagged. One is awaiting release and the other has settled. What gets missed if both tickets are closed as blocked?

[Try the cases](#decision-20) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/plan.json).

## Conditions for the exercise

<section id="decision-20" data-reasons="{&quot;A&quot;:&quot;The violation is confirmed and settlement is still pending. Stop payment.&quot;,&quot;B&quot;:&quot;The payment has settled. Verify the outcome and assess recovery options.&quot;,&quot;C&quot;:&quot;The emergency payment is authorized. An alert alone is insufficient to block it.&quot;,&quot;D&quot;:&quot;Hold payment while you recover the missing evidence.&quot;,&quot;E&quot;:&quot;A separate report confirmed a violation while the payment can still be stopped.&quot;,&quot;F&quot;:&quot;The retry repeats a confirmed violation and can still be stopped.&quot;,&quot;G&quot;:&quot;The recovered evidence confirms a legitimate payment.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Block on alert&quot;, &quot;Check stage&quot;, &quot;Check evidence&quot;]" data-outcomes="[&quot;Reject now&quot;, &quot;No current block&quot;, &quot;Unresolved&quot;]" data-start="1">

**Can this request still be stopped?**

Reject a confirmed violation while payment is still pending. Hold uncertain requests and let valid ones proceed. After settlement, verify the outcome and assess recovery options.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Violation pending (A) | Alert yes · Can still block yes · Violation yes |
| Violation settled (B) | Alert yes · Can still block no · Violation yes |
| Approved emergency (C) | Alert yes · Can still block yes · Violation no |
| Missing evidence (D) | Alert yes · Can still block yes · Violation unknown |
| Confirmed by report (E) | Alert no · Can still block yes · Violation yes |
| Retry after denial (F) | Alert yes · Can still block yes · Violation yes |
| Evidence restored (G) | Alert yes · Can still block yes · Violation no |

</details>

</section>

<span id="what-changed"></span>

## The last chance to stop a payment

For each of seven payments the question is whether to reject it now. Investigations and recovery are separate decisions.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Block on alert | Reject now 6 · No current block 1 · Unresolved 0 | B, C, D, E, G |
| Check stage | Reject now 5 · No current block 2 · Unresolved 0 | C, D, E, G |
| Check evidence | Reject now 3 · No current block 3 · Unresolved 1 | None |

Pending payment A and settled payment B have the same alert. Only A can still be rejected. B still requires an impact review and a check for further payments.

Checking stage alone rejects the emergency (C) and misses the independently confirmed report (E). Keep the missing evidence case (D) pending until restored records (G) justify release.

## Applying the decision

<aside id="key-takeaway" data-next="Look up the payment ID in the ledger. If funds have settled, check recovery options." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**When a payment alert arrives, check the ledger for funds you can still stop.**

A pending payment and a settled transfer triggered identical alerts. Only the pending payment could still be stopped.

Ask the authorized operator to stop a confirmed violation while it is pending and verify the result. For settled funds, investigate recovery and further payments. Exclude the transfer from the blocked count.

Record when the stop was requested and when it took effect. Route payments completed in between to the recovery team.

</aside>

```mermaid
flowchart TD
  A{"Can payment still be stopped?"} -->|Yes| D
  A -->|No| A2["Check settlement and recovery options"]
  A -->|Unknown| A3["Verify payment status in the ledger"]
  D{"Is a violation confirmed?"} -->|Yes| D1["Reject now"]
  D -->|No| D2["Proceed with valid payment"]
  D -->|Unknown| D3["Hold until evidence is available"]
```

Reconcile the current state against settlement records. Ask payments operations about recovery of settled funds and link retries to the original payment ID.

An analyst without blocking authority should request an urgent hold. Reconcile payments completed between the block request and its actual enforcement.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/run2/observations.csv)

Checked December 19, 2026. We apply incident handling (IR-4) and risk assessment (RA-3) to payments. The provider’s processing state and agreement determine when a payment can still be stopped.

[NIST SP 800-53 Rev. 5 (5.2.0) · IR-4, RA-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
