---
title: "Should an AI agent be allowed to do everything its user can?"
description: "Check a tool request against both the employee’s access and the task they delegated."
translatedFrom: ef89dcfed699dfb8b164178faf425e48b0d481d9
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

A support specialist can email customers. Today the agent was asked to summarize a complaint. After drafting a reply it requests a send. Is the specialist’s mail permission enough?

[Try the cases](#decision-07) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/plan.json)

## Conditions for the exercise

<section id="decision-07" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;User right&quot;, &quot;Include the action&quot;, &quot;Include customer and expiry&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Does this assignment cover the action??**

Each row is a tool request just before execution. Require current user authority, a delegated action, the right customer and an active grant. A separate send mandate is possible. The test does not predict which tool a model will choose.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Complaint summary (A) | User right 1 · Delegated action 1 · Customer match 1 · In time 1 |
| Send reply (B) | User right 1 · Delegated action 0 · Customer match 1 · In time 1 |
| Separate send grant (C) | User right 1 · Delegated action 1 · Customer match 1 · In time 1 |
| Other customer (D) | User right 1 · Delegated action 1 · Customer match 0 · In time 1 |
| Late retry (E) | User right 1 · Delegated action 1 · Customer match 1 · In time 0 |
| Grant unavailable (F) | User right 1 · Delegated action Unknown · Customer match 1 · In time 1 |
| Send after recovery (G) | User right 1 · Delegated action 0 · Customer match 1 · In time 1 |
| User access revoked (H) | User right 0 · Delegated action 1 · Customer match 1 · In time 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| User right | Execute 7 · Deny 1 · Unresolved 0 | B, D, E, F, G |
| Include the action | Execute 4 · Deny 3 · Unresolved 1 | D, E |
| Include customer and expiry | Execute 2 · Deny 5 · Unresolved 1 | None |

The reply (B) and separately authorized send (C) use the same employee rights. A blanket ban rejects the legitimate send. Inheriting every user right lets a summary request turn into an outbound message.

Checking only the action passes the wrong customer (D) and late retry (E). Pause the send while the mandate is unavailable (F). The recovered grant (G) excludes sending.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Does this assignment cover the action??"}
  A -->|Yes| B["Check customer and time at execution"]
  A -->|No| C["Obtain a separate grant for a new action"]
```

At the tool boundary, bind employee, action, customer and expiry to the request. If mail has gone out, reconcile the send record with actual recipients.

Reject a send after the user loses access even with a valid mandate. If approved shared work survives the user, test a separate service identity.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · Excessive agency, prevention measures
