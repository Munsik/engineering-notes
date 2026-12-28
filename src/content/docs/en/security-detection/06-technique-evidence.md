---
title: "Do more ATT&CK mappings mean broader detection coverage?"
description: "Report technique mappings, test runs, rule matches and confirmed alert delivery separately."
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
  label: "06. Do more ATT&CK mappings mean broader detection coverage?"
  order: 6
related:
  - security-detection/04-event-link
  - security-detection/05-alert-exceptions
tags: [alerts, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

Your team is preparing a detection report. One behavior has several technique labels and another has none. What evidence tells you whether an alert actually reached an analyst?

[Try the cases](#decision-16) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 6 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/plan.json).

## Conditions for the exercise

<section id="decision-16" data-reasons="{&quot;A&quot;:&quot;The rule matched and the team received the alert.&quot;,&quot;B&quot;:&quot;The test had three technique labels, but the rule did not match.&quot;,&quot;C&quot;:&quot;The test alert arrived even without a technique label.&quot;,&quot;D&quot;:&quot;Run the test before drawing a conclusion.&quot;,&quot;E&quot;:&quot;The rule matched but the alert never arrived.&quot;,&quot;F&quot;:&quot;Recover the receipt for the retry.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;]}" data-methods="[&quot;Any label&quot;, &quot;Rule hit&quot;, &quot;Console receipt&quot;]" data-outcomes="[&quot;Verified&quot;, &quot;Failed&quot;, &quot;Unresolved&quot;]" data-start="1">

**Was the behavior tested?**

An ATT&CK mapping links a rule to a technique. For each of six planned tests, check that the test ran, the rule responded correctly and the alert reached the team. No attack technique was executed or product performance measured.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Grant change (A) | Mappings 2 · Test run yes · Rule hit yes · Delivered yes |
| Unapproved transfer (B) | Mappings 3 · Test run yes · Rule hit no · Delivered no |
| Use after revocation (C) | Mappings 0 · Test run yes · Rule hit yes · Delivered yes |
| Restore test pending (D) | Mappings 1 · Test run no · Rule hit unknown · Delivered unknown |
| Delivery failure (E) | Mappings 1 · Test run yes · Rule hit yes · Delivered no |
| Retry receipt missing (F) | Mappings 1 · Test run yes · Rule hit yes · Delivered unknown |

</details>

</section>

<span id="what-changed"></span>

## Technique labels and alerts received by analysts

Of the six planned behaviors, the restore test (D) never ran and the retry (F) lacks a receipt. Neither establishes a delivery failure.

| Rule | Decisions (6 cases) | Differs from policy |
| --- | --- | --- |
| Any label | Verified 5 · Failed 1 · Unresolved 0 | B, C, D, E, F |
| Rule hit | Verified 4 · Failed 1 · Unresolved 1 | E, F |
| Console receipt | Verified 2 · Failed 2 · Unresolved 2 | None |

There are eight labels across six behaviors. Five behaviors have at least one label. Only the grant change (A) and post-revocation use (C) have confirmed console receipts. The latter has no label.

The rule missed transfer B. Delivery failed after a hit in E. Restore D was never tested and retry F lacks a receipt. Neither unknown should be silently counted as a miss.

## Applying the decision

<aside id="key-takeaway" data-next="For each test ID, identify the last verified step from execution through rule evaluation to alert delivery." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Report confirmed alert deliveries separately from the eight technique mappings.**

The exercise lists 8 mappings across 6 behaviors. It marks 5 tests as run and confirms alert delivery for 2 of those 5. One had no mapping.

Match rule results to delivery records by test ID. Fix and retest the missed rule match and the delivery failure separately. Schedule the test that never ran. Recover the missing receipt before classifying the retry.

Assign the unrun case to the test owner and the missing receipt to the delivery owner. Each needs different evidence before a retest.

</aside>

```mermaid
flowchart TD
  A{"Did the test run?"} -->|Yes| D
  A -->|No| A2["Record as untested and schedule it"]
  A -->|Unknown| A3["Recover execution evidence"]
  D{"Did the rule match and the alert reach the SOC?"} -->|Yes| D1["Confirm detection for this test"]
  D -->|No| D2["Locate the failed stage"]
  D -->|Unknown| D3["Recover alert delivery records"]
```

Include the previously successful grant change (A) in the retest to check that the delivery fix preserved existing alerts.

For documentation, begin with the unlabeled behavior (C). For alert delivery, repair missed hits and failed delivery first. These six cases do not represent the ATT&CK universe.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/run2/observations.csv)

Checked December 19, 2026. CA-2 and SI-4 cover assessment and monitoring. Here we require evidence of execution, a rule match and delivery to the operations team. A technique mapping alone establishes none of those outcomes.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, SI-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [MITRE ATT&CK](https://attack.mitre.org/resources/pre-introduction/) · How should I not use ATT&CK?
