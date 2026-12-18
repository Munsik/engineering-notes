---
title: "Does a successful transfer prove a data leak?"
description: "Separate sender success from receipt, access and onward sharing."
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
  label: "04. Does a successful transfer prove a data leak?"
  order: 4
related:
  - security/data-loss/01-read-vs-send
  - security/data-loss/03-changed-file
---

A sender reports success. The recipient has no recollection of the file. Can the first incident report claim delivery, viewing or onward sharing?

[Try the cases](#decision-26) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/plan.json)

## Conditions for the exercise

<section id="decision-26" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;]}" data-methods="[&quot;Sender success&quot;, &quot;Add destination&quot;, &quot;Receiver ledger&quot;]" data-outcomes="[&quot;Outside copy confirmed&quot;, &quot;No such finding&quot;, &quot;Unresolved&quot;]" data-start="0">

**Is destination storage confirmed??**

Decide whether a copy was stored outside approved scope. Require a matching destination record for that version. Viewing and sharing are separate claims. A verified refusal counts as zero stored. An unavailable ledger is unknown.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Authorized recipient (A) | Sender success 1 · Outside scope 0 · Stored 1 · Opened 1 · Reshared 0 |
| Rejected after relay (B) | Sender success 1 · Outside scope 1 · Stored 0 · Opened 0 · Reshared 0 |
| Storage only confirmed (C) | Sender success 1 · Outside scope 1 · Stored 1 · Opened Unknown · Reshared Unknown |
| Viewed (D) | Sender success 1 · Outside scope 1 · Stored 1 · Opened 1 · Reshared 0 |
| Reshared (E) | Sender success 1 · Outside scope 1 · Stored 1 · Opened 1 · Reshared 1 |
| Missing ledger (F) | Sender success 1 · Outside scope 1 · Stored Unknown · Opened Unknown · Reshared Unknown |
| Lost response reconciled (G) | Sender success 0 · Outside scope 1 · Stored 1 · Opened Unknown · Reshared Unknown |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Sender success | Outside copy confirmed 6 · No such finding 1 · Unresolved 0 | A, B, F, G |
| Add destination | Outside copy confirmed 5 · No such finding 2 · Unresolved 0 | B, F, G |
| Receiver ledger | Outside copy confirmed 4 · No such finding 2 · Unresolved 1 | None |

The relay accepted B but the destination refused it. Sender success plus an external address would overstate the outcome. G is the reverse. The response was lost but a stored copy was confirmed.

Storage alone (C), a read (D) and resharing (E) receive the same storage verdict. Across those three cases the evidence supports three stored copies, two confirmed views and one confirmed reshare. Viewing remains unknown for C.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Is destination storage confirmed??"}
  A -->|Yes| B["Check authorization and later access"]
  A -->|No| C["Distinguish refusal from missing evidence"]
```

Match destination account, version and receipt. Restrict further sharing and update the report as access logs, recipients and recoverable copies become known.

If internal policy requires escalation on an attempt, act before storage is confirmed. This exercise does not establish legal notification duties or deadlines.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-3, IR-4, AC-21](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
