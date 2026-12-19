---
title: "Do two security systems detecting the same threat make you safer?"
description: "Separate duplicate hits, cases added by the second detector and joint misses."
translatedFrom: 13d0e0f7d40b54d421a7b9a019c5ee850cf0211c
head:
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/recheck.mjs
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

[Try the cases](#decision-28) · [Follow-up exercise](#recheck-28) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/plan.json)

## Conditions for the exercise

<section id="decision-28" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;First system&quot;, &quot;Either system&quot;, &quot;Both systems&quot;]" data-outcomes="[&quot;Alert&quot;, &quot;Suppress&quot;, &quot;Unresolved&quot;]" data-start="3">

**Do the alerts refer to the same incident?**

An independent fixture lists six violations and two normal cases. Each column records an alert by incident ID with retries collapsed. Both streams are complete here. The follow-up tests missing telemetry.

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

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column lists false alarms and misses against the separate case labels.

| Rule | Decisions (8 cases) | False positives and misses |
| --- | --- | --- |
| First system | Alert 4 · Suppress 4 · Unresolved 0 | D, E, F, G |
| Either system | Alert 6 · Suppress 2 · Unresolved 0 | E, F, G, H |
| Both systems | Alert 2 · Suppress 6 · Unresolved 0 | C, D, E, F |

Each system reports four alerts, three true and one false. Taking the union raises detected violations from three of six to four of six. It also raises false alarms from one to two.

Requiring agreement eliminates these false alarms but keeps only two violations. Neither system flags the outage (E) or the post-recovery miss (F). Sharing a source alone cannot establish a common cause.

## Follow-up exercise · No alert or no evidence?

<section id="recheck-28" data-recheck="{&quot;methods&quot;:[&quot;Both required&quot;,&quot;Either sufficient&quot;],&quot;outcomes&quot;:[&quot;Alert&quot;,&quot;No alert&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Test label&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Both alert&quot;,&quot;inputs&quot;:&quot;First alert 1 · Second alert 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known zero settles AND. A known one settles OR. Leave any remaining uncertainty unresolved.&quot;,&quot;reference&quot;:&quot;Violation&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;First only&quot;,&quot;inputs&quot;:&quot;First alert 1 · Second alert 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known zero settles AND. A known one settles OR. Leave any remaining uncertainty unresolved.&quot;,&quot;reference&quot;:&quot;Violation&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Second only&quot;,&quot;inputs&quot;:&quot;First alert 0 · Second alert 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known zero settles AND. A known one settles OR. Leave any remaining uncertainty unresolved.&quot;,&quot;reference&quot;:&quot;Violation&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Neither alerts&quot;,&quot;inputs&quot;:&quot;First alert 0 · Second alert 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;A known zero settles AND. A known one settles OR. Leave any remaining uncertainty unresolved.&quot;,&quot;reference&quot;:&quot;Normal&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;First alert and gap&quot;,&quot;inputs&quot;:&quot;First alert 1 · Second alert ?&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known zero settles AND. A known one settles OR. Leave any remaining uncertainty unresolved.&quot;,&quot;reference&quot;:&quot;Violation&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;First quiet and gap&quot;,&quot;inputs&quot;:&quot;First alert 0 · Second alert ?&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;A known zero settles AND. A known one settles OR. Leave any remaining uncertainty unresolved.&quot;,&quot;reference&quot;:&quot;Normal&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Gap and second alert&quot;,&quot;inputs&quot;:&quot;First alert ? · Second alert 1&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known zero settles AND. A known one settles OR. Leave any remaining uncertainty unresolved.&quot;,&quot;reference&quot;:&quot;Normal&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;Gap and second quiet&quot;,&quot;inputs&quot;:&quot;First alert ? · Second alert 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;A known zero settles AND. A known one settles OR. Leave any remaining uncertainty unresolved.&quot;,&quot;reference&quot;:&quot;Violation&quot;},&quot;I&quot;:{&quot;name&quot;:&quot;Both unknown&quot;,&quot;inputs&quot;:&quot;First alert ? · Second alert ?&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;A known zero settles AND. A known one settles OR. Leave any remaining uncertainty unresolved.&quot;,&quot;reference&quot;:&quot;Normal&quot;}},&quot;start&quot;:&quot;B&quot;}">

A 1 records an alert. A 0 is a verified non-hit. Unknown means telemetry is missing. Compare requiring both alerts with accepting either alert.

This separate set has 9 cases. IDs restart at A. For flags, 1 means yes, 0 means no and ? means unknown.

**Both required → Either sufficient**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Both alert | First alert 1 · Second alert 1 | Alert → Alert |
| B · First only | First alert 1 · Second alert 0 | No alert → Alert |
| C · Second only | First alert 0 · Second alert 1 | No alert → Alert |
| D · Neither alerts | First alert 0 · Second alert 0 | No alert → No alert |
| E · First alert and gap | First alert 1 · Second alert ? | Unresolved → Alert |
| F · First quiet and gap | First alert 0 · Second alert ? | No alert → Unresolved |
| G · Gap and second alert | First alert ? · Second alert 1 | Unresolved → Alert |
| H · Gap and second quiet | First alert ? · Second alert 0 | No alert → Unresolved |
| I · Both unknown | First alert ? · Second alert ? | Unresolved → Unresolved |

</details>

</section>

Across nine combinations, requiring both yields one alert, five non-hits and three unresolved decisions. Accepting either yields five, one and three. One alert settles E under the second rule. F still needs the missing record.

In the first exercise, weigh the added detection D against the extra false alarm H. These nine combinations test missing evidence. Assign recovery of missing telemetry separately from alert review.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Do the alerts refer to the same incident?"}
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

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/run2.json)
