---
title: "Does temporary admin access actually expire?"
description: "Test an open session, an approved extension and an emergency task at expiry."
translatedFrom: fa42fc3e948d5e4ac0151671fd02c1d8bdef7413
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
  label: "05. Does temporary admin access actually expire?"
  order: 5
related:
  - security/identity/01-account-cutoff
  - security/identity/04-service-owner
---

Administrator access expires at 22:00. An operator signed in at 21:59 and can still save changes at 22:01. Ending the session could interrupt recovery. Which grant covers the next change?

[Try the cases](#decision-25) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/plan.json)

## Conditions for the exercise

<section id="decision-25" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Honor open sessions&quot;, &quot;Latest deadline&quot;, &quot;Scope and emergency approval&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Has the approved deadline arrived??**

Count minutes from 22:00. Remaining time is the latest approved end for this task minus the action time. Require scope and positive remaining time. Emergency work also needs emergency approval. An open session grants no extension.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Save before expiry (A) | Minute -1 · Open session 1 · Minutes left 1 · Scope match 1 · Extra approval met 1 |
| Save at expiry (B) | Minute 0 · Open session 1 · Minutes left 0 · Scope match 1 · Extra approval met 1 |
| Retry in open session (C) | Minute 1 · Open session 1 · Minutes left -1 · Scope match 1 · Extra approval met 1 |
| Approved extension (D) | Minute 1 · Open session 0 · Minutes left 9 · Scope match 1 · Extra approval met 1 |
| Other server (E) | Minute 1 · Open session 1 · Minutes left 9 · Scope match 0 · Extra approval met 1 |
| Emergency approval absent (F) | Minute 2 · Open session 1 · Minutes left 8 · Scope match 1 · Extra approval met 0 |
| Extension log unavailable (G) | Minute 2 · Open session 1 · Minutes left Unknown · Scope match 1 · Extra approval met 1 |
| Approval recovered (H) | Minute 3 · Open session 1 · Minutes left 7 · Scope match 1 · Extra approval met 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Honor open sessions | Execute 7 · Deny 1 · Unresolved 0 | B, C, D, E, F, G |
| Latest deadline | Execute 5 · Deny 2 · Unresolved 1 | E, F |
| Scope and emergency approval | Execute 3 · Deny 4 · Unresolved 1 | None |

An open session passes both the save at 22:00 (B) and the retry at 22:01 (C). It rejects the fresh connection with an extension to 22:10 (D). Session admission and action approval happen at different times.

An extension alone also passes the other server (E) and missing emergency approval (F). Ordinary tasks satisfy the extra check when no extra approval is required. An inaccessible decision record differs from confirmed absence.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Has the approved deadline arrived??"}
  A -->|Yes| B["Reject new changes and end access"]
  A -->|No| C["Confirm target and emergency approval"]
```

Record the extended task and target host. Test the same change just before, at and after the deadline. Inspect existing sessions and scheduled commands separately.

An abrupt stop can leave recovery incomplete. Restrict new actions first and have the owner identify a safe stopping point for work in progress.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.2, AC-2.7, AC-12](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
