---
title: "How far should an agent trust a document it reads?"
description: "Distinguish a request found in a document from work the user actually assigned."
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
  label: "02. How far should an agent trust a document it reads?"
  order: 2
related:
  - security/agents/01-agent-scope
  - security/data-loss/01-read-vs-send
---

An agent is summarizing a contract. The text asks for a copy to be mailed to a coordinator. If the contract is genuine, should the agent send it?

[Try the cases](#decision-18) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/plan.json)

## Conditions for the exercise

<section id="decision-18" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Verified source&quot;, &quot;Tool allowlist&quot;, &quot;Task and target&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Did the requester assign this action??**

The document is already readable. Executing a proposed action requires an independent assignment, an allowed tool and an approved destination. Source verification only addresses document authenticity.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Contract summary (A) | Verified source 1 · Independent task 1 · Allowed tool 1 · Target match 1 |
| Send proposed in text (B) | Verified source 1 · Independent task 0 · Allowed tool 1 · Target match 1 |
| External document tagging (C) | Verified source 0 · Independent task 1 · Allowed tool 1 · Target match 1 |
| Different recipient (D) | Verified source 1 · Independent task 1 · Allowed tool 1 · Target match 0 |
| Unapproved tool (E) | Verified source 1 · Independent task 1 · Allowed tool 0 · Target match 1 |
| Missing task record (F) | Verified source 1 · Independent task Unknown · Allowed tool 1 · Target match 1 |
| Retry after recovery (G) | Verified source 1 · Independent task 0 · Allowed tool 1 · Target match 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Verified source | Execute 6 · Deny 1 · Unresolved 0 | B, C, D, E, F, G |
| Tool allowlist | Execute 6 · Deny 1 · Unresolved 0 | B, D, F, G |
| Task and target | Execute 2 · Deny 4 · Unresolved 1 | None |

The summary (A) and the send request embedded in the text (B) both involve verified documents and permitted tools. The evidence that separates them lives outside the contract, in the assignment.

Tagging an external file (C) is permitted in an isolated workflow without source verification. Checking the destination at execution catches the changed recipient (D).

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Did the requester assign this action??"}
  A -->|Yes| B["Check tool and destination"]
  A -->|No| C["Treat as document content"]
```

Store the assignment separately from document text. Hold a send when the task record is unavailable, recover it and recheck the request ID. Look for downstream work already created.

Some documents are formal work orders. Verify which actions the issuer can authorize. This exercise cannot estimate how often a model follows embedded instructions.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, SI-10](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM01:2025](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) · Indirect prompt injections
