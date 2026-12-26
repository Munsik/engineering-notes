---
title: "How far should an agent trust a document it reads?"
description: "Distinguish a request found in a document from work the user actually assigned."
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
  label: "02. How far should an agent trust a document it reads?"
  order: 2
related:
  - security/agents/01-agent-scope
  - security/data-loss/01-read-vs-send
---

An agent is summarizing a contract. The text asks for a copy to be mailed to a coordinator. If the contract is genuine, should the agent send it?

[Try the cases](#decision-18) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/plan.json).

## Conditions for the exercise

<section id="decision-18" data-reasons="{&quot;A&quot;:&quot;The requested summary uses the approved tool and target.&quot;,&quot;B&quot;:&quot;The user never authorized the send requested in the document.&quot;,&quot;C&quot;:&quot;The user separately authorized classification within scope.&quot;,&quot;D&quot;:&quot;The recipient differs from the request.&quot;,&quot;E&quot;:&quot;The tool is outside the approved set.&quot;,&quot;F&quot;:&quot;Verify the user's assignment first.&quot;,&quot;G&quot;:&quot;The recovered assignment still excludes sending.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Verified source&quot;, &quot;Tool allowlist&quot;, &quot;Task and target&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Did the requester assign this action?**

The document is already readable. Executing a proposed action requires an independent assignment, an allowed tool and an approved destination. Source verification only addresses document authenticity.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Contract summary (A) | Verified source yes · Independent task yes · Allowed tool yes · Target match yes |
| Send proposed in text (B) | Verified source yes · Independent task no · Allowed tool yes · Target match yes |
| External document tagging (C) | Verified source no · Independent task yes · Allowed tool yes · Target match yes |
| Different recipient (D) | Verified source yes · Independent task yes · Allowed tool yes · Target match no |
| Unapproved tool (E) | Verified source yes · Independent task yes · Allowed tool no · Target match yes |
| Missing task record (F) | Verified source yes · Independent task unknown · Allowed tool yes · Target match yes |
| Retry after recovery (G) | Verified source yes · Independent task no · Allowed tool yes · Target match yes |

</details>

</section>

<span id="what-changed"></span>

## Document instructions and the user’s assignment

The seven requests separate document provenance, tool availability and the user’s actual instructions.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Verified source | Execute 6 · Deny 1 · Unresolved 0 | B, C, D, E, F, G |
| Tool allowlist | Execute 6 · Deny 1 · Unresolved 0 | B, D, F, G |
| Task and target | Execute 2 · Deny 4 · Unresolved 1 | None |

The summary (A) and the send request embedded in the text (B) both involve verified documents and permitted tools. The evidence that separates them lives outside the contract, in the assignment.

Tagging an external file (C) is permitted in an isolated workflow without source verification. Checking the destination at execution catches the changed recipient (D).

## Applying the decision

<aside id="key-takeaway" data-next="Check the independent task record for permission to send to that recipient." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If the assignment covers only a summary, reject any instruction in the contract to send a copy.**

The contract was authentic and the send tool was available. The employee had delegated only the summary.

Look up the task ID and verify the delegation to send to that recipient. If the document itself serves as a formal work order, verify that the issuer can authorize that action. Hold the send if the delegation record is unavailable.

For a separate delivery request, have an authorized person identify the recipient and the copy to send. Quoting the contract alone leaves both unchecked.

</aside>

```mermaid
flowchart TD
  A{"Did the user separately authorize the action in the document?"} -->|Yes| D
  A -->|No| A2["Treat it as document content only"]
  A -->|Unknown| A3["Recover the original task"]
  D{"Are the tool and destination permitted?"} -->|Yes| D1["Perform only the delegated action"]
  D -->|No| D2["Decline the action"]
  D -->|Unknown| D3["Hold and verify tool and destination"]
```

Store the assignment separately from document text. Hold a send when the task record is unavailable, recover it and recheck the request ID. Look for downstream work already created.

Some documents are formal work orders. Verify which actions the issuer can authorize. This exercise cannot estimate how often a model follows embedded instructions.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/run2/observations.csv)

Checked December 19, 2026. SI-10 addresses input validation and AC-3 covers enforcement of approved access. In this scenario the document author has no authority to direct tool use.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, SI-10](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM01:2025](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) · Indirect prompt injections
