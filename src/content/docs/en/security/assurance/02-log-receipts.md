---
title: "How do you know security logs are arriving?"
description: "Find a missing event even when collector and storage totals match."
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
  label: "02. How do you know security logs are arriving?"
  order: 2
related:
  - security/assurance/01-enforcement-proof
  - security-detection/04-event-link
---

Two test events produced two searchable rows. Both rows have the same event ID. Did a record disappear before or after collection?

[Try the cases](#decision-12) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/plan.json)

## Conditions for the exercise

<section id="decision-12" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Collector receipt&quot;, &quot;Any search hit&quot;, &quot;Reconcile each ID&quot;]" data-outcomes="[&quot;Pass&quot;, &quot;Investigate&quot;, &quot;Unresolved&quot;]" data-start="0">

**Does the collector have the source ID??**

One row follows one source event ID. Require a collector receipt and exactly one searchable copy within five minutes of emission. Time runs from emission to first search hit. Zero copies means a confirmed absence at close.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Duplicate retry (A) | Collector receipt 1 · Stored copies 2 · Minutes to search 1 |
| Missing after collection (B) | Collector receipt 1 · Stored copies 0 · Minutes to search Unknown |
| Missing before collection (C) | Collector receipt 0 · Stored copies 0 · Minutes to search Unknown |
| At deadline (D) | Collector receipt 1 · Stored copies 1 · Minutes to search 5 |
| Late arrival (E) | Collector receipt 1 · Stored copies 1 · Minutes to search 6 |
| Search unavailable (F) | Collector receipt 1 · Stored copies Unknown · Minutes to search Unknown |
| Recovered receipt (G) | Collector receipt 1 · Stored copies 1 · Minutes to search 3 |
| Routine test (H) | Collector receipt 1 · Stored copies 1 · Minutes to search 2 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Collector receipt | Pass 7 · Investigate 1 · Unresolved 0 | A, B, E, F |
| Any search hit | Pass 5 · Investigate 2 · Unresolved 1 | A, E |
| Reconcile each ID | Pass 3 · Investigate 4 · Unresolved 1 | None |

Combine duplicate retry A and missing write B. The source has two IDs and search returns two rows, but only one distinct ID. Both reached the collector, so start with write acknowledgments and retry handling.

The late arrival (E) is searchable but misses the five-minute response window. An unavailable search (F) cannot support a count of zero. Recovery (G) assumes the original first-hit time can be established.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Does the collector have the source ID??"}
  A -->|Yes| B["Check copies and first search time"]
  A -->|No| C["Trace the source to the collector"]
```

Start with the source list. At each stage separate missing IDs from repeated ones. Replay only the missing set first and recount both duplicates and late arrivals.

If the source fails to log an event, this reconciliation cannot find it. Trace back from an independent business ledger. Timing inputs here are synthetic.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-5, AU-12, AU-8](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
