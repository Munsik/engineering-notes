---
title: "Should a security outage stop the business?"
description: "Decide which reads may continue and which payments must wait during an approval outage."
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
  label: "04. Should a security outage stop the business?"
  order: 4
related:
  - security/architecture/01-control-placement
  - security/assurance/01-enforcement-proof
---

During an approval outage a customer wants a balance and treasury requests a payment. What breaks if both are stopped? Who should authorize the queued payment when service returns?

[Try the cases](#decision-13) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/plan.json)

## Conditions for the exercise

<section id="decision-13" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;]}" data-methods="[&quot;Allow during outage&quot;, &quot;Deny during outage&quot;, &quot;Limited fallback&quot;]" data-outcomes="[&quot;Proceed&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="2">

**Is the online decision available??**

Read 1 means a preapproved limited view. During an outage it may continue with valid fallback evidence. Payment 0 must wait. When online, follow the live decision. A failed lookup differs from an explicit denial.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Approved payment (A) | Online 1 · Approved 1 · Limited view 0 · Fallback valid 0 |
| Balance view (B) | Online 0 · Approved Unknown · Limited view 1 · Fallback valid 1 |
| Queued payment (C) | Online 0 · Approved Unknown · Limited view 0 · Fallback valid 1 |
| Expired fallback (D) | Online 0 · Approved Unknown · Limited view 1 · Fallback valid 0 |
| Expired after recovery (E) | Online 1 · Approved 0 · Limited view 0 · Fallback valid 1 |
| Reapproved payment (F) | Online 1 · Approved 1 · Limited view 0 · Fallback valid 0 |
| Missing evidence (G) | Online 0 · Approved Unknown · Limited view 1 · Fallback valid Unknown |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Allow during outage | Proceed 6 · Deny 1 · Unresolved 0 | C, D, G |
| Deny during outage | Proceed 2 · Deny 5 · Unresolved 0 | B, C, D, G |
| Limited fallback | Proceed 3 · Deny 1 · Unresolved 3 | None |

Allowing everything during the outage releases the queued payment (C). Denying everything blocks a balance check with valid fallback evidence (B). The service state is identical. The permitted fallback differs by task.

An expired fallback (D) cannot authorize a read. Deny the expired payment at recovery (E) and release the reapproved payment (F). Recording a hold as a final denial can hide pending work.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Is the online decision available??"}
  A -->|Yes| B["Use the current decision"]
  A -->|No| C["Permit documented limited reads only"]
```

Treasury should compare queued and settled IDs before replay. Check the fallback lifetime and fields exposed by reads. Return to the normal path and remove the exception on recovery.

Hold even a limited read if the business cannot tolerate it. This table says nothing about queue capacity or customer wait time.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-24, CP-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
