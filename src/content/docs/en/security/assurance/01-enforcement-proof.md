---
title: "Does a configured policy prove that a control worked?"
description: "Match a blocking rule to the orders the business system actually saved."
translatedFrom: ef89dcfed699dfb8b164178faf425e48b0d481d9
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
  label: "01. Does a configured policy prove that a control worked?"
  order: 1
related:
  - security/architecture/01-control-placement
  - security-detection/02-path-length
---

An auditor picks an order above the approval limit. The rule is enabled and the policy server logged a denial. An order number still appeared. What evidence would settle the question?

[Try the cases](#decision-06) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/plan.json)

## Conditions for the exercise

<section id="decision-06" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Configuration&quot;, &quot;Configuration and decision&quot;, &quot;Reconcile orders&quot;]" data-outcomes="[&quot;Demonstrated&quot;, &quot;Mismatch&quot;, &quot;Unresolved&quot;]" data-start="1">

**Can you find the decision for this attempt??**

For each attempt require an enabled rule, a decision consistent with approval and a matching final write. A confirmed absence comes from a closed ledger. An inaccessible ledger leaves the result unknown.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Over-limit denial (A) | Enabled 1 · Approved 0 · Allowed 0 · Saved 0 |
| Order saved after denial (B) | Enabled 1 · Approved 0 · Allowed 0 · Saved 1 |
| Approved exception (C) | Enabled 1 · Approved 1 · Allowed 1 · Saved 1 |
| Valid order denied (D) | Enabled 1 · Approved 1 · Allowed 0 · Saved 0 |
| Missing decision (E) | Enabled 1 · Approved 0 · Allowed Unknown · Saved 0 |
| Ledger unavailable (F) | Enabled 1 · Approved 0 · Allowed 0 · Saved Unknown |
| Reconciled after close (G) | Enabled 1 · Approved 0 · Allowed 0 · Saved 0 |
| Different control blocked (H) | Enabled 0 · Approved 0 · Allowed 0 · Saved 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Configuration | Demonstrated 7 · Mismatch 1 · Unresolved 0 | B, D, E, F |
| Configuration and decision | Demonstrated 5 · Mismatch 2 · Unresolved 1 | B, F |
| Reconcile orders | Demonstrated 3 · Mismatch 3 · Unresolved 2 | None |

A denial that held (A) and a write after denial (B) look identical at the policy server. A report built from denials alone conceals the second order.

The unavailable ledger (F) also passes the first two checks. The closed ledger (G) supplies the missing evidence. Counting those snapshots as two independent orders would distort a block rate.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Can you find the decision for this attempt??"}
  A -->|Yes| B["Reconcile the final order state"]
  A -->|No| C["Recover missing evidence first"]
```

Operations should join approvals, decisions and writes by order and attempt. Pause fulfillment for a write after denial and confirm correction with the person authorized to cancel.

Another control stopped order H. That outcome cannot demonstrate this rule worked. After reversal, retest a legitimate order too.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, AU-3, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
