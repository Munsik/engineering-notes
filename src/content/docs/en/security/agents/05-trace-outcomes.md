---
title: "How far can you trace an AI agent’s work?"
description: "Match an agent’s completion claim to the tool response and business ledger."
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
  label: "05. How far can you trace an AI agent’s work?"
  order: 5
related:
  - security/agents/04-delegation-chain
  - security/assurance/02-log-receipts
---

An agent announces a refund. There are two tool calls and no reply to the first. What evidence lets an operator say the customer was refunded exactly once?

[Try the cases](#decision-30) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/plan.json).

## Conditions for the exercise

<section id="decision-30" data-reasons="{&quot;A&quot;:&quot;One refund matches the request ID.&quot;,&quot;B&quot;:&quot;The message says complete but the closed ledger shows no refund. Check settlement.&quot;,&quot;C&quot;:&quot;Two refunds posted. Stop retries and investigate the duplicate.&quot;,&quot;D&quot;:&quot;One refund posted despite the lost response.&quot;,&quot;E&quot;:&quot;Link the refund to this request before counting it.&quot;,&quot;F&quot;:&quot;Pause retries until the ledger can be checked.&quot;,&quot;G&quot;:&quot;The restored ledger confirms exactly one refund.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Agent message&quot;, &quot;Tool response&quot;, &quot;Linked ledger&quot;]" data-outcomes="[&quot;Single refund proven&quot;, &quot;Criteria failed&quot;, &quot;Unresolved&quot;]" data-start="1">

**Is exactly one refund linked to this request?**

Link the request, actor and tool call to the same business operation. Require exactly one refund for that request in the closed ledger. Tool replies are intermediate evidence. An unavailable ledger leaves the count unknown.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Normal refund (A) | Completion message yes · Tool success yes · Linked request yes · Ledger count 1 |
| Accepted for processing (B) | Completion message yes · Tool success yes · Linked request yes · Ledger count 0 |
| Duplicate retry (C) | Completion message yes · Tool success yes · Linked request yes · Ledger count 2 |
| Lost response (D) | Completion message no · Tool success no · Linked request yes · Ledger count 1 |
| Missing link (E) | Completion message yes · Tool success yes · Linked request unknown · Ledger count 1 |
| Ledger unavailable (F) | Completion message yes · Tool success yes · Linked request yes · Ledger count unknown |
| Recovery check (G) | Completion message yes · Tool success yes · Linked request yes · Ledger count 1 |

</details>

</section>

<span id="what-changed"></span>

## Different refund counts after identical success messages

For these seven requests, proof of a single posting requires exactly one linked ledger entry. The exercise does not verify amounts or credit to the customer.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Agent message | Single refund proven 6 · Criteria failed 1 · Unresolved 0 | B, C, D, E, F |
| Tool response | Single refund proven 6 · Criteria failed 1 · Unresolved 0 | B, C, D, E, F |
| Linked ledger | Single refund proven 3 · Criteria failed 2 · Unresolved 2 | None |

The normal refund (A), queued request (B) and duplicate retry (C) all have a completion message and a successful tool reply. Ledger counts are one, zero and two. Moving from text to the tool response alone cannot separate them.

The lost reply (D) has neither intermediate signal but one linked refund. A missing key (E) leaves the owner of a single entry uncertain. Treating an inaccessible ledger (F) as zero could trigger a second refund.

## Applying the decision

<aside id="key-takeaway" data-next="Before retrying, look up posted amounts, refund counts and pending work by request ID." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before retrying a refund, check the count and amount already posted for that request ID.**

The agent and tool both reported success. The ledger showed 1 refund for the normal request (A), 0 for the pending request (B) and 2 after a duplicate retry (C).

If the ledger is unavailable, hold the retry. If it shows zero entries, check for pending work. Match a single entry to the approved amount. For two entries, stop retries and request a correction. Confirm customer credit separately with the payment provider.

Look up the original refund ID with the payment processor before resubmitting a request that timed out. Success on the second call leaves the first outcome unresolved.

</aside>

```mermaid
flowchart TD
  A{"Can the request, caller and tool invocation be linked?"} -->|Yes| D
  A -->|No| A2["Single refund unproven"]
  A -->|Unknown| A3["Pause retries and recover the links"]
  D{"Exactly one matching refund in the closed ledger?"} -->|Yes| D1["Confirm one refund and verify receipt"]
  D -->|No| D2["Pause retries and check for missing or duplicate refunds"]
  D -->|Unknown| D3["Pause retries and recover the ledger"]
```

Join request ID, delegating identity, attempt IDs and refund reference. Pause retries until the ledger can be reconciled. Have an authorized operator correct duplicates and verify the result.

If the ledger only records intake, the evidence supports a single acceptance. A customer credit needs additional confirmation from the payment provider.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/run2/observations.csv)

Checked December 19, 2026. AU-3 and AU-6.3 address record content and correlation. IR-5 concerns incident tracking. This exercise checks the closed ledger to count the refunds actually posted.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-3, AU-6.3, IR-5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
