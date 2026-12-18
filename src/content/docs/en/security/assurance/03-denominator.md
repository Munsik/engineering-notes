---
title: "Can you trust a 95% detection rate?"
description: "Keep 19 detected cases fixed while accounting for unresolved tests and duplicate alerts."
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
  label: "03. Can you trust a 95% detection rate?"
  order: 3
related:
  - security-detection/05-alert-exceptions
  - security-detection/06-technique-evidence
---

A drill report claims 95% detection. Alerts arrived for 19 of 20 reviewed violations. Five further tests were designed as violations but their receipt records are unavailable. What would you report?

[Try the cases](#decision-17) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/plan.json)

## Conditions for the exercise

<section id="decision-17" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;?&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Any alert&quot;, &quot;Distinct cases&quot;]" data-outcomes="[&quot;Proven&quot;, &quot;Missed or excluded&quot;, &quot;Unresolved&quot;]" data-start="4">

**Is every violation outcome known??**

The 95% is hypothetical. Each row groups tests with identical outcomes. Require evidence of an alert for each violation test. Exclude normal controls from recall. Alerts include retries. Confirmed cases count distinct violations with receipts. Decisions below are per group.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Routine violations (A) | Tests 18 · Violation 1 · Alerts 18 · Confirmed 18 |
| Duplicate retries (B) | Tests 1 · Violation 1 · Alerts 3 · Confirmed 1 |
| Confirmed miss (C) | Tests 1 · Violation 1 · Alerts 0 · Confirmed 0 |
| Awaiting recovery (D) | Tests 5 · Violation 1 · Alerts Unknown · Confirmed Unknown |
| Normal controls (E) | Tests 10 · Violation 0 · Alerts 1 · Confirmed 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 5 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (5 cases) | Differs from policy |
| --- | --- | --- |
| Any alert | Proven 3 · Missed or excluded 1 · Unresolved 1 | E |
| Distinct cases | Proven 2 · Missed or excluded 2 · Unresolved 1 | None |

The 18 routine cases (A) and one retry case (B) generated 21 alerts. Deduplication leaves 19 detected tests. Adding the confirmed miss (C) gives 19 out of 20 reviewed violations, or 95%.

If all five pending cases (D) ran as violations, the denominator is 25. Five misses give 19/25 or 76%. Five hits give 24/25 or 96%. These are missing-outcome bounds. They do not quantify sampling uncertainty.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Is every violation outcome known??"}
  A -->|Yes| B["Report distinct test outcomes"]
  A -->|No| C["Show unknowns and bounds"]
```

Join execution and alert IDs by trial. Report the single alert among normal controls (E) separately as a false positive. Resolve each unknown and recompute both counts.

If execution itself is uncertain, even the 25-case bounds are conditional. Recover execution evidence first. Repeating easy tests cannot establish operational recall.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, CA-7](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
