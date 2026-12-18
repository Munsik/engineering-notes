---
title: "Can you trust an agent action after human approval?"
description: "Match the reviewed content, destination and tool to the action about to run."
translatedFrom: ba283f435be4bda5b73937e2bc78d77bf3ba94f3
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
  label: "03. Can you trust an agent action after human approval?"
  order: 3
related:
  - security/agents/01-agent-scope
  - security/data-loss/03-changed-file
---

A reviewer approves a message for one customer. The agent switches to a bulk sender. The approval number and wording still match. Should the action go back for review?

[Try the cases](#decision-19) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/plan.json)

## Conditions for the exercise

<section id="decision-19" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Approval exists&quot;, &quot;Check content and targets&quot;, &quot;Bind tool and time&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Seek approval&quot;, &quot;Unresolved&quot;]" data-start="1">

**Is this still the reviewed action??**

Approval binds content, target list, tool and validity window. A change invalidates the original grant. This policy has no equivalence rule for tool aliases.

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

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Is this still the reviewed action??"}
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
