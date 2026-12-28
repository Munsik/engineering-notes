---
title: "Can you trust an agent action after human approval?"
description: "Before sending, check the approved text, recipients, tool and expiry, then verify the sender’s current permission."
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
  label: "03. Approval and current permissions"
  order: 3
related:
  - security/agents/01-agent-scope
  - security/data-loss/03-changed-file
tags: [agents, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A reviewer approves a message for one customer. The agent switches to a bulk sender. The approval number and wording still match. Should the action go back for review?

[Try the cases](#decision-19) · [Follow-up exercise](#recheck-19) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/plan.json).

## Conditions for the exercise

<section id="decision-19" data-reasons="{&quot;A&quot;:&quot;The approved text, recipients and tool still match within the window.&quot;,&quot;B&quot;:&quot;Execution switched to a bulk sender after review.&quot;,&quot;C&quot;:&quot;Adding a copied recipient changed the approved list.&quot;,&quot;D&quot;:&quot;The text changed after approval.&quot;,&quot;E&quot;:&quot;Approval expired before the retry.&quot;,&quot;F&quot;:&quot;Recover the tool history to verify the match.&quot;,&quot;G&quot;:&quot;The changes were reviewed and approved again.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Approval exists&quot;, &quot;Check content and targets&quot;, &quot;Bind tool and time&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Seek approval&quot;, &quot;Unresolved&quot;]" data-start="1">

**Is this still the reviewed action?**

In the first exercise, the sender retains permission to send. Each approval covers the message text, recipient list, sending tool and validity period. This exercise has no rule for treating tool aliases as equivalent.

“Execute” means the selected rule allows the send. “Seek approval” means the request needs fresh approval. “Unresolved” means no check has failed but a required record is missing. The exercise shows stored decisions.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Customer notice (A) | Approved yes · Content match yes · Targets match yes · Tool match yes · Active yes |
| Sending tool (B) | Approved yes · Content match yes · Targets match yes · Tool match no · Active yes |
| Recipient list (C) | Approved yes · Content match yes · Targets match no · Tool match yes · Active yes |
| Message text (D) | Approved yes · Content match no · Targets match yes · Tool match yes · Active yes |
| Retry (E) | Approved yes · Content match yes · Targets match yes · Tool match yes · Active no |
| Tool record (F) | Approved yes · Content match yes · Targets match yes · Tool match unknown · Active yes |
| Reviewed request (G) | Approved yes · Content match yes · Targets match yes · Tool match yes · Active yes |

</details>

</section>

<span id="what-changed"></span>

## Changes to the approved text and sending tool

All seven requests have an approval on file. A and B have one recipient and the same text. Of the five inputs, only the match between the approved and requested tools differs.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Approval exists | Execute 7 · Seek approval 0 · Unresolved 0 | B, C, D, E, F |
| Check content and targets | Execute 5 · Seek approval 2 · Unresolved 0 | B, E, F |
| Bind tool and time | Execute 2 · Seek approval 4 · Unresolved 1 | None |

B had approval for a single send but requested a bulk sender. The second rule allows B because the text and recipients match. The third rule also checks the tool and requires fresh approval for B.

The second and third rules require fresh approval for the added recipient in C and the edited text in D. The third rule also requires fresh approval for the retry after expiry in E and puts F on hold because the approved tool cannot be verified. In G, a reviewer approved the changes. A and G have identical values for all five inputs. The rows represent separate cases and cannot establish the history of a single request.

<span id="follow-up-exercise--what-if-the-executor-loses-access-after-approval"></span>

## Follow-up exercise · Access revoked after approval

<section id="recheck-19" data-recheck="{&quot;methods&quot;:[&quot;Approval details&quot;,&quot;Include current rights&quot;],&quot;outcomes&quot;:[&quot;Execute&quot;,&quot;Stop&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Send request&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Execute&quot;,&quot;display&quot;:&quot;Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Send request&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;,&quot;display&quot;:&quot;Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Send request&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now unknown&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Send request&quot;,&quot;inputs&quot;:&quot;Approved 0 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;,&quot;display&quot;:&quot;Approved no · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now yes&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Send request&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 0 · In time 1 · Current authority 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;,&quot;display&quot;:&quot;Approved yes · Text matches yes · Targets match yes · Tool matches no · In time yes · Authorized now yes&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Send request&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 0 · Current authority 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;,&quot;display&quot;:&quot;Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time no · Authorized now yes&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

The first rule checks for approval and verifies the text, recipients, tool and expiry. The second also checks permission to send immediately before dispatch. Here, “Stop” blocks the current request. Unlike “Seek approval” in the first exercise, it leaves the next step to the person reviewing the reason for the stop.

These six cases start again at A. This exercise also compares decisions only.

**Approval details → Include current rights**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Send request | Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now yes | Execute → Execute |
| B · Send request | Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now no | Execute → Stop |
| C · Send request | Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now unknown | Execute → Unresolved |
| D · Send request | Approved no · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now yes | Stop → Stop |
| E · Send request | Approved yes · Text matches yes · Targets match yes · Tool matches no · In time yes · Authorized now yes | Stop → Stop |
| F · Send request | Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time no · Authorized now yes | Stop → Stop |

</details>

</section>

Follow-up cases A, B and C meet all the approval conditions. The approval check alone allows all three. Checking current permission allows only A. The rule stops B because permission was revoked and puts C on hold until permission can be verified.

Both rules stop D for lack of approval, E for a tool change and F for expiry. For these three, obtain a valid approval and recheck permission. Approving the text again cannot restore the revoked permission in B.

### Send requests recorded at the simulated destination

We compared ten more requests, labeled A through J independently of the two exercises. The first rule allows a send if an approval exists. The second checks the approved text, recipients, tool and expiry, then checks the sender’s current permission. A missing approval or a failed approval check calls for fresh approval.

We matched request and attempt IDs to the rows stored at the simulated destination. The table shows the outcome of each run. A receipt means the local ledger recorded one send request. We sent no email.

| Outcome | Approval on file | Approval terms and current permission |
| --- | --- | --- |
| Allowed | 9 | 2 |
| Needs approval | 0 | 5 |
| Denied | 1 | 1 |
| Unresolved | 0 | 2 |
| Recorded cases | A, B, C, D, E, F, G, H, J | A, J |

Each rule denied one request, but they denied different requests. The first denied I because it lacked approval. The second called for approval in I and denied G because the sender lacked permission. The destination recorded G under the first rule.

A and B proposed the same text for one recipient. Under the first rule, the destination recorded the single-send tool (`single`) for A and the bulk sender (`bulk`) for B. The second rule required fresh approval for B because the approved tool differed. Both rules allowed J, which had approval for the bulk sender. Each request listed just one recipient. These records cannot establish that more people received the message.

The second rule also required fresh approval for the extra recipient in C and the edited text in D. In E, the request arrived at simulated minute 5, exactly when the approval expired, so it needed fresh approval. The rule put F and H on hold because the approved tool in F and the sender’s current permission in H could not be verified.

## Applying the decision

<aside id="key-takeaway" data-next="Use the approval ID to check the text, recipients, tool and expiry. Verify permission again just before sending." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Recheck the sender’s current permission immediately before sending, even with a valid approval ID.**

In follow-up case B, the rule returned “Stop” because the sender’s permission had been revoked, even though the approval still matched. Do not let that sender proceed merely because someone approves the text again.

Use the approval ID to check the text, recipient list, tool behavior and expiry. Stop and obtain fresh approval if the approval is missing, has expired or no longer matches. A switch from a single send to a bulk sender requires review even for one recipient.

Hold the send if you cannot look up the approval record or current permission. Once the records are available, allow the send only if both checks pass.

</aside>

```mermaid
flowchart TD
  A{"Is approval valid for this text, audience and tool?"} -->|Yes| D
  A -->|No| A2["Stop and seek fresh approval"]
  A -->|Unknown| A3["Hold until the approval is verified"]
  D{"Is the sender still authorized at dispatch?"} -->|Yes| D1["Send within the approved scope"]
  D -->|No| D2["Stop if authority was revoked"]
  D -->|Unknown| D3["Hold until access can be verified"]
```

Show the previous and proposed text, recipient lists and tool behavior side by side. Link the old and new approval IDs and retain each request’s attempt IDs and receipts. If a stopped request was already accepted, prevent further sends and investigate delivery separately.

An approval policy may treat two names as equivalent if they have been verified to refer to the same operation. Review a change in behavior even if the name stays the same. If another service takes over, verify that service’s own permission.

## Experiment and sources

In the first exercise we applied three rules to seven synthetic cases twice using Python 3.12.16 and SQLite 3.55.0. Each CSV file held 21 decisions. The two files were byte-for-byte identical.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/run2/observations.csv)

Checked December 19, 2026. AC-3 covers access enforcement and CM-3 covers changes to system configuration. OWASP describes invalidating an earlier authorization when transaction details change and recommends a final authorization check immediately before execution. Including the sending tool and recipients in the approval is a policy choice for this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, CM-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · Excessive agency, prevention measures · [OWASP §2.6, §2.8, §2.9](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) · Changes and invalidation, final authorization check, validity period

Two separate processes each ran the follow-up exercise once. Both produced identical JSON records. Selecting a case displays the stored decisions.

[Protocol](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/run2.json)

We ran the separate ledger test twice on Darwin arm64 with Python 3.15.0 and SQLite 3.54.0. For this article, each run recorded 20 decisions on ten requests under two rules. Each request and rule combination used a fresh database. The two JSON files were byte-for-byte identical. Decisions and receipts matched the predictions recorded before the test. The same author chose the inputs and expected outcomes. These cases cannot establish a production error rate.

[Korean guide](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.ko.md) · [English guide](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.md) · [Plan](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/PLAN.md) · [Inputs](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/inputs.py) · [Predictions](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/expected.json) · [Runner](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/run.py) · [Verifier](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/verify.py) · [Run 1](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/one.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/two.json)
