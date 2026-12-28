---
title: "How can you demonstrate that a control worked last quarter?"
description: "Reconcile the quarter-end screen with changes, exceptions and missing transaction records."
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
  label: "06. Quarterly control evidence"
  order: 6
related:
  - security/assurance/01-enforcement-proof
  - security/assurance/02-log-receipts
tags: [audit]
measuredVersions: []
lastReviewed: '2026-12-27'
---

At quarter end, the screen shows every approval rule enabled. A deployment failed in May and an exception was extended in June. An auditor asks whether the control worked throughout April, May and June. Which records would you provide?

[Try the cases](#decision-36) · [Follow-up exercise](#recheck-36) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 6 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/plan.json).

## Conditions for the exercise

<section id="decision-36" data-reasons="{&quot;A&quot;:&quot;April has a complete list and matching decisions and outcomes.&quot;,&quot;B&quot;:&quot;The rule was enabled at quarter end but no valid control covered the May outage.&quot;,&quot;C&quot;:&quot;The records agree after recovery. Assess the earlier outage separately.&quot;,&quot;D&quot;:&quot;Recover the records needed to check the early June population.&quot;,&quot;E&quot;:&quot;This check accepts an approved fallback. It cannot prove uninterrupted automation.&quot;,&quot;F&quot;:&quot;The late June retry conflicts with the decision. Reconcile the affected transaction.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Quarter-end snapshot&quot;, &quot;Interval history&quot;, &quot;Reconcile outcomes&quot;]" data-outcomes="[&quot;Demonstrated&quot;, &quot;Mismatch&quot;, &quot;Unresolved&quot;]" data-start="1">

**For which intervals can you show that the control worked?**

We divided one quarter into six nonoverlapping intervals. The first exercise requires a valid policy or an approved alternative in each interval. The transaction list must be complete and the outcomes must match the decisions. The follow-up checks whether the decisions themselves met the applicable limit.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| April operations (A) | Enabled at close yes · Control valid then yes · Complete list yes · Decision matches outcome yes |
| May deployment (B) | Enabled at close yes · Control valid then no · Complete list yes · Decision matches outcome no |
| After recovery in May (C) | Enabled at close yes · Control valid then yes · Complete list yes · Decision matches outcome yes |
| Early June transactions (D) | Enabled at close yes · Control valid then yes · Complete list unknown · Decision matches outcome yes |
| June fallback (E) | Enabled at close yes · Control valid then yes · Complete list yes · Decision matches outcome yes |
| Late June retry (F) | Enabled at close yes · Control valid then yes · Complete list yes · Decision matches outcome no |

</details>

</section>

<span id="what-changed"></span>

## Intervals the quarter-end snapshot cannot explain

The first rule applies one quarter-end snapshot to all six intervals. The second checks only whether a valid control was in force at the time. The third also checks the completeness of the transaction list and compares decisions with outcomes.

| Rule | Decisions (6 cases) | Differs from policy |
| --- | --- | --- |
| Quarter-end snapshot | Demonstrated 6 · Mismatch 0 · Unresolved 0 | B, D, F |
| Interval history | Demonstrated 5 · Mismatch 1 · Unresolved 0 | D, F |
| Reconcile outcomes | Demonstrated 3 · Mismatch 2 · Unresolved 1 | None |

All six intervals pass the snapshot check. During the failed May deployment in B, no valid control was in force and the outcomes diverged from the decisions. In late June, F had a valid control but a retry produced a different outcome from the decision. Configuration history alone misses F.

The evidence supports April (A), the period after recovery in May (C) and the approved alternative in June (E). Early June (D) remains unresolved because the transaction list may be incomplete. The intervals can differ in length and transaction volume. Three supported intervals out of six cannot establish 50% effectiveness.

<span id="follow-up-exercise--two-matching-records-can-both-be-wrong"></span>

## Follow-up exercise · Recalculate each decision using the applicable limit

<section id="recheck-36" data-recheck="{&quot;methods&quot;:[&quot;Decision and storage&quot;,&quot;Include expected decision&quot;],&quot;outcomes&quot;:[&quot;Supported&quot;,&quot;Mismatch&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Amount 80 · Limit 100&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The order was approved and saved within the limit.&quot;,&quot;reference&quot;:&quot;Supported&quot;,&quot;display&quot;:&quot;Amount 80 · Allow decision yes · Saved yes · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Amount 120 · Limit 100&quot;,&quot;inputs&quot;:&quot;Amount 120 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;An order for 120 was approved and saved despite the limit of 100.&quot;,&quot;reference&quot;:&quot;Mismatch&quot;,&quot;display&quot;:&quot;Amount 120 · Allow decision yes · Saved yes · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Amount 120 · Limit 100&quot;,&quot;inputs&quot;:&quot;Amount 120 · Input approval 0 · Saved 0 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The excess was denied and never saved.&quot;,&quot;reference&quot;:&quot;Supported&quot;,&quot;display&quot;:&quot;Amount 120 · Allow decision no · Saved no · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Amount 80 · Limit 100&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 0 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The approved order was not saved.&quot;,&quot;reference&quot;:&quot;Mismatch&quot;,&quot;display&quot;:&quot;Amount 80 · Allow decision yes · Saved no · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Amount 80 · Limit 100&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 1 · Valid policy 0 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The policy was invalid at the time.&quot;,&quot;reference&quot;:&quot;Mismatch&quot;,&quot;display&quot;:&quot;Amount 80 · Allow decision yes · Saved yes · Valid policy no · Limit 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Amount 80 · Limit 100&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 1 · Fallback limit 0&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;The missing decision cannot be linked to the order.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Amount 80 · Decision record missing · Saved yes · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;?&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Amount 120 · Limit 150&quot;,&quot;inputs&quot;:&quot;Amount 120 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The approved limit of 150 covers 120.&quot;,&quot;reference&quot;:&quot;Supported&quot;,&quot;display&quot;:&quot;Amount 120 · Allow decision yes · Saved yes · Valid policy yes · Limit 150&quot;,&quot;target&quot;:&quot;1&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;Amount 100 · Limit 100&quot;,&quot;inputs&quot;:&quot;Amount 100 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The limit includes 100.&quot;,&quot;reference&quot;:&quot;Supported&quot;,&quot;display&quot;:&quot;Amount 100 · Allow decision yes · Saved yes · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

This separate set has eight intervals with one order each. Orders, policies, decisions and final writes are in separate tables. Both rules require a valid policy. First check whether the final write matched the server’s decision. The second rule also uses the amount and the limit to determine whether the server should have approved the order.

Case IDs restart at A. The standard limit is 100. Only G has an approved alternative limit of 150. An amount equal to the limit qualifies. A missing decision leaves the outcome unresolved.

**Decision and storage → Include expected decision**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Amount 80 · Limit 100 | Amount 80 · Allow decision yes · Saved yes · Valid policy yes · Limit 100 | Supported → Supported |
| B · Amount 120 · Limit 100 | Amount 120 · Allow decision yes · Saved yes · Valid policy yes · Limit 100 | Supported → Mismatch |
| C · Amount 120 · Limit 100 | Amount 120 · Allow decision no · Saved no · Valid policy yes · Limit 100 | Supported → Supported |
| D · Amount 80 · Limit 100 | Amount 80 · Allow decision yes · Saved no · Valid policy yes · Limit 100 | Mismatch → Mismatch |
| E · Amount 80 · Limit 100 | Amount 80 · Allow decision yes · Saved yes · Valid policy no · Limit 100 | Mismatch → Mismatch |
| F · Amount 80 · Limit 100 | Amount 80 · Decision record missing · Saved yes · Valid policy yes · Limit 100 | Unresolved → Unresolved |
| G · Amount 120 · Limit 150 | Amount 120 · Allow decision yes · Saved yes · Valid policy yes · Limit 150 | Supported → Supported |
| H · Amount 100 · Limit 100 | Amount 100 · Allow decision yes · Saved yes · Valid policy yes · Limit 100 | Supported → Supported |

</details>

</section>

Recalculating the decision reduces the supported orders from five to four out of eight. Only B changes. Two other orders also had an amount of 120. The server denied C and the order was never saved. It approved G within the alternative limit and the order was saved.

The system approved and saved A, which was below the limit, and H, which equaled it. D was approved but never saved. E lacked a valid policy. F had a saved order but no decision record, so both rules leave it unresolved. The author created all four tables for this synthetic exercise and assumed the order list was complete.

## Applying the decision

<aside id="key-takeaway" data-next="Split the timeline at deployments and exceptions. Compare each order’s applicable limit, decision and final write." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Two orders for the same amount can have different approval limits. Check the limit that applied to each order.**

In the follow-up, both orders were approved and saved for 120. Approving B was an error because it exceeded the standard limit of 100. Approving G was correct because it fell within the approved alternative limit of 150.

A quarter-end screenshot cannot establish that the control worked throughout the quarter. For each interval, the auditor should compare the limit, decision and final write. Request corrections for errors. If a decision is missing, leave it unresolved until you recover the record and match it to the order.

Report the failed May deployment and the June extension separately. Recovering May’s records still leaves the dates and scope of the June exception to verify.

</aside>

```mermaid
flowchart TD
  A{"Was a policy or approved alternative in force?"} -->|Yes| D
  A -->|No| A2["Interval unproven"]
  A -->|Unknown| A3["Recover policy and exception history"]
  D{"Is the ledger complete and did processing match the decision?"} -->|Yes| G
  D -->|No| D2["Investigate gaps or discrepancies"]
  D -->|Unknown| D3["Recover transaction and processing records"]
  G{"Does the decision match the policy recalculated for that time?"} -->|Yes| G1["Accept evidence for this interval"]
  G -->|No| G2["Trace incorrect decisions and their impact"]
  G -->|Unknown| G3["Recover policy and inputs for that time"]
```

Split the timeline at deployments, exceptions and recoveries. Record the rule version and approval reference for each interval. Check the order list against a separate business ledger. In the first exercise, trace and correct transactions affected by the May deployment failure (B) or the late June retry error (F). Recover the missing records from early June (D) and check all three intervals again.

In the first exercise, E qualifies because the audit objective accepts an approved alternative. If the auditor asks about uninterrupted automation, disclose when the alternative was in use. Evidence from C after recovery cannot establish what happened during the outage in B.

The last question in the diagram requires the amount and the limit for each order. The first exercise has neither. In the follow-up, G passes that check and B fails it even though the decision and the final write agree in both cases.

## Experiment and sources

Two runs of the first exercise using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The author designed both the synthetic cases and the reference decisions. The results cannot establish production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run2/observations.csv)

Checked December 19, 2026. CA-7 covers continuous monitoring. AU-6 addresses the review, analysis and reporting of audit records. CA-2 covers control assessments. The intervals, limits of 100 and 150 and method for recalculating decisions come from this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, AU-6, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run2.json) · [Trial code](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/trial.py) · [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)
