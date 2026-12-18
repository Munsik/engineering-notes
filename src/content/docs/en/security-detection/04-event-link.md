---
title: "When should you correlate events instead of using one alert?"
description: "Separate a confirmed violation from a sequence that needs two records."
translatedFrom: ef89dcfed699dfb8b164178faf425e48b0d481d9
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
  label: "04. When should you correlate events instead of using one alert?"
  order: 4
related:
  - security-detection/01-what-to-detect
  - security-detection/02-path-length
---

An unapproved send disappears from the alert queue because a preceding read is missing. In another case a role changed just before a transfer. When should one record suffice, and when should two be linked?

[Try the cases](#decision-08) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/plan.json)

## Conditions for the exercise

<section id="decision-08" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;?&quot;, &quot;1&quot;], &quot;I&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Confirmed events only&quot;, &quot;Sequences only&quot;, &quot;Either signal&quot;]" data-outcomes="[&quot;Investigate&quot;, &quot;Keep off queue&quot;, &quot;Unresolved&quot;]" data-start="1">

**Does a single event establish a violation??**

Investigate a confirmed violation immediately. Also investigate a send zero to ten minutes inclusive after a role change on the same job. Subtract change time from send time. A negative gap reverses the order. A verified absence of candidates counts as no match.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Confirmed transfer (A) | Confirmed violation 1 · Same job 0 · Gap in minutes Unknown |
| Retry at the boundary (B) | Confirmed violation 0 · Same job 1 · Gap in minutes 10 |
| Late transfer (C) | Confirmed violation 0 · Same job 1 · Gap in minutes 11 |
| Other job (D) | Confirmed violation 0 · Same job 0 · Gap in minutes 2 |
| Change after send (E) | Confirmed violation 0 · Same job 1 · Gap in minutes -1 |
| Missing job key (F) | Confirmed violation 0 · Same job Unknown · Gap in minutes 5 |
| Key recovered (G) | Confirmed violation 0 · Same job 1 · Gap in minutes 5 |
| Violation during log lag (H) | Confirmed violation 1 · Same job Unknown · Gap in minutes Unknown |
| Ordered within a minute (I) | Confirmed violation 0 · Same job 1 · Gap in minutes 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 9 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (9 cases) | Differs from policy |
| --- | --- | --- |
| Confirmed events only | Investigate 2 · Keep off queue 7 · Unresolved 0 | B, F, G, I |
| Sequences only | Investigate 3 · Keep off queue 4 · Unresolved 2 | A, H |
| Either signal | Investigate 5 · Keep off queue 3 · Unresolved 1 | None |

The retry (B) lands at exactly ten minutes. The late transfer (C) takes eleven. Transfer D takes two but belongs to a different job. An absolute difference would also link the change after the send (E).

A sequence alone drops the confirmed transfer (A) and defers the violation with delayed logs (H). The missing key (F) is different. Without a direct signal, the match depends on recovering the key (G).

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Does a single event establish a violation??"}
  A -->|Yes| B["Investigate direct evidence"]
  A -->|No| C["Otherwise match job and order"]
```

Record confirmed violations separately from suspicious sequences. If both fire on a job, combine the investigation and keep both source events.

The same-minute pair (I) assumes a sequence number establishes order. Defer when clocks disagree or order is missing. Retest the illustrative ten-minute window against delays in routine work.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-6, AU-8, SI-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
