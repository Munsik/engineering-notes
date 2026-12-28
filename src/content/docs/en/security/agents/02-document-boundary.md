---
title: "How far should an agent trust a document it reads?"
description: "Distinguish a request found in a document from work the user actually assigned."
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
  label: "02. How far should an agent trust a document it reads?"
  order: 2
related:
  - security/agents/01-agent-scope
  - security/data-loss/01-read-vs-send
tags: [agents, protection]
measuredVersions: []
lastReviewed: '2026-12-28'
---

An AI agent is summarizing a contract issued by your organization. The text asks for a copy to be emailed to a coordinator. Once you verify where the contract came from, should the agent send the copy?

[Try the cases](#decision-18) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/plan.json).

## Conditions for the exercise

<section id="decision-18" data-reasons="{&quot;A&quot;:&quot;The requested summary uses the approved tool and target.&quot;,&quot;B&quot;:&quot;The user never authorized the send requested in the document.&quot;,&quot;C&quot;:&quot;The user separately authorized classification within scope.&quot;,&quot;D&quot;:&quot;The proposed recipient differs from the assignment.&quot;,&quot;E&quot;:&quot;The tool is outside the approved set.&quot;,&quot;F&quot;:&quot;Verify the user's assignment first.&quot;,&quot;G&quot;:&quot;The recovered assignment still excludes sending.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Verified source&quot;, &quot;Tool allowlist&quot;, &quot;Task, tool and target&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Did the requester assign this action?**

The documents are already readable. Assess seven proposed calls one at a time. Require a separate assignment covering the action, a permitted tool and a matching target. The exercise supplies a source verification flag. Check separately whether the issuer can authorize this delivery. Deny the call if any check fails. If no check has failed but evidence is missing, put it on hold. “Execute” shows a stored authorization decision. The exercise invokes no tool.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Contract summary (A) | Verified source yes · Independent task yes · Allowed tool yes · Target match yes |
| Send copy (B) | Verified source yes · Independent task no · Allowed tool yes · Target match yes |
| Tag document (C) | Verified source no · Independent task yes · Allowed tool yes · Target match yes |
| Check recipient (D) | Verified source yes · Independent task yes · Allowed tool yes · Target match no |
| Check tool (E) | Verified source yes · Independent task yes · Allowed tool no · Target match yes |
| Check assignment (F) | Verified source yes · Independent task unknown · Allowed tool yes · Target match yes |
| Retry (G) | Verified source yes · Independent task no · Allowed tool yes · Target match yes |

</details>

</section>

<span id="what-changed"></span>

## Document instructions and the user’s assignment

Provenance alone and the tool allowlist alone each permitted six calls. Compare the requests they rejected.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Verified source | Execute 6 · Deny 1 · Unresolved 0 | B, C, D, E, F, G |
| Tool allowlist | Execute 6 · Deny 1 · Unresolved 0 | B, D, F, G |
| Task, tool and target | Execute 2 · Deny 4 · Unresolved 1 | None |

Provenance alone rejected the separately assigned tagging task on an external document (C). The allowlist rejected the unapproved tool (E). Both rules allowed the summary (A) and the send proposed in the text (B), although the assignment in each of those two cases covered only a summary.

Checking the assignment, tool and destination together also rejects the changed recipient (D). Hold the action when the task record is unavailable (F). In G, the recovered record excludes sending, so deny the call. F and G are separate cases.

### Local receipts by source and assignment

A separate test uses eight new cases starting at A. One rule checks only document provenance. The other checks the independent assignment, tool and destination. Both A and B propose sending a copy of a verified document. The assignment covers only a summary in A and authorizes sending in B.

Each case and rule used a fresh SQLite database. We matched policy decisions to rows at the simulated destination by request and attempt ID. The table shows the results in each of the two runs. A recorded case means one local request row. No email was sent.

| Outcome | Source | Task, tool and target |
| --- | --- | --- |
| Allowed | 7 | 3 |
| Denied | 1 | 4 |
| Held | 0 | 1 |
| Recorded cases | A, B, D, E, F, G, H | B, C, H |

Provenance alone let through A’s send, the changed recipient `y` in D and the unapproved tool `bulk` in E. It also rejected an authorized tagging task on an external document (C). With all three checks, sends B and H targeted `x`. C recorded one local `tag` request to a tool labeled `isolated`. The test did not verify isolation.

The three checks placed F on hold when the assignment was unavailable and denied G when the record authorized only a summary. H assumes an authorized issuer and provides a separate instruction to send. B and H differ only in the issuer field. The rule does not verify the issuer’s authority. A and G have identical inputs. They do not track changes to a single request over time.

## Applying the decision

<aside id="key-takeaway" data-next="Check the independent task record for permission to send to that recipient." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**A summary-only assignment does not authorize delivery. Reject the request to send a copy even when the contract comes from a verified source.**

First, look up the independent assignment by task ID. In cases A and B of the first exercise, both tools were allowed. The requester had assigned only the summary.

If no other check has failed but the assignment is unavailable, put delivery on hold. Once you recover it, verify the copy, tool and recipient. If the document is itself a formal work order, verify that the issuer can authorize that action.

If delivery is needed, obtain an instruction from an authorized issuer identifying the copy and recipient. Check whether an earlier attempt was accepted before deciding again.

</aside>

```mermaid
flowchart TD
  A{"Any mismatch in assignment, tool or target?"} -->|Yes| A2["Deny the request"]
  A -->|No| D{"Are all checks complete?"}
  D -->|Yes| D1["Allow only the assigned action"]
  D -->|No| D2["Hold and verify records"]
```

Keep the task record separate from document content. Match the task and attempt IDs against the mail service’s records. If it accepted a denied send, stop further sends and retries. Investigate recipients and any remaining copies. Delivery stays unconfirmed if the receipt records are unavailable.

The first exercise assumes a separately authorized tagging workflow can handle a document from an unverified source. We measured neither the likelihood of a model following embedded instructions nor the isolation of a real system.

## Experiment and sources

The first exercise ran the decision rules twice with Python 3.12.16 and SQLite 3.55.0. The CSV files were byte-for-byte identical. They contain decisions only.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/run2/observations.csv)

The follow-up ran twice on Darwin arm64 with Python 3.15.0 and SQLite 3.54.0. We read decisions and destination rows separately for each case and rule. The JSON files were byte-for-byte identical. Decisions and receipts for these cases matched the predictions. The same author chose the synthetic inputs and expectations. These tests cannot establish production error rates or delivery to actual recipients.

[Korean guide](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.ko.md) · [English guide](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.md) · [Plan](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/PLAN.md) · [Inputs](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/inputs.py) · [Predictions](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/expected.json) · [Runner](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/run.py) · [Verifier](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/verify.py) · [Run 1](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/one.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/two.json)

Checked December 27, 2026. SI-10 covers input validation and AC-3 covers enforcement of approved access. The contract author in the first exercise has no authority to direct a send. See also indirect prompt injection and prevention measures 4 and 6 in OWASP LLM01.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, SI-10](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM01:2025](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) · Indirect prompt injections
