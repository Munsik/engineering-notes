---
title: "Can you trust a 95% detection rate?"
description: "The reported 95% covers 19 detections in 20 resolved tests. Include five unresolved tests to bound the detection rate across all 25."
translatedFrom: 86c30abf1f3fbf16fd112accf0d1aa8cc1a8c395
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
  label: "03. Can you trust a 95% detection rate?"
  order: 3
related:
  - security-detection/05-alert-exceptions
  - security-detection/06-technique-evidence
---

A drill report claims 95% detection. Alerts arrived for 19 of 20 reviewed violations. Five more violation tests ran, but their alert delivery records are unavailable. What would you report?

[Try the cases](#decision-17) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 5 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/plan.json).

## Conditions for the exercise

<section id="decision-17" data-reasons="{&quot;A&quot;:&quot;All 18 violation tests have confirmed alerts.&quot;,&quot;B&quot;:&quot;Three alerts trace back to one test. Count one detection.&quot;,&quot;C&quot;:&quot;One violation test produced no alert. Count one miss.&quot;,&quot;D&quot;:&quot;Recover receipts for five violation tests. All five belong in the denominator.&quot;,&quot;E&quot;:&quot;Exclude the ten normal tests from recall. Their single alert is a false positive.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;?&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Any alert&quot;, &quot;Distinct cases&quot;]" data-outcomes="[&quot;Proven&quot;, &quot;Missed or excluded&quot;, &quot;Unresolved&quot;]" data-start="4">

**Is every violation outcome known?**

Each row groups tests with the same outcome. Five groups cover 25 violations and 10 normal tests. For recall, count each violation with a confirmed alert once, even if retries produced multiple alerts.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Routine violations (A) | Tests 18 · Violation tests · Alerts 18 · Confirmed 18 |
| Duplicate retries (B) | Tests 1 · Violation tests · Alerts 3 · Confirmed 1 |
| Confirmed miss (C) | Tests 1 · Violation tests · Alerts 0 · Confirmed 0 |
| Awaiting recovery (D) | Tests 5 · Violation tests · Alerts unknown · Confirmed unknown |
| Normal controls (E) | Tests 10 · Normal controls · Alerts 1 · Confirmed 0 |

</details>

</section>

<span id="what-changed"></span>

## Alert counts and distinct tests detected

The table counts five groups. Both the 18 routine violations (A) and the single violation with three alerts (B) count as one group each.

| Rule | Decisions (5 groups) | Differs from policy |
| --- | --- | --- |
| Any alert | Proven 3 · Missed or excluded 1 · Unresolved 1 | E |
| Distinct cases | Proven 2 · Missed or excluded 2 · Unresolved 1 | None |

C is one missed violation. E contains ten normal tests excluded from recall. Its single alert is a false positive.

The 18 routine cases (A) and one retry case (B) generated 21 alerts. Deduplication leaves 19 detected tests. Adding the confirmed miss (C) gives 19 out of 20 reviewed violations, or 95%.

Including the five pending violation tests (D) brings the denominator to 25. Five misses give 19/25 or 76%. Five hits give 24/25 or 96%. These are missing-outcome bounds. They do not quantify sampling uncertainty.

## Applying the decision

<aside id="key-takeaway" data-next="Deduplicate alerts by test ID. Count verified runs with unavailable delivery records separately." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Report unresolved tests alongside the detection rate.**

The 95% figure counts 19 alerts after deduplication across 20 violation tests with known outcomes. Across the 25 violation tests, the breakdown is 19 detected, 1 missed and 5 unresolved.

Show all three counts. Match execution records to alerts for the 5 outstanding cases. If execution itself is uncertain, verify the denominator first.

For each recovered receipt, move one case out of the unknown group and into its observed outcome. The denominator stays at 25 for tests already run.

</aside>

```mermaid
flowchart TD
  A{"Did all 25 violation tests run?"} -->|Yes| D
  A -->|No| A2["Recount only executed violation tests"]
  A -->|Unknown| A3["Recover test execution records first"]
  D{"Are all 25 alert outcomes known?"} -->|Yes| D1["Divide distinct detections by 25"]
  D -->|No| D2["Report bounds including unknowns, here 76–96%"]
```

Join execution and alert IDs by trial. Report the single alert among normal controls (E) separately as a false positive. Resolve each unknown and recompute both counts.

If execution itself is uncertain, even the 25-case bounds are conditional. Recover execution evidence first. Repeating easy tests cannot establish operational recall.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/run2/observations.csv)

Checked December 19, 2026. CA-2 and CA-7 cover assessment and continuous monitoring. Our denominator is 25 executed violation tests. The bounds reflect uncertainty about delivery for tests with missing receipts.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, CA-7](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
