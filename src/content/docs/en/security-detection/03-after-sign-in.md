---
title: "What can a successful sign-in tell you about account takeover?"
description: "If a familiar device reads another branch’s records, match the session to the privilege change and the approved scope of work."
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
  label: "03. What can a successful sign-in tell you about account takeover?"
  order: 3
related:
  - security-detection/04-event-link
  - security/identity/01-account-cutoff
tags: [access, alerts]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A familiar device signs in to a settlement account. Its branch list expands and it reads another branch’s transactions. A traveler also signs in from a new device. Whose activity would you verify first?

[Try the cases](#decision-09) · [Follow-up exercise](#recheck-09) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/plan.json).

## Conditions for the exercise

<section id="decision-09" data-reasons="{&quot;A&quot;:&quot;New unapproved rights were used on a familiar device.&quot;,&quot;B&quot;:&quot;A new device alone cannot establish misuse.&quot;,&quot;C&quot;:&quot;The additional rights were approved for support.&quot;,&quot;D&quot;:&quot;No use was recorded. Review the grant separately.&quot;,&quot;E&quot;:&quot;Recover the change approval.&quot;,&quot;F&quot;:&quot;The restored record verifies approval.&quot;,&quot;G&quot;:&quot;The read used existing rights. Review other signals separately.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;New device&quot;, &quot;Grant used&quot;, &quot;Unapproved grant used&quot;]" data-outcomes="[&quot;Verify first&quot;, &quot;Routine review&quot;, &quot;Unresolved&quot;]" data-start="0">

**Was the new right exercised?**

All sign-ins succeeded. A priority review does not establish account takeover. The first exercise assumes the read and change have already been linked. Prioritize use of a newly granted privilege to read data without an approved change. Device novelty is context. Distinguish a missing approval log from confirmed absence of approval.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Familiar device read (A) | New device no · Grant changed yes · Approved no · New right used yes |
| Travel sign-in (B) | New device yes · Grant changed no · Approved no · New right used no |
| Approved cover (C) | New device yes · Grant changed yes · Approved yes · New right used yes |
| Unused grant (D) | New device no · Grant changed yes · Approved no · New right used no |
| Missing change ticket (E) | New device no · Grant changed yes · Approved unknown · New right used yes |
| Recovered ticket (F) | New device no · Grant changed yes · Approved yes · New right used yes |
| Retry with old rights (G) | New device no · Grant changed no · Approved no · New right used no |

</details>

</section>

<span id="what-changed"></span>

## New devices and access to another branch

Among seven cases, A and F both use new access on a familiar device. Only the approval differs.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| New device | Verify first 2 · Routine review 5 · Unresolved 0 | A, B, C, E |
| Grant used | Verify first 4 · Routine review 3 · Unresolved 0 | C, E, F |
| Unapproved grant used | Verify first 1 · Routine review 5 · Unresolved 1 | None |

A new-device filter misses the read from a familiar device (A). It flags both the traveler (B) and the authorized substitute (C). Check who approved the branch change and when the approval applied.

Requiring use of a new right still catches approved cover (C). The missing ticket (E) is ambiguous. Compare it with the recovered approval (F) to see how a legitimate shift can become suspicious.

<span id="follow-up-exercise--did-the-two-events-come-from-the-same-sign-in"></span>

## Follow-up exercise · Matching two events to a sign-in

<section id="recheck-09" data-recheck="{&quot;methods&quot;:[&quot;Use flag&quot;,&quot;Session and time&quot;],&quot;outcomes&quot;:[&quot;Prioritize&quot;,&quot;Review separately&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Same session&quot;,&quot;inputs&quot;:&quot;Grant minute 0 · Read minute 2 · Grant session 11 · Read session 11 · Changed 1 · Approved 0 · Use flag 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Time difference in minutes is 2. Same session.&quot;,&quot;reference&quot;:&quot;Prioritize&quot;,&quot;display&quot;:&quot;Grant minute 0 · Read minute 2 · Grant session 11 · Read session 11 · Changed yes · Approved no · Use flag yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Other session&quot;,&quot;inputs&quot;:&quot;Grant minute 0 · Read minute 2 · Grant session 11 · Read session 12 · Changed 1 · Approved 0 · Use flag 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Time difference in minutes is 2. Different sessions.&quot;,&quot;reference&quot;:&quot;Review separately&quot;,&quot;display&quot;:&quot;Grant minute 0 · Read minute 2 · Grant session 11 · Read session 12 · Changed yes · Approved no · Use flag yes&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Reversed order&quot;,&quot;inputs&quot;:&quot;Grant minute 0 · Read minute -1 · Grant session 11 · Read session 11 · Changed 1 · Approved 0 · Use flag 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Time difference in minutes is -1. Same session.&quot;,&quot;reference&quot;:&quot;Review separately&quot;,&quot;display&quot;:&quot;Grant minute 0 · Read minute -1 · Grant session 11 · Read session 11 · Changed yes · Approved no · Use flag yes&quot;,&quot;target&quot;:&quot;0&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;10-minute boundary&quot;,&quot;inputs&quot;:&quot;Grant minute 0 · Read minute 10 · Grant session 11 · Read session 11 · Changed 1 · Approved 0 · Use flag 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Time difference in minutes is 10. Same session.&quot;,&quot;reference&quot;:&quot;Prioritize&quot;,&quot;display&quot;:&quot;Grant minute 0 · Read minute 10 · Grant session 11 · Read session 11 · Changed yes · Approved no · Use flag yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;After 11 minutes&quot;,&quot;inputs&quot;:&quot;Grant minute 0 · Read minute 11 · Grant session 11 · Read session 11 · Changed 1 · Approved 0 · Use flag 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Time difference in minutes is 11. Same session.&quot;,&quot;reference&quot;:&quot;Review separately&quot;,&quot;display&quot;:&quot;Grant minute 0 · Read minute 11 · Grant session 11 · Read session 11 · Changed yes · Approved no · Use flag yes&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Missing session&quot;,&quot;inputs&quot;:&quot;Grant minute 0 · Read minute 2 · Grant session 11 · Read session ? · Changed 1 · Approved 0 · Use flag 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Time difference in minutes is 2. Session unknown.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Grant minute 0 · Read minute 2 · Grant session 11 · Read session unknown · Changed yes · Approved no · Use flag yes&quot;,&quot;target&quot;:&quot;?&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Approved change&quot;,&quot;inputs&quot;:&quot;Grant minute 0 · Read minute 2 · Grant session 11 · Read session 11 · Changed 1 · Approved 1 · Use flag 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Time difference in minutes is 2. Same session.&quot;,&quot;reference&quot;:&quot;Review separately&quot;,&quot;display&quot;:&quot;Grant minute 0 · Read minute 2 · Grant session 11 · Read session 11 · Changed yes · Approved yes · Use flag yes&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;Existing right&quot;,&quot;inputs&quot;:&quot;Grant minute 0 · Read minute 2 · Grant session 11 · Read session 11 · Changed 0 · Approved 0 · Use flag 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Time difference in minutes is 2. Same session.&quot;,&quot;reference&quot;:&quot;Review separately&quot;,&quot;display&quot;:&quot;Grant minute 0 · Read minute 2 · Grant session 11 · Read session 11 · Changed no · Approved no · Use flag no&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

Start with a flag for use of an unapproved privilege change. Then require a read in the same session within 0–10 minutes after the grant, inclusive. Both timestamps use the same clock.

This separate set has 8 cases. IDs restart at A.

**Use flag → Session and time**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Same session | Grant minute 0 · Read minute 2 · Grant session 11 · Read session 11 · Changed yes · Approved no · Use flag yes | Prioritize → Prioritize |
| B · Other session | Grant minute 0 · Read minute 2 · Grant session 11 · Read session 12 · Changed yes · Approved no · Use flag yes | Prioritize → Review separately |
| C · Reversed order | Grant minute 0 · Read minute -1 · Grant session 11 · Read session 11 · Changed yes · Approved no · Use flag yes | Prioritize → Review separately |
| D · 10-minute boundary | Grant minute 0 · Read minute 10 · Grant session 11 · Read session 11 · Changed yes · Approved no · Use flag yes | Prioritize → Prioritize |
| E · After 11 minutes | Grant minute 0 · Read minute 11 · Grant session 11 · Read session 11 · Changed yes · Approved no · Use flag yes | Prioritize → Review separately |
| F · Missing session | Grant minute 0 · Read minute 2 · Grant session 11 · Read session unknown · Changed yes · Approved no · Use flag yes | Prioritize → Unresolved |
| G · Approved change | Grant minute 0 · Read minute 2 · Grant session 11 · Read session 11 · Changed yes · Approved yes · Use flag yes | Review separately → Review separately |
| H · Existing right | Grant minute 0 · Read minute 2 · Grant session 11 · Read session 11 · Changed no · Approved no · Use flag no | Review separately → Review separately |

</details>

</section>

Both A and B show a read two minutes later. B crosses sessions 11 and 12. C reverses the order. D qualifies at exactly ten minutes. F lacks a session ID, so the link remains unresolved.

A person may continue work across sessions. Trace unmatched reads separately and calibrate the window against actual delays. The check cannot establish account takeover.

## Applying the decision

<aside id="key-takeaway" data-next="Match the branch approval to the read session and contact the owner through a separate channel." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Check permission for a cross-branch read even when the device is familiar.**

A familiar device was used to read another branch’s records. In a separate test, a read just 2 minutes after a grant belonged to a different session.

Match the grant approval to the read session and confirm the change with the owner through a separate channel. A session change weakens the link, but a reported loss still warrants checking what was read.

A traveler can confirm a sign-in without authorizing a change in branch access. Hand off the confirmed event and the outstanding access review separately.

</aside>

Use this sequence to link the two records in the follow-up exercise. If a cross-branch read independently violates policy, investigate that read even when the link fails.

```mermaid
flowchart TD
  A{"Was the new grant used in the same session within 0–10 min?"} -->|Yes| D
  A -->|No| A2["Review separately and investigate any independent violation"]
  A -->|Unknown| A3["Check session IDs and timestamps"]
  D{"Was the change approved?"} -->|Yes| D1["Routine review"]
  D -->|No| D2["Prioritize use of the unapproved grant"]
  D -->|Unknown| D3["Recover the approval record"]
```

Join the session, grant issuer and permission used for the read. Confirm shift changes through a separate channel. Revoke an unauthorized grant and retest the existing session.

In the first exercise, the user reads again with existing permissions (G). That alone cannot establish a takeover. A report of harm warrants checking what the original rights exposed. The reference here sets investigation order.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/run2/observations.csv)

Checked December 19, 2026. AC-2.12 addresses atypical account use and AU-6.3 covers correlation across repositories. The follow-up exercise uses a shared session and a ten-minute window to decide which events belong together.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.12, AU-6.3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/09/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/09/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/09/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/09/run2.json)
