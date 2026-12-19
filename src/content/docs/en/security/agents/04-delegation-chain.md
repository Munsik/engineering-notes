---
title: "How should agents pass authority to one another?"
description: "Check both the original grant and the delegated subtask when handing off work."
translatedFrom: 13d0e0f7d40b54d421a7b9a019c5ee850cf0211c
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

[Try the cases](#decision-29) · [Follow-up exercise](#recheck-29) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/plan.json)

## Conditions for the exercise

<section id="decision-29" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Worker only&quot;, &quot;Add last grant&quot;, &quot;Check full chain&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Does the original grant allow delegation?**

Each row is one proposed operation. Require the worker’s own authority, the original grant, the subtask scope and permission to delegate. This table covers one redelegation. F lacks the original grant and remains unresolved.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Single contract (A) | Worker right 1 · Original scope 1 · Subtask scope 1 · Delegation allowed 1 |
| Department search (B) | Worker right 1 · Original scope 0 · Subtask scope 1 · Delegation allowed 1 |
| Retrieval worker sends (C) | Worker right 1 · Original scope 1 · Subtask scope 0 · Delegation allowed 1 |
| Delegation prohibited (D) | Worker right 1 · Original scope 1 · Subtask scope 1 · Delegation allowed 0 |
| Worker revoked (E) | Worker right 0 · Original scope 1 · Subtask scope 1 · Delegation allowed 1 |
| Missing parent request (F) | Worker right 1 · Original scope Unknown · Subtask scope 1 · Delegation allowed 1 |
| Retry after recovery (G) | Worker right 1 · Original scope 0 · Subtask scope 1 · Delegation allowed 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Worker only | Execute 6 · Deny 1 · Unresolved 0 | B, C, D, F, G |
| Add last grant | Execute 5 · Deny 2 · Unresolved 0 | B, D, F, G |
| Check full chain | Execute 1 · Deny 5 · Unresolved 1 | None |

The worker and subtask both allow the department search (B). Only the one-contract parent request exposes the expansion. Conversely, an operation permitted to the parent can still exceed the retrieval subtask (C).

A delegation ban (D) stops an otherwise valid search. A prior grant cannot restore a revoked worker right (E). The missing parent request (F) reveals a scope mismatch only on recovery (G).

## Follow-up exercise · A missing intermediate grant

<section id="recheck-29" data-recheck="{&quot;methods&quot;:[&quot;Endpoints only&quot;,&quot;Include middle grant&quot;],&quot;outcomes&quot;:[&quot;Execute&quot;,&quot;Deny&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Valid chain&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Middle scope 1 · Middle revoked 0 · Minutes left 3&quot;,&quot;reference&quot;:&quot;Execute&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Narrower middle grant&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 0 · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope 0 · Middle revoked 0 · Minutes left 3&quot;,&quot;reference&quot;:&quot;Deny&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Missing middle record&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope ? · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Middle scope ? · Middle revoked 0 · Minutes left 3&quot;,&quot;reference&quot;:&quot;Unresolved&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Middle grant revoked&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 1 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope 1 · Middle revoked 1 · Minutes left 3&quot;,&quot;reference&quot;:&quot;Deny&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;At expiry&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 5 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope 1 · Middle revoked 0 · Minutes left 0&quot;,&quot;reference&quot;:&quot;Deny&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Delegation prohibited&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 0 · Middle scope 1 · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope 1 · Middle revoked 0 · Minutes left 3&quot;,&quot;reference&quot;:&quot;Deny&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;New expiry approved&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 5 · Expiry minute 7&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Middle scope 1 · Middle revoked 0 · Minutes left 2&quot;,&quot;reference&quot;:&quot;Execute&quot;}},&quot;start&quot;:&quot;B&quot;}">

Insert one intermediate grant. Start with worker rights, initial scope, final scope and delegation permission. Then also check intermediate scope, revocation and an exclusive expiry in minutes.

This separate set has 7 cases. IDs restart at A. For flags, 1 means yes, 0 means no and ? means unknown.

**Endpoints only → Include middle grant**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Valid chain | Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 2 · Expiry minute 5 | Execute → Execute |
| B · Narrower middle grant | Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 0 · Middle revoked 0 · Run minute 2 · Expiry minute 5 | Execute → Deny |
| C · Missing middle record | Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope ? · Middle revoked 0 · Run minute 2 · Expiry minute 5 | Execute → Unresolved |
| D · Middle grant revoked | Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 1 · Run minute 2 · Expiry minute 5 | Execute → Deny |
| E · At expiry | Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 5 · Expiry minute 5 | Execute → Deny |
| F · Delegation prohibited | Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 0 · Middle scope 1 · Middle revoked 0 · Run minute 2 · Expiry minute 5 | Deny → Deny |
| G · New expiry approved | Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 5 · Expiry minute 7 | Execute → Execute |

</details>

</section>

Endpoint checks admit B through E. The narrower scope in B, revocation in D and expiry in E require denial. C lacks a record and stays unresolved. G also runs at minute five, with a new deadline of seven.

Validate each current grant against the mandate ledger. Actor history alone cannot confer rights. The test adds one intermediate grant and does not measure cancellation propagation.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Does the original grant allow delegation?"}
  A -->|Yes| B["Check scope at every step"]
  A -->|No| C["Pause downstream work and verify authority"]
```

Link parent and child IDs. Each service should check its own authority and the current assignment. Inspect outstanding children after cancelling the parent.

A historical actor entry cannot prove current authorization. The exercise assumes a separate mandate ledger. Token exchange alone does not implement this policy.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [RFC 8693 §4.1](https://www.rfc-editor.org/rfc/rfc8693.html#section-4.1) · Current actor and delegation history

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/run2.json)
