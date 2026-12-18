---
title: "What can a successful sign-in tell you about account takeover?"
description: "Which records matter when someone uses a new privilege to read settlement files after a successful sign-in?"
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
  label: "03. What can a successful sign-in tell you about account takeover?"
  order: 3
related:
  - security-detection/04-event-link
  - security/identity/01-account-cutoff
---

A familiar device signs in to a settlement account. Its branch list expands and it reads another branch’s transactions. A traveler also signs in from a new device. Whose activity would you verify first?

[Try the cases](#decision-09) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/plan.json)

## Conditions for the exercise

<section id="decision-09" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;New device&quot;, &quot;Grant used&quot;, &quot;Unapproved grant used&quot;]" data-outcomes="[&quot;Verify first&quot;, &quot;Routine review&quot;, &quot;Unresolved&quot;]" data-start="0">

**Was the new right exercised??**

All sign-ins succeeded. Prioritize use of a newly granted privilege to read data without an approved change. Device novelty is context. Distinguish a missing approval log from confirmed absence of approval.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Familiar device read (A) | New device 0 · Grant changed 1 · Approved 0 · New right used 1 |
| Travel sign-in (B) | New device 1 · Grant changed 0 · Approved 0 · New right used 0 |
| Approved cover (C) | New device 1 · Grant changed 1 · Approved 1 · New right used 1 |
| Unused grant (D) | New device 0 · Grant changed 1 · Approved 0 · New right used 0 |
| Missing change ticket (E) | New device 0 · Grant changed 1 · Approved Unknown · New right used 1 |
| Recovered ticket (F) | New device 0 · Grant changed 1 · Approved 1 · New right used 1 |
| Retry with old rights (G) | New device 0 · Grant changed 0 · Approved 0 · New right used 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| New device | Verify first 2 · Routine review 5 · Unresolved 0 | A, B, C, E |
| Grant used | Verify first 4 · Routine review 3 · Unresolved 0 | C, E, F |
| Unapproved grant used | Verify first 1 · Routine review 5 · Unresolved 1 | None |

The familiar read (A) never enters a new-device queue. Travel (B) and approved cover (C) both do. Given one more record, I would look up who authorized the branch change.

Requiring use of a new right still catches approved cover (C). The missing ticket (E) is ambiguous. Compare it with the recovered approval (F) to see how a legitimate shift can become suspicious.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Was the new right exercised??"}
  A -->|Yes| B["Match the change ticket to the read"]
  A -->|No| C["Review unused grants separately"]
```

Join the session, grant issuer and permission used for the read. Confirm shift changes through a separate channel. Revoke an unauthorized grant and retest the existing session.

The old-rights retry (G) says nothing conclusive about takeover. A report of harm warrants checking what the original rights exposed. The reference here sets investigation order.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.12, AU-6.3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
