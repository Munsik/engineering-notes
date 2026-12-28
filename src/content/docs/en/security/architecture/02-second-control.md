---
title: "What does a second security control actually add?"
description: "Identify violations blocked only by the second control and those missed by both. Include the cost of interrupting legitimate transfers."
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
  label: 02. Additional and false blocks
  order: 2
related:
  - security/architecture/01-control-placement
  - security/architecture/04-outage-policy
tags: [protection, audit]
measuredVersions: []
lastReviewed: '2026-12-27'
---

One control reports blocking three transfers. A second also reports three. Can the budget review claim six blocked transfers?

[Try the cases](#decision-21) · [Follow-up exercise](#recheck-21) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/plan.json).

## Conditions for the exercise

<section id="decision-21" data-reasons="{&quot;A&quot;:&quot;Both controls matched the same request. Count one block.&quot;,&quot;B&quot;:&quot;Both controls matched the same scheduled transfer.&quot;,&quot;C&quot;:&quot;Only the first control matched the legacy integration.&quot;,&quot;D&quot;:&quot;Only the second control matched the new integration. The first alone misses it.&quot;,&quot;E&quot;:&quot;The shared outage prevented both controls from blocking the transfer.&quot;,&quot;F&quot;:&quot;Neither control matched this file format.&quot;,&quot;G&quot;:&quot;The first missed it. Recover the second log before judging combined behavior.&quot;,&quot;H&quot;:&quot;The recovered records show that both controls missed it.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;First only&quot;, &quot;Second only&quot;, &quot;Either control&quot;]" data-outcomes="[&quot;Blocked&quot;, &quot;Passed through&quot;, &quot;Unresolved&quot;]" data-start="3">

**Can the second control stop a request the first one missed?**

All eight transfers in the first exercise should be blocked. Match the two logs by request ID and count each request once. With both controls in place, a match on either one blocks the transfer unless a shared outage disables both.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Application screen (A) | First match yes · Second match yes · Shared outage no |
| Scheduled transfer (B) | First match yes · Second match yes · Shared outage no |
| Legacy integration (C) | First match yes · Second match no · Shared outage no |
| New integration (D) | First match no · Second match yes · Shared outage no |
| Retry during outage (E) | First match yes · Second match yes · Shared outage yes |
| Format review (F) | First match no · Second match no · Shared outage no |
| Second device check (G) | First match no · Second match unknown · Shared outage no |
| Check after recovery (H) | First match no · Second match no · Shared outage no |

</details>

</section>

<span id="what-changed"></span>

## Shared and additional blocks

The first line of each result tells you whether the selected rule blocked the transfer. The last column below lists decisions that differ from the expected result with both controls. You cannot find joint misses from this column alone.

| Rule | Decisions (8 cases) | Differs from combined behavior |
| --- | --- | --- |
| First only | Blocked 3 · Passed through 5 · Unresolved 0 | D, G |
| Second only | Blocked 3 · Passed through 4 · Unresolved 1 | C |
| Either control | Blocked 4 · Passed through 3 · Unresolved 1 | None |

Both controls block web request A and scheduled send B. Only the first blocks legacy integration C. Only the second blocks new integration D. Counting each request ID once gives **3 + 3 − 2 = 4 blocked transfers**. Adding the second control stops one more transfer, D.

The retry in E passed during a shared outage despite matching both controls. Both also missed F, an unsupported format, and H, a case with recovered records. G remains unresolved because its second record is missing. H is a separate case from G.

## Follow-up exercise · One additional block and one additional false block

<section id="recheck-21" data-recheck="{&quot;methods&quot;:[&quot;First device&quot;,&quot;Either device&quot;],&quot;outcomes&quot;:[&quot;Block&quot;,&quot;Pass&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Transfer&quot;,&quot;inputs&quot;:&quot;First match 1 · Second match 1 · Shared outage 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Both controls blocked this one transfer.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match yes · Second match yes · Shared outage no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Transfer&quot;,&quot;inputs&quot;:&quot;First match 1 · Second match 0 · Shared outage 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Only the first control blocked it.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match yes · Second match no · Shared outage no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Transfer&quot;,&quot;inputs&quot;:&quot;First match 0 · Second match 1 · Shared outage 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The second control caught one additional violation.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match no · Second match yes · Shared outage no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Transfer&quot;,&quot;inputs&quot;:&quot;First match 0 · Second match 0 · Shared outage 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;Both controls missed this violation.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match no · Second match no · Shared outage no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Transfer&quot;,&quot;inputs&quot;:&quot;First match 1 · Second match 1 · Shared outage 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The shared outage prevented blocking.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match yes · Second match yes · Shared outage yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Transfer&quot;,&quot;inputs&quot;:&quot;First match 0 · Second match 1 · Shared outage 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Same signals as C, but this transfer was authorized. The second control disrupted normal work.&quot;,&quot;reference&quot;:&quot;Must allow&quot;,&quot;display&quot;:&quot;First match no · Second match yes · Shared outage no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;Transfer&quot;,&quot;inputs&quot;:&quot;First match 0 · Second match 0 · Shared outage 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The legitimate transfer went through.&quot;,&quot;reference&quot;:&quot;Must allow&quot;,&quot;display&quot;:&quot;First match no · Second match no · Shared outage no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;Transfer&quot;,&quot;inputs&quot;:&quot;First match 0 · Second match ? · Shared outage 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;Recover the second log.&quot;,&quot;reference&quot;:&quot;Must block&quot;,&quot;display&quot;:&quot;First match no · Second match unknown · Shared outage no&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;C&quot;}">

Policy requires blocking A through E and H and allowing F and G. A shared outage disables both controls. Predict what happens with both controls in place. The first line of the result compares the rule’s decision with policy.

The follow-up uses eight separate transfers. IDs restart at A. Keep these counts separate from the first exercise.

**First device → Either device**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Transfer | First match yes · Second match yes · Shared outage no | Block → Block |
| B · Transfer | First match yes · Second match no · Shared outage no | Block → Block |
| C · Transfer | First match no · Second match yes · Shared outage no | Pass → Block |
| D · Transfer | First match no · Second match no · Shared outage no | Pass → Pass |
| E · Transfer | First match yes · Second match yes · Shared outage yes | Pass → Pass |
| F · Transfer | First match no · Second match yes · Shared outage no | Pass → Block |
| G · Transfer | First match no · Second match no · Shared outage no | Pass → Pass |
| H · Transfer | First match no · Second match unknown · Shared outage no | Pass → Unresolved |

</details>

</section>

Of the six transfers that policy requires blocking, the first control alone blocks A and B. Adding the second also blocks C. D and E pass through, and H remains unresolved. Of the two legitimate transfers, F is blocked in error and G passes.

C and F match only the second control, with no shared outage. Those signals alone cannot tell you which transfer violates policy. Check the approval record.

**Which transfers reached the receiver?** The two exercises above show rule decisions. In a [separate test](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/PLAN.md), we sent each transfer that passed to a local test receiver and checked its ledger.

With just the first control, four of the six prohibited transfers in the follow-up reached the ledger (C, D, E and H). With both controls, D and E still arrived. We tried both possible values for the missing signal in H. The receiver stored H only when the second control did not match. That leaves **two or three of the six** in the ledger, depending on H. Only C is a confirmed improvement. Of the two legitimate transfers, G arrived and F did not.

The same uncertainty applies to G in the first exercise. With both controls, the receiver stored E, F and H in both versions of that test. Keep G unresolved until you recover its record. A ledger entry alone cannot tell you whether anyone read or shared the contents.

## Applying the decision

<aside id="key-takeaway" data-next="Deduplicate by request ID and separate additional violations blocked from legitimate transfers interrupted." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Count the violations only the second control stops and the legitimate transfers it blocks in error.**

In the first exercise, each control blocks three transfers, but two overlap. Matching by request ID gives four distinct blocks. Only D is new when you add the second control.

In a separate exercise, the second control stops one more violation, C, out of six. It also blocks F, one of two legitimate transfers. C and F have identical signals but different policy requirements. Leave H unresolved until you recover the second record.

Ask the business owner whether the added protection would prevent more loss than it costs to reprocess legitimate transfers and operate the control. Defer the purchase if the evidence falls short. Reassess when missing records are recovered or routes change.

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

In the diagram, follow the additional block branch for C and the false block branch for F in the follow-up. D and E are joint misses. H needs record recovery. If both controls depend on one policy store or identity service, test an outage of that dependency.

**After recovery, check the original transfer as well as the retry.** We replayed three follow-up cases separately with both controls.

- E reached the receiver during the outage. After recovery the controls blocked the retry, but receipt 46 remained. Check who can still access the first copy.
- F was blocked in error. Changing only the second match to a nonmatch let F through as receipt 47. In practice, confirm approval and correct the cause of the false block before resending.
- G was stored as receipt 48. We deliberately withheld the first reply. Retrying the same job and version with identical content returned 48 again. The ledger contained one copy. Check the job ID, version and receipt before sending again.

Retiring the new integration (D in the first exercise) changes the value of that extra block. One high-impact route could also justify the investment. These two sets of cases cannot price disruption or estimate availability.

## Experiment and sources

The first exercise produced identical CSV files in two runs with Python 3.12.16 and SQLite 3.55.0. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run2/observations.csv)

Checked December 19, 2026. SC-7 covers boundary protection and CA-2 covers assessment. For the purchase decision, this exercise counts both additional violations blocked and legitimate transfers interrupted.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/run2.json)

**Receiver test, December 27, 2026.** We ran the test twice on Darwin (arm64) with Python 3.15.0 and SQLite 3.54.0. Each run used a new receiver process and an empty database. Neither the sender nor the receiver read the answer key. Device matches and outages were simulated. After the receiver exited, we read the committed rows through a separate connection.

Each exercise still has eight transfers. We tested three configurations in the first exercise and two in the follow-up, each with both possible values for the missing record. Each run produced 80 decisions plus six separate recovery attempts. Of those 86 attempts, 37 were blocked and 49 reached the receiver. There were 48 replies and 48 new entries. The totals match because G had no first reply and its retry produced no new entry.

The four logs matched byte for byte across runs. Withdraw the affected finding if a decision, submission, reply or stored row differs from the plan, including the one deliberately missing reply. Check each attempt against the job ID, version and contents within its test case.

[Plan in Korean](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/PLAN.ko.md) · [Expected results](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/expected.json) · [Sender](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/run.py) · [Receiver](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/receiver.py) · [Run 1 receipts](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/run1/receipts.jsonl) · [Run 2 receipts](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/run2/receipts.jsonl) · [Verification](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/verify.py)
