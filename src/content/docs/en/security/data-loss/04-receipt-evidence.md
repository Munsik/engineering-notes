---
title: "Does a successful transfer prove a data leak?"
description: "Separate sender success from receipt, access and onward sharing."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
head:
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/recheck.mjs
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
tags: [protection, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A sender reports success. The recipient has no recollection of the file. Can the first incident report claim delivery, viewing or onward sharing?

[Try the cases](#decision-26) · [Follow-up exercise](#recheck-26) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/plan.json).

## Conditions for the exercise

<section id="decision-26" data-reasons="{&quot;A&quot;:&quot;The recipient is authorized. A successful send does not establish delivery outside scope.&quot;,&quot;B&quot;:&quot;The relay accepted the file but the recipient rejected storage.&quot;,&quot;C&quot;:&quot;Storage is confirmed. Access and onward sharing remain unknown.&quot;,&quot;D&quot;:&quot;Storage and viewing were confirmed without further sharing.&quot;,&quot;E&quot;:&quot;Evidence confirms storage outside scope, access and further sharing.&quot;,&quot;F&quot;:&quot;Recover the receipt for this delivery.&quot;,&quot;G&quot;:&quot;The receiver confirms storage despite a missing send acknowledgment.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;]}" data-methods="[&quot;Sender success&quot;, &quot;Add destination&quot;, &quot;Receiver ledger&quot;]" data-outcomes="[&quot;Outside copy confirmed&quot;, &quot;No such finding&quot;, &quot;Unresolved&quot;]" data-start="0">

**Is destination storage confirmed?**

Decide whether a copy was stored outside approved scope. Require a matching destination record for that version. Viewing and sharing are separate claims. A verified refusal counts as zero stored. An unavailable ledger is unknown.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Authorized recipient (A) | Sender success yes · Outside scope no · Stored yes · Opened yes · Reshared no |
| Rejected after relay (B) | Sender success yes · Outside scope yes · Stored no · Opened no · Reshared no |
| Storage only confirmed (C) | Sender success yes · Outside scope yes · Stored yes · Opened unknown · Reshared unknown |
| Viewed (D) | Sender success yes · Outside scope yes · Stored yes · Opened yes · Reshared no |
| Reshared (E) | Sender success yes · Outside scope yes · Stored yes · Opened yes · Reshared yes |
| Missing ledger (F) | Sender success yes · Outside scope yes · Stored unknown · Opened unknown · Reshared unknown |
| Lost response reconciled (G) | Sender success no · Outside scope yes · Stored yes · Opened unknown · Reshared unknown |

</details>

</section>

<span id="what-changed"></span>

## Sender acknowledgments and copies saved at the destination

The first seven cases ask whether the recipient stored a copy outside the approved scope. Viewing and forwarding require separate evidence.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Sender success | Outside copy confirmed 6 · No such finding 1 · Unresolved 0 | A, B, F, G |
| Add destination | Outside copy confirmed 5 · No such finding 2 · Unresolved 0 | B, F, G |
| Receiver ledger | Outside copy confirmed 4 · No such finding 2 · Unresolved 1 | None |

The relay accepted B but the destination refused it. Sender success plus an external address would overstate the outcome. G is the reverse. The response was lost but a stored copy was confirmed.

Storage alone (C), a read (D) and resharing (E) receive the same storage verdict. Including G, four cases establish out-of-scope storage. Across C, D and E alone the evidence supports three stored copies, two confirmed views and one confirmed reshare. Viewing remains unknown for C.

<span id="follow-up-exercise--does-the-receipt-belong-to-this-file"></span>

## Follow-up exercise · Matching a receipt to a file

<section id="recheck-26" data-recheck="{&quot;methods&quot;:[&quot;Sender inference&quot;,&quot;Verify receipt&quot;],&quot;outcomes&quot;:[&quot;Outside storage&quot;,&quot;Not applicable&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Matched receipt&quot;,&quot;inputs&quot;:&quot;Send succeeded 1 · Outside scope 1 · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed 1 · Shared 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Expected receiver and version 2 · 7 / Observed 2 · 7&quot;,&quot;reference&quot;:&quot;Outside storage&quot;,&quot;display&quot;:&quot;Send succeeded yes · Outside scope yes · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed yes · Shared yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Lost reply&quot;,&quot;inputs&quot;:&quot;Send succeeded 0 · Outside scope 1 · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed ? · Shared ?&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Expected receiver and version 2 · 7 / Observed 2 · 7&quot;,&quot;reference&quot;:&quot;Outside storage&quot;,&quot;display&quot;:&quot;Send succeeded no · Outside scope yes · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed unknown · Shared unknown&quot;,&quot;target&quot;:&quot;1&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Older version&quot;,&quot;inputs&quot;:&quot;Send succeeded 1 · Outside scope 1 · Recorded receiver 2 · Received version 6 · Intended receiver 2 · Expected version 7 · Viewed 1 · Shared 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Expected receiver and version 2 · 7 / Observed 2 · 6&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Send succeeded yes · Outside scope yes · Recorded receiver 2 · Received version 6 · Intended receiver 2 · Expected version 7 · Viewed yes · Shared no&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Other recipient&quot;,&quot;inputs&quot;:&quot;Send succeeded 1 · Outside scope 1 · Recorded receiver 3 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed 1 · Shared 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Expected receiver and version 2 · 7 / Observed 3 · 7&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Send succeeded yes · Outside scope yes · Recorded receiver 3 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed yes · Shared no&quot;,&quot;target&quot;:&quot;?&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;No ledger&quot;,&quot;inputs&quot;:&quot;Send succeeded 1 · Outside scope 1 · Recorded receiver ? · Received version ? · Intended receiver 2 · Expected version 7 · Viewed ? · Shared ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Expected receiver and version 2 · 7 / Observed ? · ?&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Send succeeded yes · Outside scope yes · Recorded receiver unknown · Received version unknown · Intended receiver 2 · Expected version 7 · Viewed unknown · Shared unknown&quot;,&quot;target&quot;:&quot;?&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Within scope&quot;,&quot;inputs&quot;:&quot;Send succeeded 1 · Outside scope 0 · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed 1 · Shared 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Expected receiver and version 2 · 7 / Observed 2 · 7&quot;,&quot;reference&quot;:&quot;Not applicable&quot;,&quot;display&quot;:&quot;Send succeeded yes · Outside scope no · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed yes · Shared no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Stored before viewing&quot;,&quot;inputs&quot;:&quot;Send succeeded 1 · Outside scope 1 · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed 0 · Shared 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Expected receiver and version 2 · 7 / Observed 2 · 7&quot;,&quot;reference&quot;:&quot;Outside storage&quot;,&quot;display&quot;:&quot;Send succeeded yes · Outside scope yes · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed no · Shared no&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

Compare sender success outside scope with a match on both receiver ID and version. An unrelated receipt cannot prove that this file was never stored.

This separate set has 7 cases. IDs restart at A.

**Sender inference → Verify receipt**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Matched receipt | Send succeeded yes · Outside scope yes · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed yes · Shared yes | Outside storage → Outside storage |
| B · Lost reply | Send succeeded no · Outside scope yes · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed unknown · Shared unknown | Not applicable → Outside storage |
| C · Older version | Send succeeded yes · Outside scope yes · Recorded receiver 2 · Received version 6 · Intended receiver 2 · Expected version 7 · Viewed yes · Shared no | Outside storage → Unresolved |
| D · Other recipient | Send succeeded yes · Outside scope yes · Recorded receiver 3 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed yes · Shared no | Outside storage → Unresolved |
| E · No ledger | Send succeeded yes · Outside scope yes · Recorded receiver unknown · Received version unknown · Intended receiver 2 · Expected version 7 · Viewed unknown · Shared unknown | Outside storage → Unresolved |
| F · Within scope | Send succeeded yes · Outside scope no · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed yes · Shared no | Not applicable → Not applicable |
| G · Stored before viewing | Send succeeded yes · Outside scope yes · Recorded receiver 2 · Received version 7 · Intended receiver 2 · Expected version 7 · Viewed no · Shared no | Outside storage → Outside storage |

</details>

</section>

A, B and G establish out-of-scope storage with matching receiver and version. B lacks a successful send indicator. Receipts for C and D cannot establish this delivery. Both remain unresolved along with E.

These seven cases are separate from the first set. Join request IDs to receipts and investigate D for a possible separate delivery. Report viewing and sharing independently of storage.

## Applying the decision

<aside id="key-takeaway" data-next="Match the recipient, version and receipt ID, then look separately for access and forwarding records." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Confirm external storage only when a destination record matches the transfer.**

One file was stored without a success signal from the sender. A receipt for a different version could not establish delivery of this copy.

Restrict further sharing of copies matched by recipient account, version and receipt ID. If policy requires reporting attempts, report promptly and update the storage status as evidence arrives.

A receipt still leaves viewing and resharing unconfirmed. For each extension of the initial report, record when the supporting evidence arrived and which action it establishes.

</aside>

```mermaid
flowchart TD
  A{"Is the destination outside scope?"} -->|Yes| D
  A -->|No| A2["No out-of-scope storage"]
  A -->|Unknown| A3["Verify the approved destination"]
  D{"Does a matching receipt confirm storage of this version?"} -->|Yes| D1["Confirm storage outside scope"]
  D -->|Receipt rejected| D2["Exclude confirmed rejections"]
  D -->|Unknown| D3["Recover a matching receipt"]
```

Match destination account, version and receipt. Restrict further sharing and update the report as access logs, recipients and recoverable copies become known.

If internal policy requires escalation on an attempt, act before storage is confirmed. This exercise does not establish legal notification duties or deadlines.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/run2/observations.csv)

Checked December 19, 2026. AU-3 covers audit content, AC-21 sharing permissions and IR-4 incident handling. A matching receipt in this exercise establishes storage of that version. Reading and onward sharing need separate evidence.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-3, IR-4, AC-21](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/26/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/26/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/26/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/26/run2.json)
