---
title: "Does temporary admin access actually expire?"
description: "Test an open session, an approved extension and an emergency task at expiry."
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
  label: "05. Does temporary admin access actually expire?"
  order: 5
related:
  - security/identity/01-account-cutoff
  - security/identity/04-service-owner
tags: [access, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

Administrator access expires at 22:00. An operator signed in at 21:59 and can still save changes at 22:01. Ending the session could interrupt recovery. Which grant covers the next change?

[Try the cases](#decision-25) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/plan.json).

## Conditions for the exercise

<section id="decision-25" data-reasons="{&quot;A&quot;:&quot;One minute remains and the scope and approval checks pass.&quot;,&quot;B&quot;:&quot;The grant expires at 22:00 sharp. An open session cannot authorize another change.&quot;,&quot;C&quot;:&quot;The grant expired one minute ago. The retry needs fresh approval.&quot;,&quot;D&quot;:&quot;The extension to 22:10 leaves nine minutes.&quot;,&quot;E&quot;:&quot;The extension does not cover the other server.&quot;,&quot;F&quot;:&quot;The required emergency approval is missing despite time remaining.&quot;,&quot;G&quot;:&quot;Recover the extension history to establish the deadline.&quot;,&quot;H&quot;:&quot;The recovered grant has seven minutes left and covers the task.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Honor open sessions&quot;, &quot;Latest deadline&quot;, &quot;Scope and emergency approval&quot;]" data-outcomes="[&quot;Execute&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Has the approved deadline arrived?**

Without an extension, a change at 21:59 is in time. Deny new changes from 22:00 sharp. An extension also expires at its exact deadline. Check the server and require separate approval for emergency work.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Save before expiry (A) | Action at 21:59 · Open session yes · 1 min left · Scope match yes · Extra approval met yes |
| Save at expiry (B) | Action at 22:00 · Open session yes · Expired · Scope match yes · Extra approval met yes |
| Retry in open session (C) | Action at 22:01 · Open session yes · 1 min past expiry · Scope match yes · Extra approval met yes |
| Approved extension (D) | Action at 22:01 · Open session no · 9 min left · Scope match yes · Extra approval met yes |
| Other server (E) | Action at 22:01 · Open session yes · 9 min left · Scope match no · Extra approval met yes |
| Emergency approval absent (F) | Action at 22:02 · Open session yes · 8 min left · Scope match yes · Extra approval met no |
| Extension log unavailable (G) | Action at 22:02 · Open session yes · Minutes left unknown · Scope match yes · Extra approval met yes |
| Approval recovered (H) | Action at 22:03 · Open session yes · 7 min left · Scope match yes · Extra approval met yes |

</details>

</section>

<span id="what-changed"></span>

## A save at expiry and a new session after renewal

The eight commands use the latest approved deadline. An unavailable extension record leaves expiry uncertain.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Honor open sessions | Execute 7 · Deny 1 · Unresolved 0 | B, C, D, E, F, G |
| Latest deadline | Execute 5 · Deny 2 · Unresolved 1 | E, F |
| Scope and emergency approval | Execute 3 · Deny 4 · Unresolved 1 | None |

An open session passes both the save at 22:00 (B) and the retry at 22:01 (C). A session-only rule rejects the fresh connection with an extension to 22:10 (D). Session admission and action approval happen at different times.

Checking only the extended deadline would allow both the change on a different server (E) and the emergency change without approval (F). Ordinary tasks satisfy the extra check when no extra approval is required. An inaccessible decision record differs from confirmed absence.

## Applying the decision

<aside id="key-takeaway" data-next="Match the command time and server to the latest grant and verify any required emergency approval." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If approval expires at 22:00, deny a new change at 22:00 even in a 21:59 session unless an extension is in force.**

A session check alone let a change through at the 22:00 cutoff and a retry one minute later. It also missed an approved extension.

For each command, verify the server, current deadline and any required emergency approval. Hold new commands if you cannot verify an extension. For recovery already in progress, agree on a safe stopping point or handover with the operator.

Distinguish continuing recovery in the session opened at 21:59 from submitting a new change at 22:01. Permission to finish the recovery does not authorize the new change.

</aside>

```mermaid
flowchart TD
  A{"Is it before expiry, including approved extensions?"} -->|Yes| D
  A -->|No| A2["Reject new commands from expiry onward"]
  A -->|Unknown| A3["Hold new work and check extensions"]
  D{"Do the server and required emergency approval match?"} -->|Yes| D1["Allow this change"]
  D -->|No| D2["Reject the change"]
  D -->|Unknown| D3["Hold and verify approval"]
```

Record the extended task and target host. Test the same change just before, at and after the deadline. Inspect existing sessions and scheduled commands separately.

An abrupt stop can leave recovery incomplete. Restrict new actions first and have the owner identify a safe stopping point for work in progress.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/run2/observations.csv)

Checked December 19, 2026. AC-2.2 covers automated handling of temporary and emergency accounts, AC-2.7 privileged accounts and AC-12 session termination. Specify separately how far an ongoing recovery may proceed.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.2, AC-2.7, AC-12](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
