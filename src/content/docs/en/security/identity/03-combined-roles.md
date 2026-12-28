---
title: "Can two legitimate roles create a conflict?"
description: "Join initiation and approval rights across accounts belonging to one person."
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
  label: "03. Can two legitimate roles create a conflict?"
  order: 3
related:
  - security/identity/02-needed-rights
  - security/identity/01-account-cutoff
tags: [access, protection]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A buyer creates a purchase request. While the manager is away, the buyer gets a second account to approve purchases on the manager’s behalf. Each login has only one role. Does that satisfy separation of duties?

[Try the cases](#decision-23) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/23-combined-roles/plan.json).

## Conditions for the exercise

<section id="decision-23" data-reasons="{&quot;A&quot;:&quot;One person can both initiate and approve the same purchase.&quot;,&quot;B&quot;:&quot;One person can use both rights through different accounts.&quot;,&quot;C&quot;:&quot;Different people hold the two roles.&quot;,&quot;D&quot;:&quot;The two roles cover different sites.&quot;,&quot;E&quot;:&quot;The effective periods do not overlap.&quot;,&quot;F&quot;:&quot;Verify who holds each account.&quot;,&quot;G&quot;:&quot;One person holds both accounts with overlapping scope and dates.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Same login&quot;, &quot;Same person&quot;, &quot;Person, scope and time&quot;]" data-outcomes="[&quot;Conflict&quot;, &quot;No conflict&quot;, &quot;Unresolved&quot;]" data-start="1">

**Can one person exercise both rights at once?**

Each row pairs an initiator grant with an approver grant. A conflict exists when one person can exercise both over the same purchases at the same time. Whether anyone actually approved their own request needs transaction evidence.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Both roles on one login (A) | Same login yes · Same person yes · Scope overlap yes · Time overlap yes |
| Substitute login (B) | Same login no · Same person yes · Scope overlap yes · Time overlap yes |
| Separate people (C) | Same login no · Same person no · Scope overlap yes · Time overlap yes |
| Different sites (D) | Same login no · Same person yes · Scope overlap no · Time overlap yes |
| No overlap after transfer (E) | Same login no · Same person yes · Scope overlap yes · Time overlap no |
| Missing owner link (F) | Same login no · Same person unknown · Scope overlap yes · Time overlap yes |
| Ownership restored (G) | Same login no · Same person yes · Scope overlap yes · Time overlap yes |

</details>

</section>

<span id="what-changed"></span>

## Two accounts on the same purchase

The seven role combinations test whether one person could both request and approve the same purchase. An actual approval requires separate evidence.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Same login | Conflict 1 · No conflict 6 · Unresolved 0 | B, F, G |
| Same person | Conflict 5 · No conflict 1 · Unresolved 1 | D, E |
| Person, scope and time | Conflict 3 · No conflict 3 · Unresolved 1 | None |

A login-level check finds both roles on one account (A). The substitute case (B) uses two logins and slips through. Two display names can still represent one approver.

Joining by person also flags different sites (D) and grants with disjoint dates (E). This policy prohibits powers that could apply to the same purchase at the same time.

## Applying the decision

<aside id="key-takeaway" data-next="Compare employee IDs for the requester and delegate. Check for overlapping dates and business units." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Two account IDs do not prove two people approved a request. Check who used each account.**

In the exercise one employee held two accounts, so a check by account alone missed the conflict.

Assign a different approver when the delegation overlaps in time and scope. Check the approval history for that purchase before concluding that anyone actually approved their own request.

For a request filed before delegation ended, check the actual approval time. Today’s role list may not identify who used each account at the time.

</aside>

```mermaid
flowchart TD
  A{"Can the same person initiate and approve?"} -->|Yes| D
  A -->|No| A2["No conflict for this pair"]
  A -->|Unknown| A3["Resolve ownership and delegated approvals"]
  D{"Do purchase scope and dates overlap?"} -->|Yes| D1["Resolve the conflict and audit actual approvals"]
  D -->|No| D2["No conflict for this pair"]
  D -->|Unknown| D3["Verify scope and dates"]
```

Route overlapping requests to a different approver. At the end of the substitution period revoke the grant and verify that the old work queue also rejects approvals.

A broader policy may prohibit the roles even at different sites. Resolve ambiguous ownership against personnel IDs and delegation records before naming an individual.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/23-combined-roles/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/23-combined-roles/run2/observations.csv)

Checked December 19, 2026. AC-5 calls for identifying duties to separate and AC-6 limits privileges. We look for periods when the same person can initiate and approve a purchase in the same scope.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-5, AC-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
