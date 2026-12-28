---
title: "Does cutting false alarms make a rule better?"
description: "Exempting an entire account can hide violations. Narrow the exception to an approved job and recipient, then recount the missed cases."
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
  label: "05. Does cutting false alarms make a rule better?"
  order: 5
related:
  - security-detection/01-what-to-detect
  - security-detection/04-event-link
tags: [alerts, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

Overnight settlement alerts are piling up. The on-call team wants to exempt the account. Should the exception also cover a file sent to an unfamiliar destination?

[Try the cases](#decision-10) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 10 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/plan.json).

## Conditions for the exercise

<section id="decision-10" data-reasons="{&quot;A&quot;:&quot;The scheduled job and destination were both approved.&quot;,&quot;B&quot;:&quot;The approved job does not cover the new destination.&quot;,&quot;C&quot;:&quot;The retry used the approved job and destination.&quot;,&quot;D&quot;:&quot;The destination matches but the job was never approved.&quot;,&quot;E&quot;:&quot;An independent check confirmed routine maintenance.&quot;,&quot;F&quot;:&quot;The investigation confirmed an unauthorized transfer.&quot;,&quot;G&quot;:&quot;The repeat transfer also exceeded the approved scope.&quot;,&quot;H&quot;:&quot;The investigation confirmed an authorized recovery test.&quot;,&quot;I&quot;:&quot;There was no original alert. Changing suppression rules cannot recover this miss.&quot;,&quot;J&quot;:&quot;The approved closing job used the right destination and produced no alert.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;I&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;J&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Original alerts&quot;, &quot;Exclude night account&quot;, &quot;Exempt scoped jobs&quot;]" data-outcomes="[&quot;Alert&quot;, &quot;Suppress&quot;, &quot;Unresolved&quot;]" data-start="0">

**Do both job and destination match the exception?**

Each row is a reviewed transfer. Destination evidence supplied a separate violation label. Decide which transfers to flag. An exception requires both the approved night job and the approved destination. The rules never see the labels.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Scheduled close (A) | Original alert yes · Night account yes · Job approved yes · Destination match yes |
| Changed destination (B) | Original alert yes · Night account yes · Job approved yes · Destination match no |
| Approved retry (C) | Original alert yes · Night account yes · Job approved yes · Destination match yes |
| Unscheduled job (D) | Original alert yes · Night account yes · Job approved no · Destination match yes |
| Daytime check (E) | Original alert yes · Night account no · Job approved no · Destination match yes |
| Unauthorized send (F) | Original alert yes · Night account no · Job approved no · Destination match no |
| Improper resend (G) | Original alert yes · Night account no · Job approved no · Destination match no |
| Recovery drill (H) | Original alert yes · Night account no · Job approved yes · Destination match yes |
| Missing alert (I) | Original alert no · Night account no · Job approved no · Destination match no |
| Normal close (J) | Original alert no · Night account yes · Job approved yes · Destination match yes |

</details>

</section>

<span id="what-changed"></span>

## Violations hidden by the overnight exception

Separate recipient checks classified 5 of 10 transfers as violations and 5 as legitimate. The last column lists both misses and false alarms.

| Rule | Decisions (10 cases) | False positives and misses |
| --- | --- | --- |
| Original alerts | Alert 8 · Suppress 2 · Unresolved 0 | A, C, E, H, I |
| Exclude night account | Alert 4 · Suppress 6 · Unresolved 0 | B, D, E, H, I |
| Exempt scoped jobs | Alert 6 · Suppress 4 · Unresolved 0 | E, H, I |

Four of eight original alerts are violations. Exempting the night account leaves four alerts, only two of which flag violations. Precision, the share of alerts that were violations, stays at 50%. Recall, the share of the five violations flagged, falls from 80% to 40%.

A scoped exception removes the scheduled close (A) and approved retry (C). Four of the remaining six alerts are violations. It retains the destination change (B) and unscheduled job (D). All three rules miss the original gap (I).

**What if the approval record was wrong?** Keep the [alerts from both runs](https://github.com/Munsik/engineering-notes/blob/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/labels.py) fixed and suppose a recipient review reclassifies only A as a violation. The job-and-destination exception still suppresses A. Violations rise from five to six and missed violations from one to two. Reopen suppressed transfers for the affected period if an approval changes. This is a sensitivity check on synthetic labels.

## Applying the decision

<aside id="key-takeaway" data-next="Check suppressed transfers against the recipient investigation. Review transfers that never triggered an alert separately." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Suppress an overnight settlement alert only when both the job ID and destination match the approval.**

Exempting the whole account cut alerts from 8 to 4 and detections from 4 of 5 violations to 2 of 5. The narrower exception left 6 alerts and retained all 4 detections.

Review every alert the exception removes. Roll it back if it hides a violation, and sample transfers that never triggered an alert separately.

After withdrawing the exception, compare a routine settlement file with a test delivery to another recipient. Overnight alert volume alone cannot tell you which one returned.

</aside>

Transfer I never triggered an alert. That differs from a failed lookup of the alert history. Suppose the overnight job ID matches but the destination approval cannot be retrieved. Keep the alert while you check. This last example is outside the ten measured cases.

```mermaid
flowchart TD
  A{"Was there an alert to begin with?"} -->|Yes| D
  A -->|No| A2["Sample unalerted transfers for misses"]
  A -->|Unknown| A3["Recover the original alert record"]
  D{"Do the night account, approved job and destination all match?"} -->|Yes| D1["Suppress and sample for misses"]
  D -->|No| D2["Keep the original alert"]
  D -->|Unknown| D3["Verify approval before suppression"]
```

Compare alert IDs before and after the change. Review lost violations first, then sample silent transfers against receipts. Roll back an exception that creates a new miss.

A drop from eight alerts to six is not evidence of a 25% reduction in staff time. Measure handling time per investigation before making that claim.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/run2/observations.csv)

Checked December 19, 2026. SI-4.5 leaves alert conditions to the organization. We chose a night account, job and destination to test suppression. Transfers excluded from the alert queue can still be sampled for audit review under AU-6.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4.5, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
