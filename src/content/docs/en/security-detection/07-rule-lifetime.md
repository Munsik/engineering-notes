---
title: "When does a detection rule need a new test?"
description: "Check how a workflow change, a missing field and stale exceptions affect the same detection."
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
  label: "07. When does a detection rule need a new test?"
  order: 7
related:
  - security-detection/05-alert-exceptions
  - security/assurance/02-log-receipts
tags: [alerts, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

No alerts arrived this month. Did violations stop? A transfer application changed and its old destination field went blank. Can the rule stay in service next quarter?

[Try the cases](#decision-31) · [Follow-up exercise](#recheck-31) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/plan.json).

## Conditions for the exercise

<section id="decision-31" data-reasons="{&quot;A&quot;:&quot;The rule distinguishes both tests and has valid exceptions despite a quiet period.&quot;,&quot;B&quot;:&quot;The missing destination hid the violation. Check field extraction.&quot;,&quot;C&quot;:&quot;Remove the expired exception and rerun the violation test.&quot;,&quot;D&quot;:&quot;The rule also flagged a newly authorized workflow.&quot;,&quot;E&quot;:&quot;Recover the exception approval before deciding.&quot;,&quot;F&quot;:&quot;After restoration only the violation triggered and exemptions are valid.&quot;,&quot;G&quot;:&quot;Both tests passed but an invalid exception remains.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Recent alert&quot;, &quot;Positive test&quot;, &quot;Full regression&quot;]" data-outcomes="[&quot;Keep&quot;, &quot;Revise and retest&quot;, &quot;Unresolved&quot;]" data-start="0">

**Can the rule distinguish violations from legitimate work today, with every exemption justified?**

The first table assumes test outcomes. The follow-up runs a local rule on parsed events. Required fields must arrive, a positive test must alert and a negative control must stay quiet. Active exemptions need valid justification. Recent alert counts are hypothetical context.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Quiet period (A) | Recent alerts 0 · Fields present yes · Violation detected yes · No alert on normal test yes · Exemptions valid yes |
| Changed field (B) | Recent alerts 0 · Fields present no · Violation detected no · No alert on normal test yes · Exemptions valid yes |
| Stale exception (C) | Recent alerts 8 · Fields present yes · Violation detected no · No alert on normal test yes · Exemptions valid no |
| New legitimate workflow (D) | Recent alerts 8 · Fields present yes · Violation detected yes · No alert on normal test no · Exemptions valid yes |
| Exemption under review (E) | Recent alerts 1 · Fields present yes · Violation detected yes · No alert on normal test yes · Exemptions valid unknown |
| Retest after repair (F) | Recent alerts 1 · Fields present yes · Violation detected yes · No alert on normal test yes · Exemptions valid yes |
| Old exclusion found (G) | Recent alerts 1 · Fields present yes · Violation detected yes · No alert on normal test yes · Exemptions valid no |

</details>

</section>

<span id="what-changed"></span>

## Retesting two periods without alerts

Alert counts and test outcomes for these seven periods are inputs. The follow-up runs a local rule after changing the field mapping.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Recent alert | Keep 5 · Revise and retest 2 · Unresolved 0 | A, C, D, E, G |
| Positive test | Keep 5 · Revise and retest 2 · Unresolved 0 | D, E, G |
| Full regression | Keep 2 · Revise and retest 4 · Unresolved 1 | None |

Assume a hit in A and a miss with a missing destination in B. These assigned outcomes alone cannot establish causality. The live counts alone look identical.

D has eight recent alerts and passes the positive test. Only the negative control reveals that newly authorized work triggers an alert too. G passes both tests while retaining an obsolete exclusion.

## Follow-up exercise · Replaying the same events with a different field mapping

<section id="recheck-31" data-recheck="{&quot;methods&quot;:[&quot;Quiet normal event&quot;,&quot;Fields and both events&quot;],&quot;outcomes&quot;:[&quot;Pass&quot;,&quot;Retest&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Original mapping&quot;,&quot;inputs&quot;:&quot;Extraction key dest&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Missing destinations 0 · Alert ID V&quot;,&quot;reference&quot;:&quot;Pass&quot;,&quot;display&quot;:&quot;Extraction key dest&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Wrong mapping&quot;,&quot;inputs&quot;:&quot;Extraction key recipient&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Missing destinations 2 · Alert ID None&quot;,&quot;reference&quot;:&quot;Retest&quot;,&quot;display&quot;:&quot;Extraction key recipient&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Restored mapping&quot;,&quot;inputs&quot;:&quot;Extraction key dest&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Missing destinations 0 · Alert ID V&quot;,&quot;reference&quot;:&quot;Pass&quot;,&quot;display&quot;:&quot;Extraction key dest&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

The two JSON records store the destination in dest. Neither has a field called recipient. Normal event N goes to an internal address and violation V to an external one. Change only the field that feeds the SQLite check. First check for silence on N. The second check passes only if the destination can be read from each event and V alone triggers an alert.

This separate set has 3 cases. IDs restart at A.

**Quiet normal event → Fields and both events**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Original mapping | Extraction key dest | Pass → Pass |
| B · Wrong mapping | Extraction key recipient | Pass → Retest |
| C · Restored mapping | Extraction key dest | Pass → Pass |

</details>

</section>

A returned V. Reading the absent recipient field in B produced two missing destinations and zero alerts. Restoring dest in C brought V back. In both runs, N triggered no alerts in any of the three cases (A, B and C).

This isolates one mapping change in a local SQL rule. Stale exclusions require a separate test. Before rollout, compare both event IDs and verify delivery through the real alerting path.

## Applying the decision

<aside id="key-takeaway" data-next="Compare the raw and mapped destinations, then replay a known violation and a legitimate transfer." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If a known violation no longer triggers an alert, investigate the monitoring gap before reporting a quiet month.**

To test a quiet rule, replay a known violation and a legitimate transaction. Check that the rule alerts only on the violation. In both runs, cases A and C read the original field and flagged the violation. Case B read a field missing from both events and missed the violation. None of the three cases raised an alert for the legitimate transaction.

Compare the raw and mapped recipient values. If the values match but the rule still misses the violation, check for exceptions. If the workflow has ended, identify any replacement route before retiring the rule.

After fixing the transformation, check whether you can replay the affected interval. A successful test today leaves the earlier monitoring gap unresolved.

</aside>

```mermaid
flowchart TD
  A{"Are required fields and exception approvals valid?"} -->|Yes| D
  A -->|No| A2["Correct the mapping or exception and retest"]
  A -->|Unknown| A3["Recover raw fields and approvals"]
  D{"Did only the violation trigger an alert?"} -->|Yes| D1["Keep and retest at the next change"]
  D -->|No| D2["Correct and retest both cases"]
  D -->|Unknown| D3["Verify test evidence"]
```

Compare the original destination with its parsed value before and after the change. Restore missing fields, retire expired exemptions and replay the same pair. Record the rule version with the test inputs once the rule distinguishes both cases again, as in the first exercise (F).

Check the missing approval in the first exercise (E) before declaring an exemption expired. If the workflow has ended, confirm the last use and any replacement route before retiring the rule. The exercise establishes no universal shelf life.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/run2/observations.csv)

Checked December 19, 2026. CA-7 and SI-4 address monitoring. CM-3 covers configuration changes. Here a field transformation change prompts a replay of both legitimate activity and a violation.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, SI-4, CM-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

We ran the additional test twice in separate processes. Each run compared three cases using the same two events. The results were identical. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/run2.json) · [Trial code](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/trial.py) · [Source events](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/events.jsonl)
