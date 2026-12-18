---
title: "Can two legitimate roles create a conflict?"
description: "Join initiation and approval rights across accounts belonging to one person."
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
  label: "03. Can two legitimate roles create a conflict?"
  order: 3
related:
  - security/identity/02-needed-rights
  - security/identity/01-account-cutoff
---

A buyer creates a purchase request. During a manager’s absence the same person gets a substitute approval account. Each login has only one role. Does that satisfy separation of duties?

[Try the cases](#decision-23) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/23-combined-roles/plan.json)

## Conditions for the exercise

<section id="decision-23" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Same login&quot;, &quot;Same person&quot;, &quot;Person, scope and time&quot;]" data-outcomes="[&quot;Conflict&quot;, &quot;No conflict&quot;, &quot;Unresolved&quot;]" data-start="1">

**Can one person exercise both rights at once??**

Each row pairs an initiator grant with an approver grant. A conflict exists when one person can exercise both over the same purchases at the same time. Whether anyone actually approved their own request needs transaction evidence.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Both roles on one login (A) | Same login 1 · Same person 1 · Scope overlap 1 · Time overlap 1 |
| Substitute login (B) | Same login 0 · Same person 1 · Scope overlap 1 · Time overlap 1 |
| Separate people (C) | Same login 0 · Same person 0 · Scope overlap 1 · Time overlap 1 |
| Different sites (D) | Same login 0 · Same person 1 · Scope overlap 0 · Time overlap 1 |
| No overlap after transfer (E) | Same login 0 · Same person 1 · Scope overlap 1 · Time overlap 0 |
| Missing owner link (F) | Same login 0 · Same person Unknown · Scope overlap 1 · Time overlap 1 |
| Ownership restored (G) | Same login 0 · Same person 1 · Scope overlap 1 · Time overlap 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Same login | Conflict 1 · No conflict 6 · Unresolved 0 | B, F, G |
| Same person | Conflict 5 · No conflict 1 · Unresolved 1 | D, E |
| Person, scope and time | Conflict 3 · No conflict 3 · Unresolved 1 | None |

A login-level check finds both roles on one account (A). The substitute case (B) uses two logins and slips through. Two display names can still represent one approver.

Joining by person also flags different sites (D) and grants with disjoint dates (E). This policy prohibits powers that could apply to the same purchase at the same time.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Can one person exercise both rights at once??"}
  A -->|Yes| B["Check purchase overlap"]
  A -->|No| C["Recheck delegation dates and identity links"]
```

Route overlapping requests to a different approver. At the end of the substitution period revoke the grant and verify that the old work queue also rejects approvals.

A broader policy may prohibit the roles even at different sites. Resolve ambiguous ownership against personnel IDs and delegation records before naming an individual.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/23-combined-roles/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/23-combined-roles/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-5, AC-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
