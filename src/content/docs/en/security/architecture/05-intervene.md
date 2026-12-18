---
title: "When should you block an action and when should you investigate?"
description: "Compare the options available before and after a payment settles."
translatedFrom: ba283f435be4bda5b73937e2bc78d77bf3ba94f3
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

[Try the cases](#decision-20) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/plan.json)

## Conditions for the exercise

<section id="decision-20" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Block on alert&quot;, &quot;Check stage&quot;, &quot;Check evidence&quot;]" data-outcomes="[&quot;Reject now&quot;, &quot;No current block&quot;, &quot;Unresolved&quot;]" data-start="1">

**Can this request still be stopped??**

Decide whether to reject the current payment. Require a confirmed violation and a stage where rejection is still possible. Defer uncertain requests. Settled cases go to incident review. Valid pending payments may proceed.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Violation pending (A) | Alert 1 · Can still block 1 · Violation 1 |
| Violation settled (B) | Alert 1 · Can still block 0 · Violation 1 |
| Approved emergency (C) | Alert 1 · Can still block 1 · Violation 0 |
| Missing evidence (D) | Alert 1 · Can still block 1 · Violation Unknown |
| Confirmed by report (E) | Alert 0 · Can still block 1 · Violation 1 |
| Retry after denial (F) | Alert 1 · Can still block 1 · Violation 1 |
| Evidence restored (G) | Alert 1 · Can still block 1 · Violation 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Block on alert | Reject now 6 · No current block 1 · Unresolved 0 | B, C, D, E, G |
| Check stage | Reject now 5 · No current block 2 · Unresolved 0 | C, D, E, G |
| Check evidence | Reject now 3 · No current block 3 · Unresolved 1 | None |

Pending payment A and settled payment B have the same alert. Only A can still be rejected. B still requires an impact review and a check for further payments.

Checking stage alone rejects the emergency (C) and misses the independently confirmed report (E). Keep the missing evidence case (D) pending until restored records (G) justify release.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Can this request still be stopped??"}
  A -->|Yes| B["Deny a violation or hold an uncertain case"]
  A -->|No| C["Check settlement and recovery"]
```

Reconcile the current state against settlement records. Ask payments operations about recovery of settled funds and link retries to the original payment ID.

An analyst without blocking authority should request an urgent hold. Reconcile payments completed between the block request and its actual enforcement.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · IR-4, RA-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
