---
title: "Does cutting false alarms make a rule better?"
description: "Count work saved and violations lost when exempting night jobs."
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
  label: "05. Does cutting false alarms make a rule better?"
  order: 5
related:
  - security-detection/01-what-to-detect
  - security-detection/04-event-link
---

Settlement alerts fill the night shift. Someone proposes exempting the entire night account. Would the analyst accept half the workload if genuine violations disappeared too?

[Try the cases](#decision-10) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/plan.json)

## Conditions for the exercise

<section id="decision-10" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;I&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;J&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Original alerts&quot;, &quot;Exclude night account&quot;, &quot;Exempt scoped jobs&quot;]" data-outcomes="[&quot;Alert&quot;, &quot;Suppress&quot;, &quot;Unresolved&quot;]" data-start="0">

**Do both job and destination match the exception??**

Each row is a reviewed transfer. Destination evidence supplied a separate violation label. Decide which transfers to flag. An exception requires both the approved night job and the approved destination. The rules never see the labels.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Scheduled close (A) | Original alert 1 · Night account 1 · Job approved 1 · Destination match 1 |
| Changed destination (B) | Original alert 1 · Night account 1 · Job approved 1 · Destination match 0 |
| Approved retry (C) | Original alert 1 · Night account 1 · Job approved 1 · Destination match 1 |
| Unscheduled job (D) | Original alert 1 · Night account 1 · Job approved 0 · Destination match 1 |
| Daytime check (E) | Original alert 1 · Night account 0 · Job approved 0 · Destination match 1 |
| Unauthorized send (F) | Original alert 1 · Night account 0 · Job approved 0 · Destination match 0 |
| Improper resend (G) | Original alert 1 · Night account 0 · Job approved 0 · Destination match 0 |
| Recovery drill (H) | Original alert 1 · Night account 0 · Job approved 1 · Destination match 1 |
| Missing alert (I) | Original alert 0 · Night account 0 · Job approved 0 · Destination match 0 |
| Normal close (J) | Original alert 0 · Night account 1 · Job approved 1 · Destination match 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 10 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (10 cases) | Differs from policy |
| --- | --- | --- |
| Original alerts | Alert 8 · Suppress 2 · Unresolved 0 | A, C, E, H, I |
| Exclude night account | Alert 4 · Suppress 6 · Unresolved 0 | B, D, E, H, I |
| Exempt scoped jobs | Alert 6 · Suppress 4 · Unresolved 0 | E, H, I |

Four of eight original alerts are violations. Dropping the night account leaves two violations in four alerts. Precision, the share of alerts that were violations, stays at 50%. Recall, the share of the five violations flagged, falls from 80% to 40%.

A scoped exception removes the scheduled close (A) and approved retry (C). Four of the remaining six alerts are violations. It retains the destination change (B) and unscheduled job (D). All three rules miss the original gap (I).

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Do both job and destination match the exception??"}
  A -->|Yes| B["Sample suppressed work again"]
  A -->|No| C["Keep the original alert"]
```

Compare alert IDs before and after the change. Review lost violations first, then sample silent transfers against receipts. Roll back an exception that creates a new miss.

A drop from eight alerts to six is not evidence of a 25% reduction in staff time. Measure handling time per investigation before making that claim.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4.5, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
