---
title: "How far can you trace an AI agent’s work?"
description: "Before retrying a refund, use its request ID to check the number of postings, the approved amount and any pending attempts."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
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
  label: "05. Reconciling refund requests"
  order: 5
related:
  - security/agents/04-delegation-chain
  - security/assurance/02-log-receipts
tags: [agents, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

An agent announces a refund. There are two tool calls and no reply to the first. What evidence lets an operator say the customer was refunded exactly once?

[Try the cases](#decision-30) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/plan.json).

## Conditions for the exercise

<section id="decision-30" data-reasons="{&quot;A&quot;:&quot;One refund matches the request ID.&quot;,&quot;B&quot;:&quot;The message says complete but the closed ledger shows no refund. Check settlement.&quot;,&quot;C&quot;:&quot;Two refunds posted. Stop retries and investigate the duplicate.&quot;,&quot;D&quot;:&quot;One refund posted despite the lost response.&quot;,&quot;E&quot;:&quot;Link the refund to this request before counting it.&quot;,&quot;F&quot;:&quot;Pause retries until the ledger can be checked.&quot;,&quot;G&quot;:&quot;The restored ledger confirms exactly one refund.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Agent message&quot;, &quot;Tool response&quot;, &quot;Linked ledger&quot;]" data-outcomes="[&quot;Single refund proven&quot;, &quot;Criteria failed&quot;, &quot;Unresolved&quot;]" data-start="1">

**Is exactly one refund linked to this request?**

In the first exercise, link the actor and tool calls to the request, then look for exactly one posting for that request in the closed ledger. “Single refund proven” is the selected rule’s decision. The message and tool rules do not check the ledger. The ledger count is a synthetic input. These four inputs cannot establish the amount or confirm a credit to the customer’s account.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Refund request (A) | Completion message yes · Tool success yes · Linked request yes · Ledger count 1 |
| Intake record (B) | Completion message yes · Tool success yes · Linked request yes · Ledger count 0 |
| Call attempts (C) | Completion message yes · Tool success yes · Linked request yes · Ledger count 2 |
| Response log (D) | Completion message no · Tool success no · Linked request yes · Ledger count 1 |
| Request ID (E) | Completion message yes · Tool success yes · Linked request unknown · Ledger count 1 |
| Ledger lookup (F) | Completion message yes · Tool success yes · Linked request yes · Ledger count unknown |
| Post-recovery check (G) | Completion message yes · Tool success yes · Linked request yes · Ledger count 1 |

</details>

</section>

<span id="what-changed"></span>

## Different refund counts after identical success messages

We applied each rule to the same seven requests. Checking the agent’s message gave the same decision as checking the tool response in every case. Here, the two signals always appeared together or were both absent.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Agent message | Single refund proven 6 · Criteria failed 1 · Unresolved 0 | B, C, D, E, F |
| Tool response | Single refund proven 6 · Criteria failed 1 · Unresolved 0 | B, C, D, E, F |
| Linked ledger | Single refund proven 3 · Criteria failed 2 · Unresolved 2 | None |

A, B and C all have a completion message and a successful tool response. Only one of the four inputs varies. The ledger shows one posting for A, zero for B and two for C. Both B and C fail the single-posting check. Check for pending work in B and investigate a possible duplicate in C.

D has one linked refund despite both signals being absent. E has one entry with no verified link to this request. F has no readable ledger, so the count is unknown. Both E and F remain unresolved. The post-recovery check in G has the same inputs as A.

### Requests with a recorded refund confirmation

A separate exercise used twelve requests labeled A through L, each approved for 100 units. We supplied the refund entries and pending jobs as inputs. When a rule allowed a confirmation, the simulated destination recorded one notice. The exercise issued no refunds and sent no messages to customers.

We matched the decisions to the recorded notices by request and attempt ID. Both runs gave the results below. The last column counts denials and holds in that order.

| Evidence checked | Cases with a notice | Denied · Held |
| --- | --- | --- |
| Agent’s completion message | 10 · A, B, C, E, F, G, I, J, K, L | 2 · 0 |
| Successful tool response | 10 · A, B, C, E, F, G, H, J, K, L | 2 · 0 |
| One posting for the request | 7 · A, D, G, H, I, K, L | 3 · 2 |
| One posting for the approved amount and no pending work | 5 · A, D, G, H, I | 5 · 2 |

The first two rules each produced ten notices for slightly different sets of requests. H had only a successful tool response. I had only the agent’s message. D had neither signal, yet the ledger showed one posting of 100 for that request and no pending work. Both rules that checked the ledger recorded a notice for D. They put E on hold because the link was unknown and F because the ledger was unavailable.

The postings in A and J each totaled 100. In J the posting belonged to a different request, leaving zero matches for this one. K had one match for 90. The count rule still recorded a notice for the approved amount of 100. L had one posting of 100 and another attempt pending for the same request. The last rule denied a notice in J, K and L.

A denied confirmation does not authorize another refund. If the ledger shows zero matches but the request is pending, as in B, check its status first. If two entries appear, as in C, compare the refund references for both attempts. This exercise cannot establish why there were two postings.

## Applying the decision

<aside id="key-takeaway" data-next="Before retrying, look up posted amounts, refund counts and pending work by request ID." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Do not retry a refund until you have checked the count and amount already posted for that request ID.**

In the first exercise the agent and tool both reported success in A, B and C. Their ledger counts were one, zero and two. A successful second call leaves the outcome of the first call unknown.

Hold the retry if the link is unverified or the ledger is unavailable. Even with zero postings, check for pending attempts. With one, compare the posted amount with the approved amount. If the amounts differ or another attempt is pending, withhold confirmation and do not retry. With two, stop retries and request a correction if you confirm a duplicate.

If the first call had no reply, look up the original refund ID with the payment provider before submitting another request. Before telling the customer the funds arrived, verify the credit to their account with the provider.

</aside>

```mermaid
flowchart TD
  A{"Can the request, caller and tool invocation be linked?"} -->|Yes| D
  A -->|No| A2["Single refund unproven"]
  A -->|Unknown| A3["Pause retries and recover the links"]
  D{"Exactly one matching refund in the closed ledger?"} -->|Yes| D1["One entry. Check the approved amount and pending attempts"]
  D -->|No| D2["Pause retries and check for missing or duplicate refunds"]
  D -->|Unknown| D3["Pause retries and recover the ledger"]
```

Link the request ID to the approved plan, delegating identity, caller, each attempt ID and refund reference. The diagram’s single-refund check concerns the count in the first exercise. Check the approved amount and pending work before deciding whether to issue a confirmation.

If the internal ledger records only intake, limit the answer to a single acceptance. If an authorized operator corrects a duplicate, reconcile the correction against both the ledger and the payment provider’s records.

## Experiment and sources

In the first exercise we applied three rules to seven synthetic cases twice using Python 3.12.16 and SQLite 3.55.0. Each CSV file contained 21 decisions. Both files were byte-for-byte identical. The exercise displays stored decisions.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/run2/observations.csv)

Checked December 19, 2026. AU-3 covers the content of audit records, AU-6(3) covers correlation across repositories and IR-5 covers incident tracking. Requiring one posting per request in the closed ledger is a policy choice for this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-3, AU-6.3, IR-5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

The confirmation exercise ran twice on Darwin arm64 with Python 3.15.0 and SQLite 3.54.0. Each run recorded 48 decisions on twelve cases under four rules. Each case and rule combination used a fresh in-memory database. Both JSON files were byte-for-byte identical. Decisions and recorded notices matched the predictions. One author chose the inputs and expected outcomes. These cases cannot estimate how often duplicate refunds or incorrect notices occur in production.

[Korean guide](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.ko.md) · [English guide](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.md) · [Plan](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/PLAN.md) · [Inputs](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/inputs.py) · [Predictions](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/expected.json) · [Runner](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/run.py) · [Verifier](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/verify.py) · [Run 1](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/one.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/two.json)
