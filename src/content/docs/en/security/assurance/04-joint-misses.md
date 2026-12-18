---
title: "Do two security systems detecting the same threat make you safer?"
description: "Separate duplicate hits, cases added by the second detector and joint misses."
translatedFrom: fa42fc3e948d5e4ac0151671fd02c1d8bdef7413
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
  label: "04. Do two security systems detecting the same threat make you safer?"
  order: 4
related:
  - security-detection/05-alert-exceptions
  - security/assurance/03-denominator
---

Two systems each flag four test incidents. Analysts propose acting only when both agree. What happens to cases visible to just one detector?

[Try the cases](#decision-28) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/plan.json)

## Conditions for the exercise

<section id="decision-28" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;First system&quot;, &quot;Either system&quot;, &quot;Both systems&quot;]" data-outcomes="[&quot;Alert&quot;, &quot;Suppress&quot;, &quot;Unresolved&quot;]" data-start="3">

**Do the alerts refer to the same incident??**

An independent fixture lists six violations and two normal cases. Each column records an alert by incident ID with retries collapsed. When evidence is missing from one system, ask whether the other can settle the result.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Shared hit (A) | First alert 1 · Second alert 1 · Shared source 1 |
| Merged retries (B) | First alert 1 · Second alert 1 · Shared source 1 |
| First only (C) | First alert 1 · Second alert 0 · Shared source 0 |
| Second only (D) | First alert 0 · Second alert 1 · Shared source 0 |
| Shared outage (E) | First alert 0 · Second alert 0 · Shared source 1 |
| Miss after recovery (F) | First alert 0 · Second alert 0 · Shared source 0 |
| Valid bulk read (G) | First alert 1 · Second alert 0 · Shared source 0 |
| Approved change (H) | First alert 0 · Second alert 1 · Shared source 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| First system | Alert 4 · Suppress 4 · Unresolved 0 | D, E, F, G |
| Either system | Alert 6 · Suppress 2 · Unresolved 0 | E, F, G, H |
| Both systems | Alert 2 · Suppress 6 · Unresolved 0 | C, D, E, F |

Each system reports four alerts, three true and one false. Taking the union raises detected violations from three of six to four of six. It also raises false alarms from one to two.

Requiring agreement eliminates these false alarms but keeps only two violations. Neither system flags the outage (E) or the post-recovery miss (F). Sharing a source alone cannot establish a common cause.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Do the alerts refer to the same incident??"}
  A -->|Yes| B["Keep both records and combine the case"]
  A -->|No| C["Reconcile unique hits and misses"]
```

Start with incidents present only in the reference ledger. Check ingestion, matching and delivery separately. Replay the unique detections after recovery.

A costly automatic block may require two signals while a single signal still triggers review. Eight labeled inputs cannot demonstrate statistical independence.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
