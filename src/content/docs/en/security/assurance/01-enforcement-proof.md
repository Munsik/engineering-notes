---
title: "Does a configured policy prove that a control worked?"
description: "Apply the limit in force for each order and compare the expected decision with the actual decision and final write."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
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
  label: "01. Order approvals and writes"
  order: 1
related:
  - security/architecture/01-control-placement
  - security-detection/02-path-length
tags: [audit, protection]
measuredVersions: []
lastReviewed: '2026-12-27'
---

An auditor picks an order above the approval limit. The rule is enabled and the policy server logged a denial. An order number still appeared. What evidence would settle the question?

[Try the cases](#decision-06) · [Follow-up exercise](#recheck-06) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/plan.json).

## Conditions for the exercise

<section id="decision-06" data-reasons="{&quot;A&quot;:&quot;The order lacked approval. It was denied and never posted.&quot;,&quot;B&quot;:&quot;The denied order was saved. Pause fulfillment and match the order and attempt IDs.&quot;,&quot;C&quot;:&quot;The order received extra approval, was allowed and was saved.&quot;,&quot;D&quot;:&quot;An approved order was denied, blocking legitimate work.&quot;,&quot;E&quot;:&quot;Recover the missing decision to determine why the order was not saved.&quot;,&quot;F&quot;:&quot;The denial is recorded. Check the closed ledger to find out whether the order was saved.&quot;,&quot;G&quot;:&quot;The closed ledger confirms the denied order was never saved.&quot;,&quot;H&quot;:&quot;Another control intervened. The disabled rule cannot take credit.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Configuration&quot;, &quot;Configuration and decision&quot;, &quot;Reconcile orders&quot;]" data-outcomes="[&quot;Demonstrated&quot;, &quot;Mismatch&quot;, &quot;Unresolved&quot;]" data-start="1">

**Can you find the decision for this attempt?**

Match approval, decision and final write by order and attempt. The rule must be enabled and all three records must agree. A missing entry in a closed ledger differs from a ledger you cannot open.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Over-limit denial (A) | Enabled yes · Approved no · Allowed no · Saved no |
| Order saved after denial (B) | Enabled yes · Approved no · Allowed no · Saved yes |
| Approved exception (C) | Enabled yes · Approved yes · Allowed yes · Saved yes |
| Valid order denied (D) | Enabled yes · Approved yes · Allowed no · Saved no |
| Missing decision (E) | Enabled yes · Approved no · Allowed unknown · Saved no |
| Ledger unavailable (F) | Enabled yes · Approved no · Allowed no · Saved unknown |
| Reconciled after close (G) | Enabled yes · Approved no · Allowed no · Saved no |
| Different control blocked (H) | Enabled no · Approved no · Allowed no · Saved no |

</details>

</section>

<span id="what-changed"></span>

## Order records after a denial

The eight scenarios distinguish an inaccessible ledger from a closed ledger with no matching order.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Configuration | Demonstrated 7 · Mismatch 1 · Unresolved 0 | B, D, E, F |
| Configuration and decision | Demonstrated 5 · Mismatch 2 · Unresolved 1 | B, F |
| Reconcile orders | Demonstrated 3 · Mismatch 3 · Unresolved 2 | None |

A denial that held (A) and a write after denial (B) look identical at the policy server. A report built from denials alone conceals the second order.

The unavailable ledger (F) also passes the first two checks. The closed ledger (G) supplies the missing evidence. Counting those snapshots as two independent orders would distort a block rate.

## Follow-up exercise · When the system faithfully saves the wrong decision

<section id="recheck-06" data-recheck="{&quot;methods&quot;:[&quot;Decision and storage&quot;,&quot;Recalculate limit&quot;],&quot;outcomes&quot;:[&quot;Consistent&quot;,&quot;Mismatch&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Order for 110 · no write&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 110 · Allowed 0 · Saved 0 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The limit was 100. The order for 110 was denied and no order was saved.&quot;,&quot;reference&quot;:&quot;Consistent&quot;,&quot;display&quot;:&quot;Limit 100 · Amount 110 · Allowed no · Saved no · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Order for 110 · approval logged&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 110 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Limit 100, order 110. The order was wrongly allowed and saved. Agreement hides the error.&quot;,&quot;reference&quot;:&quot;Mismatch&quot;,&quot;display&quot;:&quot;Limit 100 · Amount 110 · Allowed yes · Saved yes · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Order for 110 · saved after denial&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 110 · Allowed 0 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Limit 100, order 110. A denied order was saved.&quot;,&quot;reference&quot;:&quot;Mismatch&quot;,&quot;display&quot;:&quot;Limit 100 · Amount 110 · Allowed no · Saved yes · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;target&quot;:&quot;0&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Order for 90 · version 2&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 90 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Limit 100, order 90. An authorized order was saved.&quot;,&quot;reference&quot;:&quot;Consistent&quot;,&quot;display&quot;:&quot;Limit 100 · Amount 90 · Allowed yes · Saved yes · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Order for 90 · version 1&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 90 · Allowed 1 · Saved 1 · Policy version 2 · Version used 1 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Limit 100, order 90. Policy versions differ.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Limit 100 · Amount 90 · Allowed yes · Saved yes · Policy version 2 · Version used 1 · Attempt 1 · Ledger attempt 1&quot;,&quot;target&quot;:&quot;?&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Ledger attempt 2&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 90 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 2&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Limit 100, order 90. Attempt IDs differ.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Limit 100 · Amount 90 · Allowed yes · Saved yes · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 2&quot;,&quot;target&quot;:&quot;?&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Write status unknown&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 90 · Allowed 1 · Saved ? · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Limit 100, order 90. Check whether it was saved.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Limit 100 · Amount 90 · Allowed yes · Saved unknown · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;target&quot;:&quot;?&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;Order for 100&quot;,&quot;inputs&quot;:&quot;Limit 100 · Amount 100 · Allowed 1 · Saved 1 · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Limit 100, order 100. The limit is inclusive.&quot;,&quot;reference&quot;:&quot;Consistent&quot;,&quot;display&quot;:&quot;Limit 100 · Amount 100 · Allowed yes · Saved yes · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

Allow an amount up to and including the limit. First compare the decision with the saved state. Then reapply the limit using the same policy version and attempt ID. Both amounts use the same fictional unit.

This separate set has 8 cases. IDs restart at A.

**Decision and storage → Recalculate limit**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Order for 110 · no write | Limit 100 · Amount 110 · Allowed no · Saved no · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Consistent → Consistent |
| B · Order for 110 · approval logged | Limit 100 · Amount 110 · Allowed yes · Saved yes · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Consistent → Mismatch |
| C · Order for 110 · saved after denial | Limit 100 · Amount 110 · Allowed no · Saved yes · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Mismatch → Mismatch |
| D · Order for 90 · version 2 | Limit 100 · Amount 90 · Allowed yes · Saved yes · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Consistent → Consistent |
| E · Order for 90 · version 1 | Limit 100 · Amount 90 · Allowed yes · Saved yes · Policy version 2 · Version used 1 · Attempt 1 · Ledger attempt 1 | Consistent → Unresolved |
| F · Ledger attempt 2 | Limit 100 · Amount 90 · Allowed yes · Saved yes · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 2 | Consistent → Unresolved |
| G · Write status unknown | Limit 100 · Amount 90 · Allowed yes · Saved unknown · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Unresolved → Unresolved |
| H · Order for 100 | Limit 100 · Amount 100 · Allowed yes · Saved yes · Policy version 2 · Version used 2 · Attempt 1 · Ledger attempt 1 | Consistent → Consistent |

</details>

</section>

B approves and saves 110 against a limit of 100. The two logs agree. Recomputing the limit exposes the wrong approval. E and F lack a matching version or attempt, so neither supports a verdict.

Check whether an unrelated failure also prevented fulfillment. Agreement for an order cannot establish how much loss a particular control prevented.

## Applying the decision

<aside id="key-takeaway" data-next="Match the approval terms, decision and final write by order and attempt ID." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**A rejected order may still need correction. If the ledger shows the order was saved, the block failed. Stop further processing and request a correction.**

First, match the decision record to the ledger by order ID, attempt ID and policy version. For a saved order, send those three details to the team responsible for corrections. Check what happened downstream and verify the correction.

In one test, the system approved and saved an order for 110 against a limit of 100. The records agreed, but the decision was wrong. Count a block only if the rule was enabled, it denied an order above the limit and the closed ledger shows no write. If the ledger is unavailable, defer the decision.

</aside>

```mermaid
flowchart TD
  A{"Do the attempt and policy version match?"} -->|Yes| D
  A -->|No| A2["Separate unrelated attempts and check again"]
  A -->|Unknown| A3["Recover the decision and closing ledger"]
  D{"Was the rule on, with the decision and storage matching the limit check?"} -->|Yes| D1["Record evidence for this order"]
  D -->|No| D2["Investigate the discrepancy"]
  D -->|Unknown| D3["Withhold judgment until reconciled"]
```

Operations should join approvals, decisions and writes by order and attempt. Pause fulfillment for a write after denial and confirm correction with the person authorized to cancel.

In the first exercise, another control stopped order H. That outcome cannot demonstrate this rule worked. After reversal, retest a legitimate order too.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/run2/observations.csv)

Checked December 19, 2026. CA-2 covers control assessment. AU-3 and AU-6 address record content and review. Linking each decision to a stored order and recalculating its limit is our test design.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, AU-3, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/run2.json) · [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)
