---
title: "When should you correlate events instead of using one alert?"
description: "Separate a confirmed violation from a sequence that needs two records."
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
  label: "04. When should you correlate events instead of using one alert?"
  order: 4
related:
  - security-detection/01-what-to-detect
  - security-detection/02-path-length
tags: [alerts, ingest]
measuredVersions: []
lastReviewed: '2026-12-28'
---

One transfer was clearly unauthorized, but there is no record of a prior permission change. Another followed a change and its approval is unclear. Which investigation depends on linking the two events?

[Try the cases](#decision-08) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 9 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/plan.json).

## Conditions for the exercise

<section id="decision-08" data-reasons="{&quot;A&quot;:&quot;The violation alone warrants investigation.&quot;,&quot;B&quot;:&quot;The same job sent at exactly ten minutes, inside the window.&quot;,&quot;C&quot;:&quot;Eleven minutes exceeds this window. Review the delay separately.&quot;,&quot;D&quot;:&quot;The records belong to different jobs.&quot;,&quot;E&quot;:&quot;The grant changed after delivery.&quot;,&quot;F&quot;:&quot;Recover the job ID to join the events.&quot;,&quot;G&quot;:&quot;The restored key links a send five minutes later.&quot;,&quot;H&quot;:&quot;Investigate the confirmed violation even while other logs lag.&quot;,&quot;I&quot;:&quot;The send followed the change in the same minute.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;?&quot;, &quot;1&quot;], &quot;I&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Confirmed events only&quot;, &quot;Sequences only&quot;, &quot;Either signal&quot;]" data-outcomes="[&quot;Investigate&quot;, &quot;Keep off queue&quot;, &quot;Unresolved&quot;]" data-start="1">

**Does a single event establish a violation?**

Investigate a confirmed violation immediately. Otherwise check whether the same job sent data 0 to 10 minutes after a permission change. Both endpoints count. A negative gap means the send came first. In the same-minute case (I), the change came first by assumption. Minute timestamps alone cannot establish that order.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Confirmed transfer (A) | Confirmed violation yes · Same job no · Gap in minutes unknown |
| Retry at the boundary (B) | Confirmed violation no · Same job yes · Gap in minutes 10 |
| Late transfer (C) | Confirmed violation no · Same job yes · Gap in minutes 11 |
| Other job (D) | Confirmed violation no · Same job no · Gap in minutes 2 |
| Change after send (E) | Confirmed violation no · Same job yes · Gap in minutes -1 |
| Missing job key (F) | Confirmed violation no · Same job unknown · Gap in minutes 5 |
| Key recovered (G) | Confirmed violation no · Same job yes · Gap in minutes 5 |
| Violation during log lag (H) | Confirmed violation yes · Same job unknown · Gap in minutes unknown |
| Ordered within a minute (I) | Confirmed violation no · Same job yes · Gap in minutes 0 |

</details>

</section>

<span id="what-changed"></span>

## Timing and order of the grant and transfer

Of the nine transfers, B and C differ only by one minute in the gap between the permission change and the send.

| Rule | Decisions (9 cases) | Differs from policy |
| --- | --- | --- |
| Confirmed events only | Investigate 2 · Keep off queue 7 · Unresolved 0 | B, F, G, I |
| Sequences only | Investigate 3 · Keep off queue 4 · Unresolved 2 | A, H |
| Either signal | Investigate 5 · Keep off queue 3 · Unresolved 1 | None |

The retry (B) lands at exactly ten minutes. The late transfer (C) takes eleven. Transfer D takes two but belongs to a different job. An absolute difference would also link the change after the send (E).

A sequence alone drops the confirmed transfer (A) and defers the violation with delayed logs (H). The missing key (F) is different. Without a direct signal, the match depends on recovering the key (G).

## Applying the decision

<aside id="key-takeaway" data-next="Check the transfer for direct evidence first. To link a change, verify the job ID and event order." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Keep records separate until something beyond timing links them to the same operation.**

A change and a transfer two minutes apart had different job IDs. Treat them separately. If the transfer record alone establishes a violation, start the investigation without waiting for the change log.

Test direct evidence and correlated signals separately. For a sequence, verify the job ID and event order, then choose a time window using delays observed in that workflow.

When a record arrives late, update the existing case only if the job ID and event sequence match. Counting the transfer twice inflates the workload.

</aside>

```mermaid
flowchart TD
  A{"Does one event establish a violation?"} -->|Yes| A1["Investigate without waiting for more events"]
  A -->|Not established| D
  D{"Was the same job sent 0–10 min after the access change?"} -->|Yes| D1["Investigate the sequence"]
  D -->|No| D2["Exclude from this queue"]
  D -->|Unknown| D3["Recover job ID and timestamps"]
```

Record confirmed violations separately from suspicious sequences. If both fire on a job, combine the investigation and keep both source events.

The same-minute pair (I) assumes a sequence number establishes order. Defer when clocks disagree or order is missing. Retest the illustrative ten-minute window against delays in routine work.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/run2/observations.csv)

Checked December 19, 2026. AU-6 and SI-4 cover audit review and monitoring. AU-8 covers timestamps. We chose a window of 0 through 10 minutes after the grant change for events from the same job.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-6, AU-8, SI-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
