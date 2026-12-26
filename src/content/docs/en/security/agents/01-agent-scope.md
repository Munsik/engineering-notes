---
title: "Should an AI agent be allowed to do everything its user can?"
description: "Check a tool request against both the employee’s access and the task they delegated."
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
  label: "01. Should an AI agent be allowed to do everything its user can?"
  order: 1
related:
  - security-detection/01-what-to-detect
  - security/data-loss/01-read-vs-send
---

A support specialist asks an agent to summarize a complaint. The agent drafts a reply and tries to email the customer. Does the specialist’s permission to send mail cover this task?

[Try the cases](#decision-07) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/plan.json).

## Conditions for the exercise

<section id="decision-07" data-reasons="{&quot;A&quot;:&quot;Summarizing this complaint is within the active assignment.&quot;,&quot;B&quot;:&quot;The task covers a summary. Sending the reply requires separate authority.&quot;,&quot;C&quot;:&quot;A separate active grant covers sending to this customer.&quot;,&quot;D&quot;:&quot;The customer differs from the assignment.&quot;,&quot;E&quot;:&quot;The assignment expired before the retry.&quot;,&quot;F&quot;:&quot;Wait until you can verify permission to send.&quot;,&quot;G&quot;:&quot;The restored assignment excludes sending.&quot;,&quot;H&quot;:&quot;The employee lost permission to act.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;User right&quot;, &quot;Include the action&quot;, &quot;Include customer and expiry&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Does this assignment cover the action?**

Before the agent uses a tool, check the employee’s current permissions, the assigned action, the customer and the deadline. Sending can be assigned separately. This exercise does not test tool selection.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Complaint summary (A) | User right yes · Delegated action yes · Customer match yes · In time yes |
| Send reply (B) | User right yes · Delegated action no · Customer match yes · In time yes |
| Separate send grant (C) | User right yes · Delegated action yes · Customer match yes · In time yes |
| Other customer (D) | User right yes · Delegated action yes · Customer match no · In time yes |
| Late retry (E) | User right yes · Delegated action yes · Customer match yes · In time no |
| Grant unavailable (F) | User right yes · Delegated action unknown · Customer match yes · In time yes |
| Send after recovery (G) | User right yes · Delegated action no · Customer match yes · In time yes |
| User access revoked (H) | User right no · Delegated action yes · Customer match yes · In time yes |

</details>

</section>

<span id="what-changed"></span>

## Permission to summarize or send a reply

Of the eight requests, B and C differ only in whether the assignment authorizes sending a reply.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| User right | Execute 7 · Deny 1 · Unresolved 0 | B, D, E, F, G |
| Include the action | Execute 4 · Deny 3 · Unresolved 1 | D, E |
| Include customer and expiry | Execute 2 · Deny 5 · Unresolved 1 | None |

The reply (B) and separately authorized send (C) use the same employee rights. A blanket ban rejects the legitimate send. Inheriting every user right lets a summary request turn into an outbound message.

Checking only the action passes the wrong customer (D) and late retry (E). Pause the send while the mandate is unavailable (F). The recovered grant (G) excludes sending.

## Applying the decision

<aside id="key-takeaway" data-next="Check the proposed send against the action, customer and deadline in the assignment." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Decide on the two actions separately. For a summary-only request, return the completed summary to the reviewer and refuse only the send.**

The same employee had identical permissions in both tests. Only one task included permission to send.

Record the allowed action, customer and expiry against the task ID. Send only to that customer while both the explicit delegation and the employee’s own permission remain valid.

Log the reason for refusing delivery under the same task ID so the reviewer can resolve it without requesting another summary.

</aside>

```mermaid
flowchart TD
  A{"Do both the employee and the agent have authority for this action?"} -->|Yes| D
  A -->|No| A2["Decline and check what authority is needed"]
  A -->|Unknown| A3["Hold until the grant is available"]
  D{"Do the customer and time window match?"} -->|Yes| D1["Perform the delegated action only"]
  D -->|No| D2["Decline the action"]
  D -->|Unknown| D3["Hold and verify customer and expiry"]
```

At the tool boundary, bind employee, action, customer and expiry to the request. If mail has gone out, reconcile the send record with actual recipients.

Reject a send after the user loses access even with a valid mandate. If approved shared work survives the user, test a separate service identity.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/run2/observations.csv)

Checked December 19, 2026. AC-6 and AC-3 guide privilege limits and access enforcement. In this exercise, the grant for each customer distinguishes summarizing a record from sending it.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · Excessive agency, prevention measures
