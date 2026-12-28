---
title: "How do you know security logs are arriving?"
description: "Equal counts can hide missing events. Reconcile individual IDs and check whether each event was searchable when the rule ran."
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
  label: "02. Log delivery and search timing"
  order: 2
related:
  - security/assurance/01-enforcement-proof
  - security-detection/04-event-link
tags: [audit, ingest]
measuredVersions: []
lastReviewed: '2026-12-27'
---

Two test events produced two searchable rows. Both rows have the same event ID. Did a record disappear before or after collection?

[Try the cases](#decision-12) · [Follow-up exercise](#recheck-12) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/plan.json).

## Conditions for the exercise

<section id="decision-12" data-reasons="{&quot;A&quot;:&quot;Two copies share one ID. Check the retry history.&quot;,&quot;B&quot;:&quot;The collector received the event but storage has no copy.&quot;,&quot;C&quot;:&quot;Check the path from emission to collection.&quot;,&quot;D&quot;:&quot;One copy appeared at exactly five minutes, within the limit.&quot;,&quot;E&quot;:&quot;The event appeared after six minutes, past the deadline.&quot;,&quot;F&quot;:&quot;Restore access and search for the same ID.&quot;,&quot;G&quot;:&quot;Recovered records show one copy within three minutes.&quot;,&quot;H&quot;:&quot;The receipt and one timely copy are present.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Collector receipt&quot;, &quot;Any search hit&quot;, &quot;Reconcile each ID&quot;]" data-outcomes="[&quot;Pass&quot;, &quot;Investigate&quot;, &quot;Unresolved&quot;]" data-start="0">

**Does the collector have the source ID?**

One row follows one source event ID. The first table compares the receipt flag, the number of stored copies and the time to the first search hit. Require a receipt and exactly one searchable copy within five minutes of emission. Time runs from emission to first search hit. Zero copies means a confirmed absence at close.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Duplicate retry (A) | Collector receipt yes · Stored copies 2 · Minutes to search 1 |
| Missing after collection (B) | Collector receipt yes · Stored copies 0 · Minutes to search unknown |
| Missing before collection (C) | Collector receipt no · Stored copies 0 · Minutes to search unknown |
| At deadline (D) | Collector receipt yes · Stored copies 1 · Minutes to search 5 |
| Late arrival (E) | Collector receipt yes · Stored copies 1 · Minutes to search 6 |
| Search unavailable (F) | Collector receipt yes · Stored copies unknown · Minutes to search unknown |
| Recovered receipt (G) | Collector receipt yes · Stored copies 1 · Minutes to search 3 |
| Routine test (H) | Collector receipt yes · Stored copies 1 · Minutes to search 2 |

</details>

</section>

<span id="what-changed"></span>

## Event IDs behind the two search hits

Two of the eight cases, D and E, each have one search hit. The simulated delays to first visibility are 5 and 6 minutes, respectively.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Collector receipt | Pass 7 · Investigate 1 · Unresolved 0 | A, B, E, F |
| Any search hit | Pass 5 · Investigate 2 · Unresolved 1 | A, E |
| Reconcile each ID | Pass 3 · Investigate 4 · Unresolved 1 | None |

Consider the duplicate in A alongside the missing record in B. The source has two IDs and search returns two rows, but only one distinct ID. Both reached the collector, so start with write acknowledgments and retry handling.

The late arrival (E) is searchable but misses the five-minute response window. An unavailable search (F) cannot support a count of zero. Recovery (G) assumes the original first-hit time can be established.

<span id="follow-up-exercise--what-if-search-precedes-collection"></span>

## Follow-up exercise · Search timestamps before collection

<section id="recheck-12" data-recheck="{&quot;methods&quot;:[&quot;Count and upper bound&quot;,&quot;Order and deadlines&quot;],&quot;outcomes&quot;:[&quot;Pass&quot;,&quot;Investigate&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Receipt at 1 min · hit at 3 min&quot;,&quot;inputs&quot;:&quot;Receipt minute 1 · First hit minute 3 · Copies 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Emission → receipt → search (minutes) · 0 → 1 → 3 · Copies 1&quot;,&quot;reference&quot;:&quot;Pass&quot;,&quot;display&quot;:&quot;Receipt minute 1 · First hit minute 3 · Copies 1&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Hit at −1 min&quot;,&quot;inputs&quot;:&quot;Receipt minute 1 · First hit minute -1 · Copies 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;The first hit was recorded one minute before the event was emitted. Checking only the five-minute upper bound misses this. Verify the clocks and timestamps before calculating a delay.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Receipt minute 1 · First hit minute -1 · Copies 1&quot;,&quot;target&quot;:&quot;?&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Receipt at 4 min · hit at 3 min&quot;,&quot;inputs&quot;:&quot;Receipt minute 4 · First hit minute 3 · Copies 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;The first hit at minute 3 predates receipt at minute 4. Both are within five minutes, but the order is inconsistent. Check the clocks and the event ID.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Receipt minute 4 · First hit minute 3 · Copies 1&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Hit at 5 min&quot;,&quot;inputs&quot;:&quot;Receipt minute 1 · First hit minute 5 · Copies 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Emission → receipt → search (minutes) · 0 → 1 → 5 · Copies 1&quot;,&quot;reference&quot;:&quot;Pass&quot;,&quot;display&quot;:&quot;Receipt minute 1 · First hit minute 5 · Copies 1&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Hit at 6 min&quot;,&quot;inputs&quot;:&quot;Receipt minute 1 · First hit minute 6 · Copies 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Emission → receipt → search (minutes) · 0 → 1 → 6 · Copies 1&quot;,&quot;reference&quot;:&quot;Investigate&quot;,&quot;display&quot;:&quot;Receipt minute 1 · First hit minute 6 · Copies 1&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Receipt time unknown&quot;,&quot;inputs&quot;:&quot;Receipt minute ? · First hit minute 3 · Copies 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Emission → receipt → search (minutes) · 0 → ? → 3 · Copies 1&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Receipt minute unknown · First hit minute 3 · Copies 1&quot;,&quot;target&quot;:&quot;?&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Two stored copies&quot;,&quot;inputs&quot;:&quot;Receipt minute 1 · First hit minute 3 · Copies 2&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Emission → receipt → search (minutes) · 0 → 1 → 3 · Copies 2&quot;,&quot;reference&quot;:&quot;Investigate&quot;,&quot;display&quot;:&quot;Receipt minute 1 · First hit minute 3 · Copies 2&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;No stored copy&quot;,&quot;inputs&quot;:&quot;Receipt minute 1 · First hit minute ? · Copies 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Emission → receipt → search (minutes) · 0 → 1 → ? · Copies 0&quot;,&quot;reference&quot;:&quot;Investigate&quot;,&quot;display&quot;:&quot;Receipt minute 1 · First hit minute unknown · Copies 0&quot;,&quot;target&quot;:&quot;0&quot;},&quot;I&quot;:{&quot;name&quot;:&quot;Receipt at 6 min · hit at 7 min&quot;,&quot;inputs&quot;:&quot;Receipt minute 6 · First hit minute 7 · Copies 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Emission → receipt → search (minutes) · 0 → 6 → 7 · Copies 1&quot;,&quot;reference&quot;:&quot;Investigate&quot;,&quot;display&quot;:&quot;Receipt minute 6 · First hit minute 7 · Copies 1&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

Start the clock at emission. The first check requires one copy and a search time no greater than five minutes. The second also checks that emission, receipt and search occurred in order, all within five minutes of emission.

This separate set has 9 cases. IDs restart at A.

**Count and upper bound → Order and deadlines**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Receipt at 1 min · hit at 3 min | Receipt minute 1 · First hit minute 3 · Copies 1 | Pass → Pass |
| B · Hit at −1 min | Receipt minute 1 · First hit minute -1 · Copies 1 | Pass → Unresolved |
| C · Receipt at 4 min · hit at 3 min | Receipt minute 4 · First hit minute 3 · Copies 1 | Pass → Unresolved |
| D · Hit at 5 min | Receipt minute 1 · First hit minute 5 · Copies 1 | Pass → Pass |
| E · Hit at 6 min | Receipt minute 1 · First hit minute 6 · Copies 1 | Investigate → Investigate |
| F · Receipt time unknown | Receipt minute unknown · First hit minute 3 · Copies 1 | Pass → Unresolved |
| G · Two stored copies | Receipt minute 1 · First hit minute 3 · Copies 2 | Investigate → Investigate |
| H · No stored copy | Receipt minute 1 · First hit minute unknown · Copies 0 | Investigate → Investigate |
| I · Receipt at 6 min · hit at 7 min | Receipt minute 6 · First hit minute 7 · Copies 1 | Investigate → Investigate |

</details>

</section>

B is searchable one minute before emission. C appears one minute before receipt. Both pass the initial check and become unresolved when order matters. D arrives at five minutes and E at six.

Check clock skew and ID reuse first. Replaying F before recovering its receipt could introduce a duplicate. Times are synthetic inputs, so the test cannot measure pipeline latency.

## Applying the decision

<aside id="key-takeaway" data-next="Look up collector receipt and first search time by source event ID. Check the clocks if timestamps run backward." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Finding an event now does not prove the rule could see it when it ran. Check the query records from that run.**

Two search hits for the same ID can hide a missing event. One test even showed a search hit before the collector received the event.

For each test ID, record the receipt time, the first recorded search hit and the number of stored copies. In this test, expect one copy and a first hit within five minutes of emission. Investigate missing or duplicate IDs. Check the clocks and records before calculating latency if the timestamps are out of order.

If the event appears later, keep the original miss and the time of the first recorded hit. Without a query record from the original run, leave visibility at that time unresolved.

</aside>

This chart uses the follow-up exercise, which records receipt time. A yes or no for collection in the first exercise cannot reveal timestamps out of order.

```mermaid
flowchart TD
  A{"Exactly one searchable copy at cutoff?"} -->|Yes| B
  A -->|No| A1["Investigate loss or duplication"]
  A -->|Unknown| A2["Restore search and retry"]
  B{"Emission, receipt and first search in order?"} -->|Yes| C
  B -->|Reversed| B1["Defer and check clocks and logs"]
  B -->|Unknown| B2["Defer and recover missing timestamps"]
  C{"First search within five minutes of emission?"} -->|Yes| C1["Pass this test"]
  C -->|No| C2["Investigate delay by stage"]
```

Start with the source list. At each stage separate missing IDs from repeated ones. Replay only the missing set first and recount both duplicates and late arrivals.

If the source fails to log an event, this reconciliation cannot find it. Trace back from an independent business ledger. Timing inputs here are synthetic.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/run2/observations.csv)

Checked December 19, 2026. AU-12 covers audit generation, AU-8 timestamps and AU-5 responses to logging failures. We set a local target of exactly one searchable copy within five minutes of emission.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-5, AU-12, AU-8](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/12/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/12/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/12/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/12/run2.json)
