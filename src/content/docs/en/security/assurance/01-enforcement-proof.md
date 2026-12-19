---
title: "Does a configured policy prove that a control worked?"
description: "Compare approval, decision and storage for each order and recompute its limit."
translatedFrom: fb81a67ed42dfd1ff3f04e849c8e192460bb9e45
head:
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/recheck.mjs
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

[Try the cases](#decision-06) · [Follow-up exercise](#recheck-06) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/plan.json)

## Conditions for the exercise

<section id="decision-06" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Configuration&quot;, &quot;Configuration and decision&quot;, &quot;Reconcile orders&quot;]" data-outcomes="[&quot;Demonstrated&quot;, &quot;Mismatch&quot;, &quot;Unresolved&quot;]" data-start="1">

**Can you find the decision for this attempt?**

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

## Follow-up exercise · When the system faithfully saves the wrong decision

<section id="recheck-06" data-recheck="{&quot;methods&quot;:[&quot;Decision and storage&quot;,&quot;Recalculate limit&quot;],&quot;outcomes&quot;:[&quot;Consistent&quot;,&quot;Mismatch&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Correct denial&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 110 · Allowed 0 · Saved 0 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Expected at this limit · Deny · Version and attempt match 1&quot;,&quot;reference&quot;:&quot;Consistent&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Wrong approval&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 110 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Expected at this limit · Deny · Version and attempt match 1&quot;,&quot;reference&quot;:&quot;Mismatch&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Saved after denial&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 110 · Allowed 0 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Expected at this limit · Deny · Version and attempt match 1&quot;,&quot;reference&quot;:&quot;Mismatch&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Valid order&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 90 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Expected at this limit · Allow · Version and attempt match 1&quot;,&quot;reference&quot;:&quot;Consistent&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Old policy&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 90 · Allowed 1 · Saved 1 · Policy version 2 · Version used 1 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Expected at this limit · Allow · Version and attempt match 0&quot;,&quot;reference&quot;:&quot;Unresolved&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Different attempt&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 90 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 2&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Expected at this limit · Allow · Version and attempt match 0&quot;,&quot;reference&quot;:&quot;Unresolved&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Missing outcome&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 90 · Allowed 1 · Saved ? · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Expected at this limit · Allow · Version and attempt match 1&quot;,&quot;reference&quot;:&quot;Unresolved&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;At limit&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 100 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Expected at this limit · Allow · Version and attempt match 1&quot;,&quot;reference&quot;:&quot;Consistent&quot;}},&quot;start&quot;:&quot;B&quot;}">

Allow an amount up to and including the limit. First compare the decision with the saved state. Then reapply the limit using the same policy version and attempt ID. Both amounts use the same fictional unit.

This separate set has 8 cases. IDs restart at A. For flags, 1 means yes, 0 means no and ? means unknown.

**Decision and storage → Recalculate limit**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Correct denial | Limit 100 · Amount 110 · Allowed 0 · Saved 0 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Consistent → Consistent |
| B · Wrong approval | Limit 100 · Amount 110 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Consistent → Mismatch |
| C · Saved after denial | Limit 100 · Amount 110 · Allowed 0 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Mismatch → Mismatch |
| D · Valid order | Limit 100 · Amount 90 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Consistent → Consistent |
| E · Old policy | Limit 100 · Amount 90 · Allowed 1 · Saved 1 · Policy version 2 · Version used 1 · Attempt 1 · Ledger attempt 1 | Consistent → Unresolved |
| F · Different attempt | Limit 100 · Amount 90 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 2 | Consistent → Unresolved |
| G · Missing outcome | Limit 100 · Amount 90 · Allowed 1 · Saved ? · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Unresolved → Unresolved |
| H · At limit | Limit 100 · Amount 100 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Consistent → Consistent |

</details>

</section>

B approves and saves 110 against a limit of 100. The two logs agree. Recomputing the limit exposes the wrong approval. E and F lack a matching version or attempt, so neither supports a verdict.

Check whether an unrelated failure also prevented fulfillment. Agreement for an order cannot establish how much loss a particular control prevented.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Can you find the decision for this attempt?"}
  A -->|Yes| B["Recalculate the limit and compare decision and storage"]
  A -->|No| C["Recover missing evidence first"]
```

Operations should join approvals, decisions and writes by order and attempt. Pause fulfillment for a write after denial and confirm correction with the person authorized to cancel.

In the first exercise, another control stopped order H. That outcome cannot demonstrate this rule worked. After reversal, retest a legitimate order too.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, AU-3, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/run2.json) · [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)
