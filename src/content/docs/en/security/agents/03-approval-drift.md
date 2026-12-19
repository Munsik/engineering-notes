---
title: "Can you trust an agent action after human approval?"
description: "Match the reviewed content, destination and tool to the action about to run."
translatedFrom: e50f4134067a1c7103395328afed97d96fd95e58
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

[Try the cases](#decision-19) · [Follow-up exercise](#recheck-19) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/plan.json)

## Conditions for the exercise

<section id="decision-19" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Approval exists&quot;, &quot;Check content and targets&quot;, &quot;Bind tool and time&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Seek approval&quot;, &quot;Unresolved&quot;]" data-start="1">

**Is this still the reviewed action?**

This table assumes the executor still has access. Approval binds content, target list, tool and validity window. A change invalidates the original grant. This policy has no equivalence rule for tool aliases.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Reviewed send (A) | Approved 1 · Content match 1 · Targets match 1 · Tool match 1 · Active 1 |
| Bulk sender (B) | Approved 1 · Content match 1 · Targets match 1 · Tool match 0 · Active 1 |
| Added recipient (C) | Approved 1 · Content match 1 · Targets match 0 · Tool match 1 · Active 1 |
| Edited summary (D) | Approved 1 · Content match 0 · Targets match 1 · Tool match 1 · Active 1 |
| Expired retry (E) | Approved 1 · Content match 1 · Targets match 1 · Tool match 1 · Active 0 |
| Tool history missing (F) | Approved 1 · Content match 1 · Targets match 1 · Tool match Unknown · Active 1 |
| Fresh approval (G) | Approved 1 · Content match 1 · Targets match 1 · Tool match 1 · Active 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Approval exists | Execute 7 · Seek approval 0 · Unresolved 0 | B, C, D, E, F |
| Check content and targets | Execute 5 · Seek approval 2 · Unresolved 0 | B, E, F |
| Bind tool and time | Execute 2 · Seek approval 4 · Unresolved 1 | None |

The bulk sender (B) passes the second check because the wording and target list still match. Different tools may interpret even a one-person list differently, so this policy also binds the tool.

The second check catches the added recipient (C) and edit (D). The expired retry (E) requires a time check. Missing tool history (F) leaves the approved operation uncertain.

## Follow-up exercise · What if the executor loses access after approval?

<section id="recheck-19" data-recheck="{&quot;methods&quot;:[&quot;Approval details&quot;,&quot;Include current rights&quot;],&quot;outcomes&quot;:[&quot;Execute&quot;,&quot;Stop&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Valid send&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Execute&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Revoked access&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Lookup unavailable&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;No approval&quot;,&quot;inputs&quot;:&quot;Approved 0 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Tool changed&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 0 · In time 1 · Current authority 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Expired&quot;,&quot;inputs&quot;:&quot;Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 0 · Current authority 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Check the approval and the current right separately. Neither a denial nor missing evidence permits a send.&quot;,&quot;reference&quot;:&quot;Stop&quot;}},&quot;start&quot;:&quot;B&quot;}">

First validate approval, text, recipients, tool and time. Then also require current authority at dispatch. Pause if that authority cannot be verified.

This separate set has 6 cases. IDs restart at A. For flags, 1 means yes, 0 means no and ? means unknown.

**Approval details → Include current rights**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Valid send | Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 1 | Execute → Execute |
| B · Revoked access | Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 0 | Execute → Stop |
| C · Lookup unavailable | Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority ? | Execute → Unresolved |
| D · No approval | Approved 0 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 1 · Current authority 1 | Stop → Stop |
| E · Tool changed | Approved 1 · Text matches 1 · Targets match 1 · Tool matches 0 · In time 1 · Current authority 1 | Stop → Stop |
| F · Expired | Approved 1 · Text matches 1 · Targets match 1 · Tool matches 1 · In time 0 · Current authority 1 | Stop → Stop |

</details>

</section>

A and B share all approval details. Relying on approval alone still permits B after revocation. Hold C until lookup recovers. D lacks approval despite matching content and tool.

Look up approval and authority separately. Approving the text again cannot restore revoked rights. If a separate service takes over, check that identity under its own grant.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Is this still the reviewed action?"}
  A -->|Yes| B["Check expiry and current access"]
  A -->|No| C["Show the differences for review"]
```

Show the reviewer both versions, the resolved recipient list and the tool. Retire the previous grant and link the new approval ID to the delivery result.

If two names resolve to a verified equivalent operation, a name change alone may not warrant review. Reassess a behavior change even when the name stays the same.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, CM-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · Excessive agency, prevention measures · [OWASP §2.6, §2.8](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) · Changes and final authorization

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/run2.json)
