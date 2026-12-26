---
title: "What does a second security control actually add?"
description: "Count the routes a second control adds and the ones both controls miss."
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
  label: "02. What does a second security control actually add?"
  order: 2
related:
  - security/architecture/01-control-placement
  - security/architecture/04-outage-policy
---

One control reports blocking three transfers. A second also reports three. Can the budget review claim six blocked transfers?

[Try the cases](#decision-21) · [Follow-up exercise](#recheck-21) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/plan.json).

## Conditions for the exercise

<section id="decision-21" data-reasons="{&quot;A&quot;:&quot;Both controls matched the same request. Count one block.&quot;,&quot;B&quot;:&quot;Both controls matched the same scheduled transfer.&quot;,&quot;C&quot;:&quot;Only the first control matched the legacy integration.&quot;,&quot;D&quot;:&quot;Only the second control matched the new integration. The first alone misses it.&quot;,&quot;E&quot;:&quot;The shared outage prevented both controls from blocking the transfer.&quot;,&quot;F&quot;:&quot;Neither control matched this file format.&quot;,&quot;G&quot;:&quot;The first missed it. Recover the second log before judging combined behavior.&quot;,&quot;H&quot;:&quot;The recovered records show that both controls missed it.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;First only&quot;, &quot;Second only&quot;, &quot;Either control&quot;]" data-outcomes="[&quot;Blocked&quot;, &quot;Passed through&quot;, &quot;Unresolved&quot;]" data-start="3">

**Did the second device stop a missed request?**

All eight transfers in this first exercise must be blocked. Count each request ID once. Either control can stop a transfer when both are deployed. A shared outage disables both.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Web request (A) | First match yes · Second match yes · Shared outage no |
| Scheduled send (B) | First match yes · Second match yes · Shared outage no |
| Legacy integration (C) | First match yes · Second match no · Shared outage no |
| New integration (D) | First match no · Second match yes · Shared outage no |
| Retry during outage (E) | First match yes · Second match yes · Shared outage yes |
| Unsupported format (F) | First match no · Second match no · Shared outage no |
| Second record missing (G) | First match no · Second match unknown · Shared outage no |
| Recovered evidence (H) | First match no · Second match no · Shared outage no |

</details>

</section>

<span id="what-changed"></span>

## Shared and additional blocks

All eight transfers should be blocked. The last column shows differences from expected combined behavior. A shared miss can therefore be absent from that column.

| Rule | Decisions (8 cases) | Differs from combined behavior |
| --- | --- | --- |
| First only | Blocked 3 · Passed through 5 · Unresolved 0 | D, G |
| Second only | Blocked 3 · Passed through 4 · Unresolved 1 | C |
| Either control | Blocked 4 · Passed through 3 · Unresolved 1 | None |

Both controls stop the web request (A) and scheduled send (B). The legacy route (C) is unique to the first control and the new route (D) to the second. The model predicts four distinct blocks. Adding the second control contributes one.

During the outage (E), both match conditions hold but the retry passes. Withhold credit for a missing second record (G). In the recovered example (H) neither control stopped the request.

## Follow-up exercise · One additional block and one additional false block

<section id="recheck-21" data-recheck="{&quot;methods&quot;:[&quot;First device&quot;,&quot;Either device&quot;],&quot;outcomes&quot;:[&quot;Block&quot;,&quot;Pass&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Both match&quot;,&quot;inputs&quot;:&quot;First match 1 · Second match 1 · Shared outage 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Both controls blocked this one transfer.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match yes · Second match yes · Shared outage no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;First only&quot;,&quot;inputs&quot;:&quot;First match 1 · Second match 0 · Shared outage 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Only the first control blocked it.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match yes · Second match no · Shared outage no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Second only&quot;,&quot;inputs&quot;:&quot;First match 0 · Second match 1 · Shared outage 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The second control caught one additional violation.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match no · Second match yes · Shared outage no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Neither matches&quot;,&quot;inputs&quot;:&quot;First match 0 · Second match 0 · Shared outage 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Both controls missed this violation.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match no · Second match no · Shared outage no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Shared outage&quot;,&quot;inputs&quot;:&quot;First match 1 · Second match 1 · Shared outage 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The shared outage prevented blocking.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match yes · Second match yes · Shared outage yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Authorized send&quot;,&quot;inputs&quot;:&quot;First match 0 · Second match 1 · Shared outage 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Same signals as C, but this transfer was authorized. The second control disrupted normal work.&quot;,&quot;reference&quot;:&quot;Must allow&quot;,&quot;display&quot;:&quot;First match no · Second match yes · Shared outage no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Normal pass&quot;,&quot;inputs&quot;:&quot;First match 0 · Second match 0 · Shared outage 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The legitimate transfer went through.&quot;,&quot;reference&quot;:&quot;Must allow&quot;,&quot;display&quot;:&quot;First match no · Second match no · Shared outage no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;Missing second record&quot;,&quot;inputs&quot;:&quot;First match 0 · Second match ? · Shared outage 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Recover the second log.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match no · Second match unknown · Shared outage no&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;C&quot;}">

A–E and H require blocking. F and G must pass. Compare the first device alone with blocking on either match. A shared outage disables both.

This separate set has 8 cases. IDs restart at A.

**First device → Either device**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Both match | First match yes · Second match yes · Shared outage no | Block → Block |
| B · First only | First match yes · Second match no · Shared outage no | Block → Block |
| C · Second only | First match no · Second match yes · Shared outage no | Pass → Block |
| D · Neither matches | First match no · Second match no · Shared outage no | Pass → Pass |
| E · Shared outage | First match yes · Second match yes · Shared outage yes | Pass → Pass |
| F · Authorized send | First match no · Second match yes · Shared outage no | Pass → Block |
| G · Normal pass | First match no · Second match no · Shared outage no | Pass → Pass |
| H · Missing second record | First match no · Second match unknown · Shared outage no | Pass → Unresolved |

</details>

</section>

Adding the second device blocks violation C and also interrupts legitimate transfer F. Of six required blocks, three are confirmed, two pass and one remains unresolved. One of two normal transfers is blocked.

In the follow-up, weigh the loss avoided in C against disruption in F and operating costs. Reassess when the missing record in H is recovered. Device matches are assumed inputs.

## Applying the decision

<aside id="key-takeaway" data-next="Deduplicate by request ID and separate additional violations blocked from legitimate transfers interrupted." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Include interrupted business in the cost of adding a second control.**

In the follow-up it blocked 1 additional violation out of 6 and 1 of 2 legitimate transfers. A missing record left the outcome of 1 violation unresolved.

Match both logs by request ID and recover the missing entry. Ask the business owner whether the additional loss avoided would outweigh disruption and operating costs. Retest if the routes change.

In the follow-up exercise, C and F present identical inputs to both controls but require opposite business decisions. The cost of catching C includes reprocessing the legitimate request F.

</aside>

```mermaid
flowchart TD
  A{"Should this transfer be blocked?"} -->|Yes| D
  A -->|No| A2["Check for false blocks on legitimate transfers"]
  A -->|Unknown| A3["Verify the transfer policy"]
  D{"Did only the second control stop it?"} -->|Yes| D1["Count the added block and weigh false-block costs"]
  D -->|No| D2["Separate first-only blocks, overlap and joint misses"]
  D -->|Unknown| D3["Recover missing control records"]
```

Replay routes missed by the first control. If both depend on one policy store or identity service, test that dependency failing. Verify legitimate transfers separately after recovery.

Retiring the new integration (D in the first exercise) changes the value of that extra block. One high-impact route could also justify the investment. These two sets of cases cannot price disruption or estimate availability.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run2/observations.csv)

Checked December 19, 2026. SC-7 covers boundary protection and CA-2 covers assessment. For the purchase decision, this exercise counts both additional violations blocked and legitimate transfers interrupted.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/run2.json)
