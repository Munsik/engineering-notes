---
title: "How should agents pass authority to one another?"
description: "For a contract lookup, check scope, expiry and revocation across the original, intermediate and final grants."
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
  label: "04. Scope at each handoff"
  order: 4
related:
  - security/agents/01-agent-scope
  - security/agents/03-approval-drift
tags: [agents, access]
measuredVersions: []
lastReviewed: '2026-12-28'
---

An employee requests a summary of one contract. The first agent hands retrieval to another agent that can read the whole department’s archive. How much may it retrieve for this assignment?

[Try the cases](#decision-29) · [Follow-up exercise](#recheck-29) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/plan.json).

## Conditions for the exercise

<section id="decision-29" data-reasons="{&quot;A&quot;:&quot;Both grants cover this single read.&quot;,&quot;B&quot;:&quot;The original grant covers one contract. It excludes a department-wide search.&quot;,&quot;C&quot;:&quot;The search task does not include sending.&quot;,&quot;D&quot;:&quot;The original requester did not authorize further delegation.&quot;,&quot;E&quot;:&quot;The worker lost permission to act.&quot;,&quot;F&quot;:&quot;Recover the original request to verify its scope.&quot;,&quot;G&quot;:&quot;The action exceeds the restored original grant.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Worker only&quot;, &quot;Add last grant&quot;, &quot;Check full chain&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Does the original grant allow delegation?**

The first exercise covers one handoff. Check the worker’s permission and whether further delegation is allowed. The requested action must fall within both the original assignment and the subtask. What evidence would you look for if the original request were missing, as in F?

“Execute” means the rule allows the request. Deny it if any check fails. If no check has failed but a required record is unavailable, put the request on hold. The exercise shows stored decisions.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Contract lookup (A) | Worker right yes · Original scope yes · Subtask scope yes · Delegation allowed yes |
| Department search (B) | Worker right yes · Original scope no · Subtask scope yes · Delegation allowed yes |
| Document delivery (C) | Worker right yes · Original scope yes · Subtask scope no · Delegation allowed yes |
| Delegation check (D) | Worker right yes · Original scope yes · Subtask scope yes · Delegation allowed no |
| Permission check (E) | Worker right no · Original scope yes · Subtask scope yes · Delegation allowed yes |
| Original request (F) | Worker right yes · Original scope unknown · Subtask scope yes · Delegation allowed yes |
| Lookup retry (G) | Worker right yes · Original scope no · Subtask scope yes · Delegation allowed yes |

</details>

</section>

<span id="what-changed"></span>

## Permissions that survive each delegation

In A and B, the worker can search, further delegation is permitted and the subtask covers the requested lookup. Only the scope of the original assignment distinguishes the two cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Worker only | Execute 6 · Deny 1 · Unresolved 0 | B, C, D, F, G |
| Add last grant | Execute 5 · Deny 2 · Unresolved 0 | B, D, F, G |
| Check full chain | Execute 1 · Deny 5 · Unresolved 1 | None |

The department-wide search in B exceeds the original assignment to read one contract. The second rule checks only the final grant in addition to the worker’s permission, so it allows B. In C, the original request permits sending, but the subtask covers only retrieval. Both the second and third rules deny C.

The third rule denies D because further delegation is prohibited and E because the worker lost permission. It puts F on hold because the original request is unavailable. In G, the recovered record shows the lookup exceeds the original scope, so the rule denies it. F and G are separate inputs. They cannot tell us how long recovery took.

## Follow-up exercise · A missing intermediate grant

<section id="recheck-29" data-recheck="{&quot;methods&quot;:[&quot;Endpoints only&quot;,&quot;Include middle grant&quot;],&quot;outcomes&quot;:[&quot;Execute&quot;,&quot;Deny&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Delegation review&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Middle scope yes · Middle revoked no · Minutes until expiry 3&quot;,&quot;reference&quot;:&quot;Execute&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 2 · Expiry minute 5&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Delegation review&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 0 · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope no · Middle revoked no · Minutes until expiry 3&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope no · Middle revoked no · Run minute 2 · Expiry minute 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Delegation review&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope ? · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Middle scope unknown · Middle revoked no · Minutes until expiry 3&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope unknown · Middle revoked no · Run minute 2 · Expiry minute 5&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Delegation review&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 1 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope yes · Middle revoked yes · Minutes until expiry 3&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked yes · Run minute 2 · Expiry minute 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Delegation review&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 5 · Expiry minute 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope yes · Middle revoked no · Minutes until expiry 0&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 5 · Expiry minute 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Delegation review&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 0 · Middle scope 1 · Middle revoked 0 · Run minute 2 · Expiry minute 5&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Middle scope yes · Middle revoked no · Minutes until expiry 3&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed no · Middle scope yes · Middle revoked no · Run minute 2 · Expiry minute 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Delegation review&quot;,&quot;inputs&quot;:&quot;Worker right 1 · Initial scope 1 · Final scope 1 · Delegation allowed 1 · Middle scope 1 · Middle revoked 0 · Run minute 5 · Expiry minute 7&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Middle scope yes · Middle revoked no · Minutes until expiry 2&quot;,&quot;reference&quot;:&quot;Execute&quot;,&quot;display&quot;:&quot;Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 5 · Expiry minute 7&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

This exercise adds one intermediate grant. “Endpoints only” checks the worker’s permission, original scope, final scope and permission to delegate. The second rule also checks the intermediate grant’s scope, revocation status and expiry. Time is measured in minutes. A grant is invalid at the exact minute it expires.

These seven cases start again at A. This exercise also compares decisions only.

**Endpoints only → Include middle grant**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Delegation review | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 2 · Expiry minute 5 | Execute → Execute |
| B · Delegation review | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope no · Middle revoked no · Run minute 2 · Expiry minute 5 | Execute → Deny |
| C · Delegation review | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope unknown · Middle revoked no · Run minute 2 · Expiry minute 5 | Execute → Unresolved |
| D · Delegation review | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked yes · Run minute 2 · Expiry minute 5 | Execute → Deny |
| E · Delegation review | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 5 · Expiry minute 5 | Execute → Deny |
| F · Delegation review | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed no · Middle scope yes · Middle revoked no · Run minute 2 · Expiry minute 5 | Deny → Deny |
| G · Delegation review | Worker right yes · Initial scope yes · Final scope yes · Delegation allowed yes · Middle scope yes · Middle revoked no · Run minute 5 · Expiry minute 7 | Execute → Execute |

</details>

</section>

The endpoint rule allowed B, C, D and E in the follow-up exercise. Checking the intermediate grant denied B because the request exceeded its scope and D because the grant had been revoked. The rule put C on hold because the intermediate scope could not be verified.

E and G both requested a lookup at minute 5. E expired at minute 5, so the rule denied it. G expired at minute 7, so the rule allowed it. Only A and G passed the intermediate grant check. These decisions cannot establish which documents anyone read.

### Intermediate grants and recorded lookup requests

We compared ten more requests to read document `x`, labeled A through J independently of the two exercises. The first rule checks the worker’s permission, permission to delegate, the original scope and the final scope. The second also checks the scope, revocation status and expiry of the intermediate grant.

We used request and attempt IDs to match each decision to the rows stored at the simulated destination. The table shows the outcome of each run. A receipt means the local ledger recorded one lookup request. We did not retrieve or return document contents.

| Outcome | Endpoints only | Include intermediate grant |
| --- | --- | --- |
| Allowed | 6 | 2 |
| Denied | 4 | 7 |
| Unresolved | 0 | 1 |
| Recorded cases | A, B, C, D, E, G | A, G |

Under the first rule, the destination recorded requests for `x` even when the intermediate grant covered only document `y` in B or had been revoked in D. The second rule denied both requests. E and G both arrived at simulated minute 5. E was denied because the grant expired at that minute. G was recorded because its grant expired at minute 7.

Neither C nor J had a verifiable intermediate scope. The second rule put C on hold. Both rules denied J because the worker was known to lack permission. Both also denied F because further delegation was prohibited, H because the request exceeded the original scope and I because it exceeded the final scope.

## Applying the decision

<aside id="key-takeaway" data-next="Trace child tasks from the original request ID and check scope, expiry and revocation at every step." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Apply restrictions from every intermediate grant to the final tool call.**

The endpoint rule allowed B and D in the follow-up exercise. Both require denial once you check the intermediate grant. B exceeds its scope and the grant in D has been revoked.

Use the original request ID to find the subtasks. Check scope, expiry and revocation at every step in the delegation records. Deny a request outside any grant or covered by an expired or revoked grant. If no check has failed but the intermediate record is missing, hold the request until the record is available.

On each retry, keep the original contract ID and recheck current permissions. A list of past actors cannot establish current authority.

</aside>

```mermaid
flowchart TD
  A{"Are execution and delegation authorized?"} -->|Yes| D
  A -->|No| A2["Deny the delegated task"]
  A -->|Unknown| A3["Recover the request and grants"]
  D{"Is every grant in scope, unexpired and unrevoked?"} -->|Yes| D1["Perform only the delegated task"]
  D -->|No| D2["Deny the delegated task"]
  D -->|Unknown| D3["Hold until the missing grant can be verified"]
```

Link the original request ID, subtask ID and attempt ID at each service. Record the requested document and the grants in effect at that time. After canceling the parent task, check accepted subtasks and pending retries. The exercise did not measure how long cancellation took to reach each service.

If an independent grant covers the same document, establish which grant the request uses. This exercise assumes a separate record for each handoff. It does not assume a token exchange protocol enforces this policy automatically.

## Experiment and sources

In the first exercise we applied three rules to seven synthetic cases twice using Python 3.12.16 and SQLite 3.55.0. Each CSV file held 21 decisions. The two files were byte-for-byte identical.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run2/observations.csv)

Checked December 19, 2026. AC-6 covers least privilege and AC-3 covers access enforcement. Under RFC 8693 §4.1, a service consuming a token considers only the top-level claims and the current actor when making access decisions. Prior actors in nested `act` claims provide historical information only. This exercise checks intermediate grants in separate business records.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [RFC 8693 §4.1](https://www.rfc-editor.org/rfc/rfc8693.html#section-4.1) · Current actor and delegation history

Two separate processes each ran the follow-up exercise once. Both produced identical JSON records. Selecting a case displays the stored decisions.

[Protocol](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/run2.json)

We ran the separate ledger test twice on Darwin arm64 with Python 3.15.0 and SQLite 3.54.0. For this article, each run recorded 20 decisions on ten requests under two rules. Each request and rule combination used a fresh database. The two JSON files were byte-for-byte identical. Decisions and receipts matched the predictions recorded before the test. The same author chose the inputs and expected outcomes. These cases cannot establish a production error rate.

[Korean guide](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.ko.md) · [English guide](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.md) · [Plan](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/PLAN.md) · [Inputs](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/inputs.py) · [Predictions](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/expected.json) · [Runner](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/run.py) · [Verifier](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/verify.py) · [Run 1](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/one.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/two.json)
