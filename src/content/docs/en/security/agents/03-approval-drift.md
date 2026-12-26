---
title: "Can you trust an agent action after human approval?"
description: "Match the reviewed content, destination and tool to the action about to run."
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
  label: "03. Can you trust an agent action after human approval?"
  order: 3
related:
  - security/agents/01-agent-scope
  - security/data-loss/03-changed-file
---

A reviewer approves a message for one customer. The agent switches to a bulk sender. The approval number and wording still match. Should the action go back for review?

[Try the cases](#decision-19) · [Follow-up exercise](#recheck-19) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/plan.json).

## Conditions for the exercise

<section id="decision-19" data-reasons="{&quot;A&quot;:&quot;The approved text, recipients and tool still match within the window.&quot;,&quot;B&quot;:&quot;Execution switched to a bulk sender after review.&quot;,&quot;C&quot;:&quot;Adding a copied recipient changed the approved list.&quot;,&quot;D&quot;:&quot;The text changed after approval.&quot;,&quot;E&quot;:&quot;Approval expired before the retry.&quot;,&quot;F&quot;:&quot;Recover the tool history to verify the match.&quot;,&quot;G&quot;:&quot;The changes were reviewed and approved again.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Approval exists&quot;, &quot;Check content and targets&quot;, &quot;Bind tool and time&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Seek approval&quot;, &quot;Unresolved&quot;]" data-start="1">

**Is this still the reviewed action?**

This table assumes the executor still has access. Approval binds content, target list, tool and validity window. A change invalidates the original grant. This policy has no equivalence rule for tool aliases.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Reviewed send (A) | Approved yes · Content match yes · Targets match yes · Tool match yes · Active yes |
| Bulk sender (B) | Approved yes · Content match yes · Targets match yes · Tool match no · Active yes |
| Added recipient (C) | Approved yes · Content match yes · Targets match no · Tool match yes · Active yes |
| Edited summary (D) | Approved yes · Content match no · Targets match yes · Tool match yes · Active yes |
| Expired retry (E) | Approved yes · Content match yes · Targets match yes · Tool match yes · Active no |
| Tool history missing (F) | Approved yes · Content match yes · Targets match yes · Tool match unknown · Active yes |
| Fresh approval (G) | Approved yes · Content match yes · Targets match yes · Tool match yes · Active yes |

</details>

</section>

<span id="what-changed"></span>

## Changes to the approved text and sending tool

All seven requests have an approval on file. The first exercise varies what changed after approval. The follow-up also tests a missing approval.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Approval exists | Execute 7 · Seek approval 0 · Unresolved 0 | B, C, D, E, F |
| Check content and targets | Execute 5 · Seek approval 2 · Unresolved 0 | B, E, F |
| Bind tool and time | Execute 2 · Seek approval 4 · Unresolved 1 | None |

The bulk sender (B) passes the second check because the wording and target list still match. Different tools may interpret even a one-person list differently, so this policy also binds the tool.

The second check catches the added recipient (C) and edit (D). The expired retry (E) requires a time check. Missing tool history (F) leaves the approved operation uncertain.

<span id="follow-up-exercise--what-if-the-executor-loses-access-after-approval"></span>

## Follow-up exercise · Access revoked after approval

<section id="recheck-19" data-recheck="{&quot;methods&quot;:[&quot;Approval details&quot;,&quot;Include current rights&quot;],&quot;outcomes&quot;:[&quot;Execute&quot;,&quot;Stop&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Valid send&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Execute&quot;,&quot;display&quot;:&quot;Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Revoked access&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;,&quot;display&quot;:&quot;Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Lookup unavailable&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now unknown&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;No approval&quot;,&quot;inputs&quot;:&quot;Approved 0 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;,&quot;display&quot;:&quot;Approved no · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now yes&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Tool changed&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 0 · In time 1 · Current authority 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;,&quot;display&quot;:&quot;Approved yes · Text matches yes · Targets match yes · Tool matches no · In time yes · Authorized now yes&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Expired&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 0 · Current authority 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;,&quot;display&quot;:&quot;Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time no · Authorized now yes&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

First validate approval, text, recipients, tool and time. Then also require current authority at dispatch. Pause if that authority cannot be verified.

This separate set has 6 cases. IDs restart at A.

**Approval details → Include current rights**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Valid send | Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now yes | Execute → Execute |
| B · Revoked access | Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now no | Execute → Stop |
| C · Lookup unavailable | Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now unknown | Execute → Unresolved |
| D · No approval | Approved no · Text matches yes · Targets match yes · Tool matches yes · In time yes · Authorized now yes | Stop → Stop |
| E · Tool changed | Approved yes · Text matches yes · Targets match yes · Tool matches no · In time yes · Authorized now yes | Stop → Stop |
| F · Expired | Approved yes · Text matches yes · Targets match yes · Tool matches yes · In time no · Authorized now yes | Stop → Stop |

</details>

</section>

A and B share all approval details. Relying on approval alone still permits B after revocation. Hold C until lookup recovers. D lacks approval despite matching content and tool.

Look up approval and authority separately. Approving the text again cannot restore revoked rights. If a separate service takes over, check that identity under its own grant.

## Applying the decision

<aside id="key-takeaway" data-next="Compare the send request with the approval and check the sender’s current permission separately." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Recheck the sender’s authority immediately before dispatch, even after human approval.**

Two follow-up cases used the same approval. Revoking the sender’s permission changed the correct decision from allow to deny.

Get a new approval if the text, recipients or tool behavior changed. Deny the send if the sender lost permission. If the permission lookup fails, hold the send until it can be verified.

Show the revised recipient list and the pending action during reapproval. Reviewing the unchanged wording alone can hide the switch to bulk delivery.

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

Show the reviewer both versions, the resolved recipient list and the tool. Retire the previous grant and link the new approval ID to the delivery result.

If two names resolve to a verified equivalent operation, a name change alone may not warrant review. Reassess a behavior change even when the name stays the same.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/run2/observations.csv)

Checked December 19, 2026. AC-3 covers access enforcement. CM-3 concerns changes to system configuration. For changes to recipients or tools after approval, the closer reference is the OWASP guidance on transaction authorization below.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, CM-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · Excessive agency, prevention measures · [OWASP §2.6, §2.8](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) · Changes and final authorization

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/run2.json)
