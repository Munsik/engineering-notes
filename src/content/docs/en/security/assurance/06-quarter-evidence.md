---
title: "How can you demonstrate that a control worked last quarter?"
description: "Reconcile the quarter-end screen with changes, exceptions and missing transaction records."
translatedFrom: fa5aec8d7001df2b65042791a13e2ce9a97e44bd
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
  label: "06. How can you demonstrate that a control worked last quarter?"
  order: 6
related:
  - security/assurance/01-enforcement-proof
  - security/assurance/02-log-receipts
---

All approval rules are enabled at quarter end. A deployment failed in May and an exception was extended in June. What can you show an auditor asking about the whole April–June period?

[Try the cases](#decision-36) · [Follow-up exercise](#recheck-36) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 6 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/plan.json).

## Conditions for the exercise

<section id="decision-36" data-reasons="{&quot;A&quot;:&quot;April has a complete list and matching decisions and outcomes.&quot;,&quot;B&quot;:&quot;The rule was enabled at quarter end but no valid control covered the May outage.&quot;,&quot;C&quot;:&quot;The records agree after recovery. Assess the earlier outage separately.&quot;,&quot;D&quot;:&quot;Recover the records needed to check the early June population.&quot;,&quot;E&quot;:&quot;This check accepts an approved fallback. It cannot prove uninterrupted automation.&quot;,&quot;F&quot;:&quot;The late June retry conflicts with the decision. Reconcile the affected transaction.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Quarter-end snapshot&quot;, &quot;Interval history&quot;, &quot;Reconcile outcomes&quot;]" data-outcomes="[&quot;Demonstrated&quot;, &quot;Mismatch&quot;, &quot;Unresolved&quot;]" data-start="1">

**Do decisions and outcomes agree for the interval?**

Check six intervals against one quarter-end snapshot. Each needs a valid policy or fallback, a complete order list and matching decisions and outcomes. The follow-up tests policy correctness.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| April operations (A) | Enabled at close yes · Control valid then yes · Complete list yes · Decision matches outcome yes |
| May failed release (B) | Enabled at close yes · Control valid then no · Complete list yes · Decision matches outcome no |
| May after recovery (C) | Enabled at close yes · Control valid then yes · Complete list yes · Decision matches outcome yes |
| Early June log gap (D) | Enabled at close yes · Control valid then yes · Complete list unknown · Decision matches outcome yes |
| June approved fallback (E) | Enabled at close yes · Control valid then yes · Complete list yes · Decision matches outcome yes |
| Late June retry error (F) | Enabled at close yes · Control valid then yes · Complete list yes · Decision matches outcome no |

</details>

</section>

<span id="what-changed"></span>

## Intervals the quarter-end snapshot cannot explain

All six intervals share the same quarter-end snapshot. The second rule adds policy history and the third also checks transaction outcomes.

| Rule | Decisions (6 cases) | Differs from policy |
| --- | --- | --- |
| Quarter-end snapshot | Demonstrated 6 · Mismatch 0 · Unresolved 0 | B, D, F |
| Interval history | Demonstrated 5 · Mismatch 1 · Unresolved 0 | D, F |
| Reconcile outcomes | Demonstrated 3 · Mismatch 2 · Unresolved 1 | None |

The quarter-end snapshot alone would clear all six intervals. Change history exposes the failed May deployment in B. In late June (F) the policy was valid but the retry outcome diverged. Configuration history alone misses this discrepancy.

A, C and E have supporting evidence. B and F show discrepancies. D stays unresolved because the transaction list may be incomplete. Intervals can differ in duration and volume. Demonstrating three of six does not establish 50% effectiveness.

<span id="follow-up-exercise--two-matching-records-can-both-be-wrong"></span>

## Follow-up exercise · Recalculate each decision using the applicable limit

<section id="recheck-36" data-recheck="{&quot;methods&quot;:[&quot;Decision and storage&quot;,&quot;Include expected decision&quot;],&quot;outcomes&quot;:[&quot;Supported&quot;,&quot;Mismatch&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Normal order&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The order was approved and saved within the limit.&quot;,&quot;reference&quot;:&quot;Supported&quot;,&quot;display&quot;:&quot;Amount 80 · Allow decision yes · Saved yes · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Incorrect approval&quot;,&quot;inputs&quot;:&quot;Amount 120 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;An order for 120 was approved and saved despite the limit of 100.&quot;,&quot;reference&quot;:&quot;Mismatch&quot;,&quot;display&quot;:&quot;Amount 120 · Allow decision yes · Saved yes · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Correct denial&quot;,&quot;inputs&quot;:&quot;Amount 120 · Input approval 0 · Saved 0 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The excess was denied and never saved.&quot;,&quot;reference&quot;:&quot;Supported&quot;,&quot;display&quot;:&quot;Amount 120 · Allow decision no · Saved no · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Approved but missing&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 0 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The approved order was not saved.&quot;,&quot;reference&quot;:&quot;Mismatch&quot;,&quot;display&quot;:&quot;Amount 80 · Allow decision yes · Saved no · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Invalid policy&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 1 · Valid policy 0 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The policy was invalid at the time.&quot;,&quot;reference&quot;:&quot;Mismatch&quot;,&quot;display&quot;:&quot;Amount 80 · Allow decision yes · Saved yes · Valid policy no · Limit 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Decision missing&quot;,&quot;inputs&quot;:&quot;Amount 80 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 1 · Fallback limit 0&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;The missing decision cannot be linked to the order.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Amount 80 · Decision record missing · Saved yes · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;?&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Approved fallback&quot;,&quot;inputs&quot;:&quot;Amount 120 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The approved limit of 150 covers 120.&quot;,&quot;reference&quot;:&quot;Supported&quot;,&quot;display&quot;:&quot;Amount 120 · Allow decision yes · Saved yes · Valid policy yes · Limit 150&quot;,&quot;target&quot;:&quot;1&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;At limit&quot;,&quot;inputs&quot;:&quot;Amount 100 · Input approval 1 · Saved 1 · Valid policy 1 · Decision missing 0 · Fallback limit 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The limit includes 100.&quot;,&quot;reference&quot;:&quot;Supported&quot;,&quot;display&quot;:&quot;Amount 100 · Allow decision yes · Saved yes · Valid policy yes · Limit 100&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

This separate set has eight new intervals with one order each. Orders, policies, decisions and final states occupy separate tables. Require a valid policy. Allow up to 100, or 150 only under G’s approved fallback. First compare decisions with storage. Then recalculate the expected decision from the amount. A missing decision leaves the outcome unresolved.

This separate set has 8 cases. IDs restart at A.

**Decision and storage → Include expected decision**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Normal order | Amount 80 · Allow decision yes · Saved yes · Valid policy yes · Limit 100 | Supported → Supported |
| B · Incorrect approval | Amount 120 · Allow decision yes · Saved yes · Valid policy yes · Limit 100 | Supported → Mismatch |
| C · Correct denial | Amount 120 · Allow decision no · Saved no · Valid policy yes · Limit 100 | Supported → Supported |
| D · Approved but missing | Amount 80 · Allow decision yes · Saved no · Valid policy yes · Limit 100 | Mismatch → Mismatch |
| E · Invalid policy | Amount 80 · Allow decision yes · Saved yes · Valid policy no · Limit 100 | Mismatch → Mismatch |
| F · Decision missing | Amount 80 · Decision record missing · Saved yes · Valid policy yes · Limit 100 | Unresolved → Unresolved |
| G · Approved fallback | Amount 120 · Allow decision yes · Saved yes · Valid policy yes · Limit 150 | Supported → Supported |
| H · At limit | Amount 100 · Allow decision yes · Saved yes · Valid policy yes · Limit 100 | Supported → Supported |

</details>

</section>

Only the incorrect approval (B) changes the result when the limit is checked independently. Supported intervals fall from five to four out of eight. F has an order but no decision record.

This synthetic test has one transaction per interval. The order list is assumed complete and was created by the same author. In an audit, reconcile the population with another business record and verify effective limits and exception IDs.

## Applying the decision

<aside id="key-takeaway" data-next="Split the timeline at deployments and exceptions. Compare each order’s applicable limit, decision and final write." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**A quarter-end screenshot cannot establish that the control worked throughout the quarter. Compare each order’s applicable limit with the actual decision and the final write.**

The system approved and stored two orders for 120 each. It should have denied order B under the standard limit of 100. An approved exception raised the limit for order G to 150.

Report incorrect decisions separately from missing records. Leave intervals with missing decisions unresolved until you recover the records and reconcile them against the orders for that period.

Report the failed May deployment and the June exception extension separately. Recovering evidence for one interval may leave the other unresolved.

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

Split the period at releases, exceptions and recoveries. Record the rule version and approval reference for each interval. Match the eligible population from an independent ledger to execution records. Return to the six intervals in the first exercise. Correct the transactions affected by the May release failure (B) and the late June retry error (F). Restore the missing records from early June (D), then reconcile the same intervals again.

The June exception (E) passes because the objective allows an approved fallback. An audit of uninterrupted automation would require separate disclosure of that fallback. Successful recovery in C cannot supply the missing assurance for B.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run2/observations.csv)

Checked December 19, 2026. We apply continuous monitoring (CA-7), audit review (AU-6) and assessment (CA-2) to a quarterly review. Dividing the period and rechecking each order against the limit in force are choices for this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, AU-6, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run2.json) · [Trial code](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/trial.py) · [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)
