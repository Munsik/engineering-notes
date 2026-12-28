---
title: "Do two security systems detecting the same threat make you safer?"
description: "Separate duplicate hits, cases added by the second detector and joint misses."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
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
  label: "04. Single alerts and joint misses"
  order: 4
related:
  - security-detection/05-alert-exceptions
  - security/assurance/03-denominator
tags: [audit, alerts]
measuredVersions: []
lastReviewed: '2026-12-27'
---

In a drill, each security system flagged four incidents. Analysts propose investigating only incidents that triggered both alerts. What would they miss by ignoring alerts from just one system?

[Try the cases](#decision-28) · [Follow-up exercise](#recheck-28) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/plan.json).

## Conditions for the exercise

<section id="decision-28" data-reasons="{&quot;A&quot;:&quot;Both systems flagged the same violation.&quot;,&quot;B&quot;:&quot;Count repeated alerts for this incident once.&quot;,&quot;C&quot;:&quot;Only the first system detected this violation.&quot;,&quot;D&quot;:&quot;Only the second system detected this violation. Requiring the first would miss it.&quot;,&quot;E&quot;:&quot;Both systems missed the violation during the shared outage.&quot;,&quot;F&quot;:&quot;Both systems missed this violation after recovery.&quot;,&quot;G&quot;:&quot;Only the first system flagged this verified legitimate read.&quot;,&quot;H&quot;:&quot;Only the second system flagged this approved change.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;First system&quot;, &quot;Either system&quot;, &quot;Both systems&quot;]" data-outcomes="[&quot;Alert&quot;, &quot;Suppress&quot;, &quot;Unresolved&quot;]" data-start="3">

**Do the alerts refer to the same incident?**

A separate ledger identifies six violations and two legitimate activities. Both systems have complete alert histories. Count repeat alerts from the same system for the same incident once. Predict which incidents the selected rule will send for review.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Alert comparison (A) | First alert yes · Second alert yes · Shared source yes |
| Retry review (B) | First alert yes · Second alert yes · Shared source yes |
| First system log (C) | First alert yes · Second alert no · Shared source no |
| Second system log (D) | First alert no · Second alert yes · Shared source no |
| Shared source check (E) | First alert no · Second alert no · Shared source yes |
| Recovery check (F) | First alert no · Second alert no · Shared source no |
| Bulk read (G) | First alert yes · Second alert no · Shared source no |
| Change request (H) | First alert no · Second alert yes · Shared source no |

</details>

</section>

<span id="what-changed"></span>

## Joint misses and single-system alerts

We checked the incidents selected by each rule against the ledger. The last column lists legitimate cases flagged for review and violations the rule missed.

| Rule | Decisions (8 cases) | False positives and misses |
| --- | --- | --- |
| First system | Alert 4 · Suppress 4 · Unresolved 0 | D, E, F, G |
| Either system | Alert 6 · Suppress 2 · Unresolved 0 | E, F, G, H |
| Both systems | Alert 2 · Suppress 6 · Unresolved 0 | C, D, E, F |

The first system flagged violations A, B and C and legitimate activity G. The second flagged violations A, B and D and legitimate activity H. Compared with using only the first system, investigating either alert adds one detection, D, and one false positive, H.

Requiring both alerts leaves only A and B. It removes the false positives but also drops C and D. Neither system alerted on violations E and F. The systems shared a source for E and used separate sources for F. Those facts alone cannot establish why they missed either incident.

In the first exercise, compare the two alert columns and the shared source column. C and G have the same three values, yet only C is a violation. D and H also match, yet only D is a violation. A deterministic binary rule using only those three values must misclassify at least two of these eight incidents. Count deferred decisions separately.

In [a recalculation of both runs](https://github.com/Munsik/engineering-notes/blob/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/labels.py), reclassifying G alone as a violation raises the number of violations flagged by either system from four to five. Both systems still miss E and F. This calculation changes a reference label without generating new alerts.

<span id="follow-up-exercise--no-alert-or-no-evidence"></span>

## Follow-up exercise · A silent detector versus missing evidence

<section id="recheck-28" data-recheck="{&quot;methods&quot;:[&quot;Both required&quot;,&quot;Either sufficient&quot;],&quot;outcomes&quot;:[&quot;Alert&quot;,&quot;No alert&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Test label&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Both alert&quot;,&quot;inputs&quot;:&quot;First alert 1 · Second alert 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Violation&quot;,&quot;display&quot;:&quot;First alert yes · Second alert yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;First only&quot;,&quot;inputs&quot;:&quot;First alert 1 · Second alert 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Violation&quot;,&quot;display&quot;:&quot;First alert yes · Second alert no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Second only&quot;,&quot;inputs&quot;:&quot;First alert 0 · Second alert 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Violation&quot;,&quot;display&quot;:&quot;First alert no · Second alert yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Neither alerts&quot;,&quot;inputs&quot;:&quot;First alert 0 · Second alert 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Normal&quot;,&quot;display&quot;:&quot;First alert no · Second alert no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;First alert and gap&quot;,&quot;inputs&quot;:&quot;First alert 1 · Second alert ?&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Violation&quot;,&quot;display&quot;:&quot;First alert yes · Second alert unknown&quot;,&quot;target&quot;:&quot;1&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;First quiet and gap&quot;,&quot;inputs&quot;:&quot;First alert 0 · Second alert ?&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Recover the missing evidence to tell whether either source alerted.&quot;,&quot;reference&quot;:&quot;Normal&quot;,&quot;display&quot;:&quot;First alert no · Second alert unknown&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Gap and second alert&quot;,&quot;inputs&quot;:&quot;First alert ? · Second alert 1&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;A known non-hit rules out a joint alert. One known hit is enough for either-source alerting.&quot;,&quot;reference&quot;:&quot;Normal&quot;,&quot;display&quot;:&quot;First alert unknown · Second alert yes&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;Gap and second quiet&quot;,&quot;inputs&quot;:&quot;First alert ? · Second alert 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Recover the missing evidence to tell whether either source alerted.&quot;,&quot;reference&quot;:&quot;Violation&quot;,&quot;display&quot;:&quot;First alert unknown · Second alert no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;I&quot;:{&quot;name&quot;:&quot;Both unknown&quot;,&quot;inputs&quot;:&quot;First alert ? · Second alert ?&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Recover the missing evidence to tell whether either source alerted.&quot;,&quot;reference&quot;:&quot;Normal&quot;,&quot;display&quot;:&quot;First alert unknown · Second alert unknown&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

This exercise covers nine combinations of alert evidence from two systems. “Yes” means the system raised an alert. “No” means the records confirm it did not. “Unknown” means the records are unavailable.

These are different incidents. Case IDs restart at A. Predict the second rule’s decision when an alert from either system is enough to start an investigation.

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

In the follow-up exercise, requiring both alerts yields one alert, five decisions with no alert and three unresolved cases. Accepting either alert yields five alerts, one decision with no alert and three unresolved cases. The first rule leaves E, G and I unresolved. The second leaves F, H and I unresolved.

In follow-up case E, the first system alerted and the second record is missing. In F, the first system was silent and the second record is missing. That silence rules out a joint alert in F. To tell whether either system alerted, recover the second record.

The first line of the result compares the second rule with the test ledger. Assign incident review and recovery of missing records separately.

## Applying the decision

<aside id="key-takeaway" data-next="Match alerts by incident ID. If collection failed, check the source records first." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Investigate alerts from either system. Requiring both alerts would cause you to miss two more violations, C and D.**

In the first exercise, both systems flagged A and B. Only the first flagged C, and only the second flagged D. Reviewing either alert caught four of six violations. Requiring both reduced false positives from two to zero but cut detections from four to two. Both approaches missed E and F because neither system alerted on them.

Match both alert histories to the incident ledger by ID. Start the investigation on the first alert. If you cannot confirm an alert and a record is missing, leave alert status unresolved. Recover the source and delivery records, then check again.

In the follow-up exercise, the second system flagged G, which the ledger shows was legitimate. In H, the first record is missing and the second system was silent. The ledger confirms a violation in H. Investigate it while recovering the missing record.

</aside>

```mermaid
flowchart TD
  A{"Did either system alert?"} -->|Yes| A1["Group alerts for the same case and retain originals"]
  A -->|No confirmed alert| D
  D{"Are both systems confirmed silent?"} -->|Yes| D1["Compare silent cases against the incident ledger"]
  D -->|No| D2["Defer until missing records are recovered"]
```

Follow the alert branch for C and D in the first exercise and G in the follow-up. E and F in the first exercise follow the branch for two systems confirmed silent. In follow-up case H, only the alert status is unresolved. The ledger still establishes the violation.

For incidents found only in the ledger, check collection, matching and alert delivery. Repeat the tests after recovery to check whether the missing alerts arrive. If automated blocking could interrupt legitimate work, you can require two signals for a block and still investigate a single alert. The first eight incidents cannot establish statistical independence.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run2/observations.csv)

Checked December 19, 2026. SI-4 and CA-2 cover monitoring and assessment. We use a separate incident ledger so the evaluation can include cases where both systems stayed silent.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/run2.json)
