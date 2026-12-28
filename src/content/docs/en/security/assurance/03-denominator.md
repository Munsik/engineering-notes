---
title: "Can you trust a 95% detection rate?"
description: "The reported 95% covers 19 detections in 20 resolved tests. Include five unresolved tests to bound the detection rate across all 25."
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
  label: "03. Detection rate denominator"
  order: 3
related:
  - security-detection/05-alert-exceptions
  - security-detection/06-technique-evidence
tags: [audit, alerts]
measuredVersions: []
lastReviewed: '2026-12-27'
---

A drill report claims 95% detection. Alerts arrived for 19 of 20 reviewed violations. Five more violation tests ran, but their alert delivery records are unavailable. What would you report?

[Try the cases](#decision-17) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · Compare the rules on 35 synthetic tests in five groups using the same [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/plan.json).

## Conditions for the exercise

<section id="decision-17" data-reasons="{&quot;A&quot;:&quot;All 18 violation tests have confirmed alerts.&quot;,&quot;B&quot;:&quot;Three alerts trace back to one test. Count one detection.&quot;,&quot;C&quot;:&quot;One violation test produced no alert. Count one miss.&quot;,&quot;D&quot;:&quot;Recover receipts for five violation tests. All five belong in the denominator.&quot;,&quot;E&quot;:&quot;Exclude the ten normal tests from recall. Their single alert is a false positive.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;?&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Any alert&quot;, &quot;Distinct cases&quot;]" data-outcomes="[&quot;Proven&quot;, &quot;Missed or excluded&quot;, &quot;Unresolved&quot;]" data-start="4">

**Can you tell whether an alert arrived for each violation test?**

The five groups cover 25 violation tests and 10 normal tests. Each row groups tests with the same outcome. The Alerts column includes retries. The Confirmed column counts distinct violation tests with a recorded alert. Predict how the selected rule will classify each group.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Batch tests (A) | Tests 18 · Violation tests · Alerts 18 · Confirmed 18 |
| Retry test (B) | Tests 1 · Violation tests · Alerts 3 · Confirmed 1 |
| Single test (C) | Tests 1 · Violation tests · Alerts 0 · Confirmed 0 |
| Delivery review (D) | Tests 5 · Violation tests · Alerts unknown · Confirmed unknown |
| Control tests (E) | Tests 10 · Normal controls · Alerts 1 · Confirmed 0 |

</details>

</section>

<span id="what-changed"></span>

## Alert counts and distinct tests detected

The table counts groups. Group A has 18 violation tests. Group B has one test with three alerts. Each group counts once.

| Rule | Decisions (5 groups) | Differs from policy |
| --- | --- | --- |
| Any alert | Proven 3 · Missed or excluded 1 · Unresolved 1 | E |
| Distinct cases | Proven 2 · Missed or excluded 2 · Unresolved 1 | None |

Only E changes between rules. The first rule treats its single alert as proof, but that alert came from one of ten normal tests and was a false positive. Exclude those ten tests from the detection rate. C is a violation test with no alert, so it counts as a miss.

The 21 alerts in A and B correspond to 19 distinct violation tests. Including C gives 19 detections in the 20 tests with known outcomes, or 95%.

All five tests in D ran, bringing the total to 25 violation tests. If none of the five triggered an alert that reached us, the rate is 19/25, or 76%. If all five did, it is 24/25, or 96%. These bounds cover the missing outcomes. They do not measure sampling uncertainty.

## Applying the decision

<aside id="key-takeaway" data-next="Deduplicate alerts by test ID. Count verified runs with unavailable delivery records separately." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Report the five unresolved tests separately. The 95% detection rate covers only the 20 violation tests with known outcomes.**

We ran 25 violation tests. We received alerts for 19 and confirmed that no alert arrived for one. For the remaining five, we have proof of execution but cannot verify alert delivery.

Match the execution log to the alert delivery records by test ID. Three alerts for one violation test count as one detected test.

Move each resolved test to the detected or missed count. Keep the denominator at 25 if all 25 tests ran. If you cannot verify which tests ran, defer reporting an overall rate until you recover the execution records.

</aside>

```mermaid
flowchart TD
  A{"Did all 25 violation tests run?"} -->|Yes| D
  A -->|No| A2["Recount only executed violation tests"]
  A -->|Unknown| A3["Recover test execution records first"]
  D{"Are all 25 alert outcomes known?"} -->|Yes| D1["Divide distinct detections by 25"]
  D -->|No| D2["Report bounds including unknowns, here 76–96%"]
```

Group D follows the branch for verified execution with missing delivery records. For example, if you confirm one more detection in D, the counts become 20 detected, one missed and four unresolved. The bounds then run from 20/25 to 24/25.

If the number of tests run is uncertain, the bounds based on 25 tests are conditional too. Even complete records cannot establish production detection rates if the drill repeated only easy cases.

## Experiment and sources

The exercise takes alert counts and deduplicated test counts as inputs. It does not test collection or deduplication of individual alerts. Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the tests and reference decisions.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/run2/observations.csv)

Checked December 19, 2026. CA-2 and CA-7 cover assessment and continuous monitoring. Our denominator is 25 executed violation tests. The bounds reflect uncertainty about delivery for tests with missing receipts.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, CA-7](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
