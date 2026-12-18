---
title: "When does a detection rule need a new test?"
description: "Check how a workflow change, a missing field and stale exceptions affect the same detection."
translatedFrom: 5d41c848217e79ca4620d513ea39cee42bd38620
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
  label: "07. When does a detection rule need a new test?"
  order: 7
related:
  - security-detection/05-alert-exceptions
  - security/assurance/02-log-receipts
---

No alerts arrived this month. Did violations stop? A transfer application changed and its old destination field went blank. Can the rule stay in service next quarter?

[Try the cases](#decision-31) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/plan.json)

## Conditions for the exercise

<section id="decision-31" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Recent alert&quot;, &quot;Positive test&quot;, &quot;Full regression&quot;]" data-outcomes="[&quot;Keep&quot;, &quot;Revise and retest&quot;, &quot;Unresolved&quot;]" data-start="0">

**Can the rule distinguish violations from legitimate work today, with every exemption justified?**

Each row represents a test suite before redeployment. Required fields must arrive, a positive test must alert and a negative control must stay quiet. Active exemptions need valid justification. Recent alert counts are hypothetical context.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Quiet period (A) | Recent alerts 0 · Fields present 1 · Positive hit 1 · Negative quiet 1 · Exemptions valid 1 |
| Changed field (B) | Recent alerts 0 · Fields present 0 · Positive hit 0 · Negative quiet 1 · Exemptions valid 1 |
| Stale exception (C) | Recent alerts 8 · Fields present 1 · Positive hit 0 · Negative quiet 1 · Exemptions valid 0 |
| New legitimate workflow (D) | Recent alerts 8 · Fields present 1 · Positive hit 1 · Negative quiet 0 · Exemptions valid 1 |
| Exemption under review (E) | Recent alerts 1 · Fields present 1 · Positive hit 1 · Negative quiet 1 · Exemptions valid Unknown |
| Retest after repair (F) | Recent alerts 1 · Fields present 1 · Positive hit 1 · Negative quiet 1 · Exemptions valid 1 |
| Old exclusion found (G) | Recent alerts 1 · Fields present 1 · Positive hit 1 · Negative quiet 1 · Exemptions valid 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Recent alert | Keep 5 · Revise and retest 2 · Unresolved 0 | A, C, D, E, G |
| Positive test | Keep 5 · Revise and retest 2 · Unresolved 0 | D, E, G |
| Full regression | Keep 2 · Revise and retest 4 · Unresolved 1 | None |

Replay the same violation in the two periods with no live alerts (A and B). It triggers an alert in A. In B the rule cannot read the destination and stays quiet. The live counts alone look identical.

D has eight recent alerts and passes the positive test. Only the negative control reveals that newly authorized work triggers an alert too. G passes both tests while retaining an obsolete exclusion.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Can the rule distinguish violations from legitimate work today, with every exemption justified?"}
  A -->|Yes| B["Keep and retest on change"]
  A -->|No| C["Repair the failing condition and retest"]
```

Compare the original destination with its parsed value before and after the change. Restore missing fields, retire expired exemptions and replay the same pair. Record the rule version with the test inputs when the suite passes as in F.

Check the missing approval in E before declaring an exemption expired. If the workflow has ended, confirm the last use and any replacement route before retiring the rule. The exercise establishes no universal shelf life.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, SI-4, CM-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
