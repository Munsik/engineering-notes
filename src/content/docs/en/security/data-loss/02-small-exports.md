---
title: "Is watching for large downloads enough?"
description: "When small transfers recur, count distinct record IDs per recipient over the day. Repeated copies can inflate the apparent volume."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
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
  label: "02. Is watching for large downloads enough?"
  order: 2
related:
  - security/data-loss/01-read-vs-send
  - security-detection/05-alert-exceptions
tags: [protection, alerts]
measuredVersions: []
lastReviewed: '2026-12-28'
---

An auditor gets 500 records in one download. A personal folder gets four deliveries of 30. Would your priority change if they were four copies of the same 30?

[Try the cases](#decision-11) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/11-small-exports/plan.json).

## Conditions for the exercise

<section id="decision-11" data-reasons="{&quot;A&quot;:&quot;All 500 records were within scope.&quot;,&quot;B&quot;:&quot;The transfer included 120 distinct out-of-scope records.&quot;,&quot;C&quot;:&quot;Four deliveries repeated the same 30 records. Still review the violation.&quot;,&quot;D&quot;:&quot;Exactly 100 distinct records meet the threshold.&quot;,&quot;E&quot;:&quot;Missing IDs prevent deduplication.&quot;,&quot;F&quot;:&quot;Deduplication leaves 80 records. Continue routine review.&quot;,&quot;G&quot;:&quot;One transfer contained 120 distinct out-of-scope records.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Single transfer ≥100&quot;, &quot;Daily total ≥100&quot;, &quot;Out of scope and distinct ≥100&quot;]" data-outcomes="[&quot;Priority&quot;, &quot;Routine review&quot;, &quot;Unresolved&quot;]" data-start="0">

**Can you count distinct records per recipient?**

Group deliveries by day, user and recipient. Sending the same 30 records four times gives 120 deliveries but only 30 distinct records. Prioritize transfers of at least 100 distinct records outside approval. Review smaller violations separately.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Approved audit (A) | Largest batch 500 · Total 500 · Distinct 500 · In scope yes |
| Four different batches (B) | Largest batch 30 · Total 120 · Distinct 120 · In scope no |
| Same batch retried (C) | Largest batch 30 · Total 120 · Distinct 30 · In scope no |
| Exact threshold (D) | Largest batch 60 · Total 100 · Distinct 100 · In scope no |
| Missing identifiers (E) | Largest batch 20 · Total 120 · Distinct unknown · In scope no |
| Recount after recovery (F) | Largest batch 20 · Total 120 · Distinct 80 · In scope no |
| Single export (G) | Largest batch 120 · Total 120 · Distinct 120 · In scope no |

</details>

</section>

<span id="what-changed"></span>

## Records transferred and distinct records exposed

Each of the seven groups covers one sender, recipient and day. We supplied counts deduplicated by record ID. This exercise does not run deduplication on the original records.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Single transfer ≥100 | Priority 2 · Routine review 5 · Unresolved 0 | A, B, D, E |
| Daily total ≥100 | Priority 7 · Routine review 0 · Unresolved 0 | A, C, E, F |
| Out of scope and distinct ≥100 | Priority 3 · Routine review 3 · Unresolved 1 | None |

Four batches (B) and repeated copies (C) have the same peak and total. A total-only rule escalates all seven groups, including the authorized audit (A). The retry represents just 30 distinct records.

A total of 120 without record IDs (E) leaves overlap unknown. Recovery (F) yields 80 distinct records. The exact boundary of 100 (D) qualifies under this rule.

## Applying the decision

<aside id="key-takeaway" data-next="For each sender, recipient and day, count each record ID and version once." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**For repeated small transfers, count distinct records delivered to each recipient.**

Four batches of 30 exposed 120 distinct records in one case and just 30 in another. If record IDs are missing, recover them before estimating overlap.

Deduplicate by record ID and version for each sender, recipient and day. If a single sensitive record could cause serious harm, investigate even below the volume threshold.

Use distinct records to estimate exposure. Preserve the delivery count for the separate question of repeated attempts.

</aside>

```mermaid
flowchart TD
  A{"Were the day's transfers for this sender and recipient outside scope?"} -->|Yes| D
  A -->|No| A2["Routine review"]
  A -->|Unknown| A3["Recover the approved scope"]
  D{"At least 100 distinct records?"} -->|Yes| D1["Investigate first"]
  D -->|No| D2["Review smaller violations separately"]
  D -->|Unknown| D3["Recover IDs and deduplicate"]
```

Group retries by recipient and record ID, adding version when records can change. Ask the destination what remains stored and whether removal is possible.

Escalate a single high-impact record separately. Midnight and multiple recipients can split the group. Test transfers straddling a date boundary before rollout.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/11-small-exports/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/11-small-exports/run2/observations.csv)

Checked December 19, 2026. SI-4 and AU-6.3 address monitoring and correlation across records. The one-day grouping by sender and recipient and the threshold of 100 distinct records are choices for this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4, AU-6.3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
