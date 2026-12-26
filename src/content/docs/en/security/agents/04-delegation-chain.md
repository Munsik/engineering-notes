---
title: "How should agents pass authority to one another?"
description: "Check both the original grant and the delegated subtask when handing off work."
translatedFrom: 0484fa5a28e211443bfeef835eb7a6b6492b36a7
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
  label: "04. How should agents pass authority to one another?"
  order: 4
related:
  - security/agents/01-agent-scope
  - security/agents/03-approval-drift
---

An employee requests a summary of one contract. The first agent hands retrieval to another agent that can read the whole department’s archive. How much may it retrieve for this assignment?

[Try the cases](#decision-29) · [Follow-up exercise](#recheck-29) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/plan.json).

## Conditions for the exercise

<section id="decision-29" data-reasons="{&quot;A&quot;:&quot;Both grants cover this single read.&quot;,&quot;B&quot;:&quot;The original grant covers one contract. It excludes a department-wide search.&quot;,&quot;C&quot;:&quot;The search task does not include sending.&quot;,&quot;D&quot;:&quot;The original requester did not authorize further delegation.&quot;,&quot;E&quot;:&quot;The worker lost permission to act.&quot;,&quot;F&quot;:&quot;Recover the original request to verify its scope.&quot;,&quot;G&quot;:&quot;The action exceeds the restored original grant.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Worker only&quot;, &quot;Add last grant&quot;, &quot;Check full chain&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Does the original grant allow delegation?**

The first exercise covers one handoff. Check the worker’s rights, the original assignment, the subtask and permission to delegate again. What evidence would you look for if the original request were missing, as in F?

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Single contract (A) | Worker right yes · Original scope yes · Subtask scope yes · Delegation allowed yes |
| Department search (B) | Worker right yes · Original scope no · Subtask scope yes · Delegation allowed yes |
| Retrieval worker sends (C) | Worker right yes · Original scope yes · Subtask scope no · Delegation allowed yes |
| Delegation prohibited (D) | Worker right yes · Original scope yes · Subtask scope yes · Delegation allowed no |
| Worker revoked (E) | Worker right no · Original scope yes · Subtask scope yes · Delegation allowed yes |
| Missing parent request (F) | Worker right yes · Original scope unknown · Subtask scope yes · Delegation allowed yes |
| Retry after recovery (G) | Worker right yes · Original scope no · Subtask scope yes · Delegation allowed yes |

</details>

</section>

<span id="what-changed"></span>

## Permissions that survive each delegation

These seven requests compare the original assignment with the delegated task. The follow-up adds an intermediate grant.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Worker only | Execute 6 · Deny 1 · Unresolved 0 | B, C, D, F, G |
| Add last grant | Execute 5 · Deny 2 · Unresolved 0 | B, D, F, G |
| Check full chain | Execute 1 · Deny 5 · Unresolved 1 | None |

The worker and subtask both allow the department search (B). Only the one-contract parent request exposes the expansion. Conversely, an operation permitted to the parent can still exceed the retrieval subtask (C).

A delegation ban (D) stops an otherwise valid search. A prior grant cannot restore a revoked worker right (E). The missing parent request (F) reveals a scope mismatch only on recovery (G).

## Follow-up exercise · A missing intermediate grant

<section id="recheck-29" data-recheck="{&quot;methods&quot;:[&quot;Endpoints only&quot;,&quot;Include middle grant&quot;],&quot;outcomes&quot;:[&quot;Execute&quot;,&quot;Deny&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Valid chain&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Middle scope yes · Middle revoked no · Minutes until expiry 3&quot;,&quot;reference&quot;:&quot;Execute&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 2 · Expiry minute 5&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Narrower middle grant&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 0 · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope no · Middle revoked no · Minutes until expiry 3&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope no · Middle revoked no · Run minute 2 · Expiry minute 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Missing middle record&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope ? · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Middle scope unknown · Middle revoked no · Minutes until expiry 3&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope unknown · Middle revoked no · Run minute 2 · Expiry minute 5&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Middle grant revoked&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 1 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope yes · Middle revoked yes · Minutes until expiry 3&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked yes · Run minute 2 · Expiry minute 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;At expiry&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 5 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope yes · Middle revoked no · Minutes until expiry 0&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 5 · Expiry minute 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Delegation prohibited&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 0 · Middle scope 1 · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope yes · Middle revoked no · Minutes until expiry 3&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed no · Middle scope yes · Middle revoked no · Run minute 2 · Expiry minute 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;New expiry approved&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 5 · Expiry minute 7&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Middle scope yes · Middle revoked no · Minutes until expiry 2&quot;,&quot;reference&quot;:&quot;Execute&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 5 · Expiry minute 7&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

Insert one intermediate grant. Start with worker rights, initial scope, final scope and delegation permission. Then also check intermediate scope, revocation and an exclusive expiry in minutes.

This separate set has 7 cases. IDs restart at A.

**Endpoints only → Include middle grant**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Valid chain | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 2 · Expiry minute 5 | Execute → Execute |
| B · Narrower middle grant | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope no · Middle revoked no · Run minute 2 · Expiry minute 5 | Execute → Deny |
| C · Missing middle record | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope unknown · Middle revoked no · Run minute 2 · Expiry minute 5 | Execute → Unresolved |
| D · Middle grant revoked | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked yes · Run minute 2 · Expiry minute 5 | Execute → Deny |
| E · At expiry | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 5 · Expiry minute 5 | Execute → Deny |
| F · Delegation prohibited | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed no · Middle scope yes · Middle revoked no · Run minute 2 · Expiry minute 5 | Deny → Deny |
| G · New expiry approved | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 5 · Expiry minute 7 | Execute → Execute |

</details>

</section>

Endpoint checks admit B through E. The narrower scope in B, revocation in D and expiry in E require denial. C lacks a record and stays unresolved. G also runs at minute five, with a new deadline of seven.

Validate each current grant against the mandate ledger. Actor history alone cannot confer rights. The test adds one intermediate grant and does not measure cancellation propagation.

## Applying the decision

<aside id="key-takeaway" data-next="Trace child tasks from the original request ID and check scope, expiry and revocation at every step." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Carry restrictions imposed by intermediate agents through to the final tool call.**

Checking only the initial request and final actor let work proceed despite an intermediate restriction or revocation.

Trace child tasks by request ID. Check scope and expiry in the delegation records at each step. A list of past actors cannot establish current authority. Deny the action if a grant has ended and hold it if a link cannot be verified.

Carry the original contract ID into each retry. Broader search privileges on the downstream agent do not expand the delegated task.

</aside>

```mermaid
flowchart TD
  A{"Are execution and delegation authorized?"} -->|Yes| D
  A -->|No| A2["Deny the delegated task"]
  A -->|Unknown| A3["Recover the request and grants"]
  D{"Is every grant in scope, unexpired and unrevoked?"} -->|Yes| D1["Perform only the delegated task"]
  D -->|No| D2["Deny the delegated task"]
  D -->|Unknown| D3["Hold and recover intermediate grants"]
```

Link parent and child IDs. Each service should check its own authority and the current assignment. Inspect outstanding children after cancelling the parent.

A historical actor entry cannot prove current authorization. The exercise assumes a separate mandate ledger. Token exchange alone does not implement this policy.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run2/observations.csv)

Checked December 19, 2026. We check separate grants at each step to apply AC-6 and AC-3. In RFC 8693, nested prior actors supply history. That history cannot authorize the current action.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [RFC 8693 §4.1](https://www.rfc-editor.org/rfc/rfc8693.html#section-4.1) · Current actor and delegation history

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/run2.json)
