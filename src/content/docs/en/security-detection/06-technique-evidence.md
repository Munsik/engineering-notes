---
title: "Do more ATT&CK mappings mean broader detection coverage?"
description: "Separate technique labels from tested behaviors that produced delivered alerts."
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
  label: "06. Do more ATT&CK mappings mean broader detection coverage?"
  order: 6
related:
  - security-detection/04-event-link
  - security-detection/05-alert-exceptions
---

Two rules label the same behavior with different techniques. A third has no label but sends the right alert to the analyst. Which behavior still needs a test?

[Try the cases](#decision-16) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/plan.json)

## Conditions for the exercise

<section id="decision-16" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;]}" data-methods="[&quot;Any label&quot;, &quot;Rule hit&quot;, &quot;Console receipt&quot;]" data-outcomes="[&quot;Verified&quot;, &quot;Failed&quot;, &quot;Unresolved&quot;]" data-start="1">

**Was the behavior tested??**

The denominator is six distinct defensive tests. Require execution evidence, a correct rule decision and receipt at the console. Mappings count technique labels. No adversary technique was executed and no product was scored.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Grant change (A) | Mappings 2 · Test run 1 · Rule hit 1 · Delivered 1 |
| Unapproved transfer (B) | Mappings 3 · Test run 1 · Rule hit 0 · Delivered 0 |
| Use after revocation (C) | Mappings 0 · Test run 1 · Rule hit 1 · Delivered 1 |
| Restore test pending (D) | Mappings 1 · Test run 0 · Rule hit Unknown · Delivered Unknown |
| Delivery failure (E) | Mappings 1 · Test run 1 · Rule hit 1 · Delivered 0 |
| Retry receipt missing (F) | Mappings 1 · Test run 1 · Rule hit 1 · Delivered Unknown |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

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

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Was the behavior tested??"}
  A -->|Yes| B["Join the hit to its receipt"]
  A -->|No| C["Record an untested behavior"]
```

Detection engineers record inputs and expected hits per behavior. Analysts supply console IDs. Retest working routes after repairing delivery.

For documentation, begin with the unlabeled behavior (C). For alert delivery, repair missed hits and failed delivery first. These six cases do not represent the ATT&CK universe.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, SI-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [MITRE ATT&CK](https://attack.mitre.org/resources/pre-introduction/) · How should I not use ATT&CK?
