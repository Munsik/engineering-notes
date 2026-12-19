---
title: "Do more ATT&CK mappings mean broader detection coverage?"
description: "Separate technique labels from tested behaviors that produced delivered alerts."
translatedFrom: 037f4b9b70915cce7d22a78a54418672bd409b20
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
---

Two rules label the same behavior with different techniques. A third has no label but sends the right alert to the analyst. Which behavior still needs a test?

[Try the cases](#decision-16) · [Key takeaway](#key-takeaway) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/plan.json)

## Conditions for the exercise

<section id="decision-16" data-reasons="{&quot;A&quot;:&quot;The rule matched and the team received the alert.&quot;,&quot;B&quot;:&quot;Three technique labels did not produce a rule match in the test.&quot;,&quot;C&quot;:&quot;The test alert arrived even without a technique label.&quot;,&quot;D&quot;:&quot;Run the test before drawing a conclusion.&quot;,&quot;E&quot;:&quot;The rule matched but the alert never arrived.&quot;,&quot;F&quot;:&quot;Recover the receipt for the retry.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;]}" data-methods="[&quot;Any label&quot;, &quot;Rule hit&quot;, &quot;Console receipt&quot;]" data-outcomes="[&quot;Verified&quot;, &quot;Failed&quot;, &quot;Unresolved&quot;]" data-start="1">

**Was the behavior tested?**

An ATT&CK mapping links a rule to a technique. For each of six defensive tests, check that the test ran, the rule responded correctly and the alert reached the team. No attack technique was executed or product performance measured.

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

## What changed

Each rule ran on the same 6 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (6 cases) | Differs from policy |
| --- | --- | --- |
| Any label | Verified 5 · Failed 1 · Unresolved 0 | B, C, D, E, F |
| Rule hit | Verified 4 · Failed 1 · Unresolved 1 | E, F |
| Console receipt | Verified 2 · Failed 2 · Unresolved 2 | None |

There are eight labels across six behaviors. Five behaviors have at least one label. Only the grant change (A) and post-revocation use (C) have confirmed console receipts. The latter has no label.

The rule missed transfer B. Delivery failed after a hit in E. Restore D was never tested and retry F lacks a receipt. Neither unknown should be silently counted as a miss.

## Applying the decision

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Give confirmed alert delivery its own place on the coverage dashboard.**

The exercise had 8 ATT&CK mappings. Only 2 of 6 tested behaviors produced a confirmed alert at the SOC, including one unmapped behavior.

Attach an alert ID to each successful test. Check detection logic if no alert was generated and the delivery path if it never arrived. If only the mapping is missing, update the documentation.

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

Detection engineers record inputs and expected hits per behavior. Analysts supply console IDs. Retest working routes after repairing delivery.

For documentation, begin with the unlabeled behavior (C). For alert delivery, repair missed hits and failed delivery first. These six cases do not represent the ATT&CK universe.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, SI-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [MITRE ATT&CK](https://attack.mitre.org/resources/pre-introduction/) · How should I not use ATT&CK?
