---
title: "Do two security systems detecting the same threat make you safer?"
description: "Separate duplicate hits, cases added by the second detector and joint misses."
translatedFrom: 0484fa5a28e211443bfeef835eb7a6b6492b36a7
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

[Try the cases](#decision-28) · [Follow-up exercise](#recheck-28) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/plan.json).

## Conditions for the exercise

<section id="decision-28" data-reasons="{&quot;A&quot;:&quot;Both systems flagged the same violation.&quot;,&quot;B&quot;:&quot;Count repeated alerts for this incident once.&quot;,&quot;C&quot;:&quot;Only the first system detected this violation.&quot;,&quot;D&quot;:&quot;Only the second system detected this violation. Requiring the first would miss it.&quot;,&quot;E&quot;:&quot;Both systems missed the violation during the shared outage.&quot;,&quot;F&quot;:&quot;Both systems missed this violation after recovery.&quot;,&quot;G&quot;:&quot;Only the first system flagged this verified legitimate read.&quot;,&quot;H&quot;:&quot;Only the second system flagged this approved change.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;First system&quot;, &quot;Either system&quot;, &quot;Both systems&quot;]" data-outcomes="[&quot;Alert&quot;, &quot;Suppress&quot;, &quot;Unresolved&quot;]" data-start="3">

**Do the alerts refer to the same incident?**

The first exercise covers six violations and two legitimate events verified separately. Count repeat alerts from the same system for the same event once. Both logs are complete here. The follow-up introduces missing records.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Shared hit (A) | First alert yes · Second alert yes · Shared source yes |
| Merged retries (B) | First alert yes · Second alert yes · Shared source yes |
| First only (C) | First alert yes · Second alert no · Shared source no |
| Second only (D) | First alert no · Second alert yes · Shared source no |
| Shared outage (E) | First alert no · Second alert no · Shared source yes |
| Miss after recovery (F) | First alert no · Second alert no · Shared source no |
| Valid bulk read (G) | First alert yes · Second alert no · Shared source no |
| Approved change (H) | First alert no · Second alert yes · Shared source no |

</details>

</section>

<span id="what-changed"></span>

## Joint misses and single-system alerts

Both systems have complete alert histories for these eight incidents. The last column shows false alarms and misses against the separate incident review.

| Rule | Decisions (8 cases) | False positives and misses |
| --- | --- | --- |
| First system | Alert 4 · Suppress 4 · Unresolved 0 | D, E, F, G |
| Either system | Alert 6 · Suppress 2 · Unresolved 0 | E, F, G, H |
| Both systems | Alert 2 · Suppress 6 · Unresolved 0 | C, D, E, F |

Each system reports four alerts, three true and one false. Taking the union raises detected violations from three of six to four of six. It also raises false alarms from one to two.

Requiring agreement eliminates these false alarms but keeps only two violations. Neither system flags the outage (E) or the post-recovery miss (F). Sharing a source alone cannot establish a common cause.

<span id="follow-up-exercise--no-alert-or-no-evidence"></span>

## Follow-up exercise · A silent detector versus missing evidence

<section id="recheck-28" data-recheck="{&quot;methods&quot;:[&quot;Both required&quot;,&quot;Either sufficient&quot;],&quot;outcomes&quot;:[&quot;Alert&quot;,&quot;No alert&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Test label&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Both alert&quot;,&quot;inputs&quot;:&quot;First alert 1 · Second alert 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Violation&quot;,&quot;display&quot;:&quot;First alert yes · Second alert yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;First only&quot;,&quot;inputs&quot;:&quot;First alert 1 · Second alert 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Violation&quot;,&quot;display&quot;:&quot;First alert yes · Second alert no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Second only&quot;,&quot;inputs&quot;:&quot;First alert 0 · Second alert 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Violation&quot;,&quot;display&quot;:&quot;First alert no · Second alert yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Neither alerts&quot;,&quot;inputs&quot;:&quot;First alert 0 · Second alert 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Normal&quot;,&quot;display&quot;:&quot;First alert no · Second alert no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;First alert and gap&quot;,&quot;inputs&quot;:&quot;First alert 1 · Second alert ?&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Violation&quot;,&quot;display&quot;:&quot;First alert yes · Second alert unknown&quot;,&quot;target&quot;:&quot;1&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;First quiet and gap&quot;,&quot;inputs&quot;:&quot;First alert 0 · Second alert ?&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Recover the missing evidence to tell whether either source alerted.&quot;,&quot;reference&quot;:&quot;Normal&quot;,&quot;display&quot;:&quot;First alert no · Second alert unknown&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Gap and second alert&quot;,&quot;inputs&quot;:&quot;First alert ? · Second alert 1&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Normal&quot;,&quot;display&quot;:&quot;First alert unknown · Second alert yes&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;Gap and second quiet&quot;,&quot;inputs&quot;:&quot;First alert ? · Second alert 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Recover the missing evidence to tell whether either source alerted.&quot;,&quot;reference&quot;:&quot;Violation&quot;,&quot;display&quot;:&quot;First alert unknown · Second alert no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;I&quot;:{&quot;name&quot;:&quot;Both unknown&quot;,&quot;inputs&quot;:&quot;First alert ? · Second alert ?&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Recover the missing evidence to tell whether either source alerted.&quot;,&quot;reference&quot;:&quot;Normal&quot;,&quot;display&quot;:&quot;First alert unknown · Second alert unknown&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

These nine combinations are separate from the original eight cases. Each system can report an alert, confirm no alert or have a missing record. Compare requiring both alerts with accepting either alert.

This separate set has 9 cases. IDs restart at A.

**Both required → Either sufficient**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Both alert | First alert yes · Second alert yes | Alert → Alert |
| B · First only | First alert yes · Second alert no | No alert → Alert |
| C · Second only | First alert no · Second alert yes | No alert → Alert |
| D · Neither alerts | First alert no · Second alert no | No alert → No alert |
| E · First alert and gap | First alert yes · Second alert unknown | Unresolved → Alert |
| F · First quiet and gap | First alert no · Second alert unknown | No alert → Unresolved |
| G · Gap and second alert | First alert unknown · Second alert yes | Unresolved → Alert |
| H · Gap and second quiet | First alert unknown · Second alert no | No alert → Unresolved |
| I · Both unknown | First alert unknown · Second alert unknown | Unresolved → Unresolved |

</details>

</section>

Across nine combinations, requiring both yields one alert, five non-hits and three unresolved decisions. Accepting either yields five, one and three. Each rule leaves three combinations unresolved, but the sets differ. One alert settles E under the second rule. F still needs the missing record.

In the first exercise, weigh the added detection D against the extra false alarm H. These nine combinations test missing evidence. Assign recovery of missing telemetry separately from alert review.

**Can these inputs distinguish the cases?** C and G have identical values in all three columns. So do D and H. Each pair has one violation. Any deterministic binary rule using only those columns must get at least two of the eight cases wrong. In [a replay of both runs](https://github.com/Munsik/engineering-notes/blob/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/labels.py), changing only G to a violation raises true positives for either signal from four to five. Both systems still miss E and F. This bound applies only to the synthetic cases. Count deferred decisions separately.

## Applying the decision

<aside id="key-takeaway" data-next="Match alerts by incident ID. If collection failed, check the source records first." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Requiring both alerts excluded two real violations caught by only one system in this exercise.**

Of six violations, four triggered at least one alert and two triggered both. False positives fell from two to zero.

Review what would be lost by discarding each single-system alert. Distinguish a confirmed absence of alerts from an unavailable log. If collection may have failed, match source records to receipts.

In the follow-up exercise, the second alert opens an investigation for G, a false positive against the incident ledger. H is a real violation even though the available source is silent and the other record is missing.

</aside>

```mermaid
flowchart TD
  A{"Did either system alert?"} -->|Yes| A1["Group alerts for the same case and retain originals"]
  A -->|No confirmed alert| D
  D{"Are both systems confirmed silent?"} -->|Yes| D1["Compare silent cases against the incident ledger"]
  D -->|No| D2["Defer until missing records are recovered"]
```

Start with incidents present only in the reference ledger. Check ingestion, matching and delivery separately. Replay the unique detections after recovery.

A costly automatic block may require two signals while a single signal still triggers review. Eight labeled inputs cannot demonstrate statistical independence.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run2/observations.csv)

Checked December 19, 2026. SI-4 and CA-2 cover monitoring and assessment. We use a separate incident ledger so the evaluation can include cases where both systems stayed silent.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/run2.json)
