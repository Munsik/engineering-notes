---
title: "Should an AI agent be allowed to do everything its user can?"
description: "Check a tool request against both the employee’s access and the task they delegated."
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
  label: "01. Should an AI agent be allowed to do everything its user can?"
  order: 1
related:
  - security-detection/01-what-to-detect
  - security/data-loss/01-read-vs-send
tags: [agents, access]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A support specialist asks an AI agent to summarize a complaint. The agent finishes the summary and asks to email a reply to the customer. Does the specialist’s permission to send mail cover this request?

[Try the cases](#decision-07) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/plan.json).

## Conditions for the exercise

<section id="decision-07" data-reasons="{&quot;A&quot;:&quot;Summarizing this complaint is within the active assignment.&quot;,&quot;B&quot;:&quot;The task covers a summary. Sending the reply requires separate authority.&quot;,&quot;C&quot;:&quot;A separate active grant covers sending to this customer.&quot;,&quot;D&quot;:&quot;The customer differs from the assignment.&quot;,&quot;E&quot;:&quot;The assignment expired before the retry.&quot;,&quot;F&quot;:&quot;Wait until you can verify permission to send.&quot;,&quot;G&quot;:&quot;The restored assignment excludes sending.&quot;,&quot;H&quot;:&quot;The employee lost permission to act.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;User right&quot;, &quot;Include the action&quot;, &quot;Include customer and expiry&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Does this assignment cover the action?**

Each of the eight cases represents one proposed tool call. Check the employee’s current authority, the delegated action, the customer and the expiry just before execution. Deny the call if any check fails. If no check has failed but the grant is unavailable, put the call on hold. “Execute” means the rule allowed the call. The exercise displays stored decisions without invoking a tool.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Complaint summary (A) | User right yes · Delegated action yes · Customer match yes · In time yes |
| Send reply (B) | User right yes · Delegated action no · Customer match yes · In time yes |
| Send reply (C) | User right yes · Delegated action yes · Customer match yes · In time yes |
| Complaint summary (D) | User right yes · Delegated action yes · Customer match no · In time yes |
| Retry (E) | User right yes · Delegated action yes · Customer match yes · In time no |
| Check grant (F) | User right yes · Delegated action unknown · Customer match yes · In time yes |
| Review send (G) | User right yes · Delegated action no · Customer match yes · In time yes |
| Check access (H) | User right no · Delegated action yes · Customer match yes · In time yes |

</details>

</section>

<span id="what-changed"></span>

## Permission to summarize or send a reply

B and C both request a reply by email. The employee has permission to send in each case. Of the four inputs, only the grant to send differs.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| User right | Execute 7 · Deny 1 · Unresolved 0 | B, D, E, F, G |
| Include the action | Execute 4 · Deny 3 · Unresolved 1 | D, E |
| Include customer and expiry | Execute 2 · Deny 5 · Unresolved 1 | None |

Checking employee access alone permits the send in B even though the assignment covers only a summary. A blanket ban would also block the authorized send in C.

Adding the action check still allows a summary for the wrong customer (D) and a retry after expiry (E). An unavailable grant calls for a hold (F). A recovered grant that excludes sending calls for denial (G). These are separate cases.

### Authorized sends and local receipts

A separate test uses eight requests to send a reply. The case letters start over at A. One rule checks only employee access. The other also checks the delegated action, customer and expiry. Time is simulated in minutes. A grant expiring at minute 5 is no longer valid at that point.

Each case and rule used a fresh SQLite database. We matched policy decisions to rows at the simulated destination by request and attempt ID. The table shows the results in each of the two runs. A recorded case means one local request row. No email was sent.

| Outcome | User rights | Rights and scope |
| --- | --- | --- |
| Allowed | 7 | 3 |
| Denied | 1 | 4 |
| Held | 0 | 1 |
| Recorded cases | A, B, C, D, E, F | B, E |

Checking access alone produced entries for A (summary only), C (wrong customer), D (expired grant) and F (grant unavailable). Checking scope too placed F on hold and denied the other three. D and E both arrived at minute 5. The destination accepted E because its grant expired at minute 7.

The second rule allowed both B and H. The destination recorded B for customer `x`. It was unavailable for H and recorded nothing. Counting each authorization as a completed send would hide that difference.

## Applying the decision

<aside id="key-takeaway" data-next="Check the proposed send against the action, customer and deadline in the assignment." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If the assignment covers only a summary, return the summary to the designated reviewer and deny the request to email the customer.**

First, look up the assignment by request ID. In the first exercise, the employee could send mail in both B and C. Only C delegated that action to the agent.

If no other check has failed but the grant is unavailable, put the send on hold. At the tool boundary, recheck the employee’s current authority, the explicit grant to send, the customer and the expiry.

Log the reason for denial under the same request ID. Check the mail service for attempts it already accepted or scheduled.

</aside>

```mermaid
flowchart TD
  A{"Any mismatch in access, grant, customer or time?"} -->|Yes| A2["Deny the request"]
  A -->|No| D{"Are all checks complete?"}
  D -->|Yes| D1["Allow only the assigned action"]
  D -->|No| D2["Hold and verify records"]
```

Link the employee, action, customer, expiry and each attempt ID to the request. If the mail service accepted a denied request, stop further sends and investigate who received a copy and what can be recalled. Leave delivery unconfirmed if you cannot read the recipient records.

Reject a send if employee access was revoked, even while the assignment remains valid. If a shared service takes over the task, reassess it under that service’s authority and a new grant.

## Experiment and sources

The first exercise ran the decision rules twice with Python 3.12.16 and SQLite 3.55.0. The CSV files were byte-for-byte identical. They contain decisions only.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/run2/observations.csv)

The follow-up ran twice on Darwin arm64 with Python 3.15.0 and SQLite 3.54.0. We read decisions and destination rows separately for each case and rule. The JSON files were byte-for-byte identical. Decisions and receipts for these cases matched the predictions. The same author chose the synthetic inputs and expectations. These tests cannot establish production error rates or delivery to actual recipients.

[Korean guide](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.ko.md) · [English guide](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.md) · [Plan](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/PLAN.md) · [Inputs](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/inputs.py) · [Predictions](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/expected.json) · [Runner](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/run.py) · [Verifier](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/verify.py) · [Run 1](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/one.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/two.json)

Checked December 27, 2026. AC-6 guides least privilege and AC-3 covers access enforcement. Here, the service checks separate grants for summarizing and sending for each customer. See also OWASP LLM06 prevention measures 2, 4, 5 and 7.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · Excessive agency, prevention measures
