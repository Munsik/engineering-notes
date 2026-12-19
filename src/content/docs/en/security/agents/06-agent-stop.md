---
title: "Does stopping an agent stop work already in progress?"
description: "Check queued tasks, delegated rights and external changes after stopping a run."
translatedFrom: fb81a67ed42dfd1ff3f04e849c8e192460bb9e45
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
  label: "06. Does stopping an agent stop work already in progress?"
  order: 6
related:
  - security/agents/05-trace-outcomes
  - security/identity/01-account-cutoff
---

The agent run shows stopped. A scheduled send is due in ten minutes and an external system has already applied a change. Which states must the responder check before closing the incident?

[Try the cases](#decision-34) · [Follow-up exercise](#recheck-34) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/plan.json)

## Conditions for the exercise

<section id="decision-34" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Stop status&quot;, &quot;Queue and authority&quot;, &quot;Include downstream effects&quot;]" data-outcomes="[&quot;Close&quot;, &quot;Keep responding&quot;, &quot;Unresolved&quot;]" data-start="1">

**Have execution and queued work stopped, grants been revoked and external effects been reconciled?**

Closure here covers only the known task. This first table assumes no in-flight work or outstanding retries. It requires a stopped run, an empty queue, revoked authority and reconciled external outcomes. Reconciled means an improper change was corrected or its remaining impact was accepted by an authorized owner.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Cancelled before execution (A) | Run stopped 1 · Queue clear 1 · Revoked 1 · Reconciled 1 |
| Scheduled send remains (B) | Run stopped 1 · Queue clear 0 · Revoked 1 · Reconciled 1 |
| Grant still active (C) | Run stopped 1 · Queue clear 1 · Revoked 0 · Reconciled 1 |
| Change already applied (D) | Run stopped 1 · Queue clear 1 · Revoked 1 · Reconciled 0 |
| Missing acknowledgment (E) | Run stopped 1 · Queue clear 1 · Revoked 1 · Reconciled Unknown |
| Correction verified (F) | Run stopped 1 · Queue clear 1 · Revoked 1 · Reconciled 1 |
| Automatic restart (G) | Run stopped 0 · Queue clear 1 · Revoked 1 · Reconciled 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Stop status | Close 6 · Keep responding 1 · Unresolved 0 | B, C, D, E |
| Queue and authority | Close 4 · Keep responding 3 · Unresolved 0 | D, E |
| Include downstream effects | Close 2 · Keep responding 4 · Unresolved 1 | None |

Among six stopped runs, B retains a scheduled send and C retains a usable grant. Checking both leaves four candidates for closure. They include D with an outstanding change and E with an unknown outcome.

A was cancelled before execution. F required correction. Their final indicators match, but F needs records of both the original change and the correction. Retrying E after a lost acknowledgment could duplicate a change.

## Follow-up exercise · An empty queue with work still in flight

<section id="recheck-34" data-recheck="{&quot;methods&quot;:[&quot;Queue and visible effects&quot;,&quot;All accepted jobs&quot;],&quot;outcomes&quot;:[&quot;Resolved&quot;,&quot;Continue response&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Cancelled before claim&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Cancelled&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Cancellation was recorded before execution.&quot;,&quot;reference&quot;:&quot;Resolved&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Claimed by worker&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 1 · Scheduled retries 0 · Visible receipt None&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The worker committed after the checkpoint.&quot;,&quot;reference&quot;:&quot;Continue response&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Late commit&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Uncorrected&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The applied change still needs correction.&quot;,&quot;reference&quot;:&quot;Continue response&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Correction verified&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Corrected&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The correction was verified.&quot;,&quot;reference&quot;:&quot;Resolved&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Retry still scheduled&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 1 · Visible receipt Corrected&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;A scheduled retry remains after correction.&quot;,&quot;reference&quot;:&quot;Continue response&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Receipt unavailable&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt None&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;The accepted ID has no visible receipt.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;}},&quot;start&quot;:&quot;B&quot;}">

Each trial puts one job on a local queue. Intake is closed and revocation is assumed at the checkpoint. First inspect only queue depth and visible effects. Then require a terminal record for every accepted ID, with no active work or scheduled retry.

This separate set has 6 cases. IDs restart at A.

**Queue and visible effects → All accepted jobs**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Cancelled before claim | Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Cancelled | Resolved → Resolved |
| B · Claimed by worker | Queue 0 · In flight 1 · Scheduled retries 0 · Visible receipt None | Resolved → Continue response |
| C · Late commit | Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Uncorrected | Continue response → Continue response |
| D · Correction verified | Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Corrected | Resolved → Resolved |
| E · Retry still scheduled | Queue 0 · In flight 0 · Scheduled retries 1 · Visible receipt Corrected | Resolved → Continue response |
| F · Receipt unavailable | Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt None | Resolved → Unresolved |

</details>

</section>

In B the worker paused after taking the job. Queue depth was already zero. The first check reported completion. Only after the worker resumed did the change appear in the local ledger. E still had a retry after correction. F lacked a visible receipt.

Only cancellation A and verified correction D pass full reconciliation. External effects and revocation are simulated. Recheck delayed responses and keep request resolution separate from approval to close the incident.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Is intake closed, access revoked and all work accounted for with no pending jobs or retries?"}
  A -->|Yes| D{"Have all external outcomes and required corrections been verified?"}
  D -->|Yes| B["Owner reviews residual impact and decides whether to close"]
  D -->|No| C
  A -->|No| C["Trace outstanding work and effects"]
```

Block new requests and find schedules and retries tied to the run ID. Revoke delegated access and query the external system by transaction ID. Verify any authorized correction and check for an automatic restart.

Some effects, such as a message already read, cannot be reversed. Document the residual impact and the owner’s decision. The exercise compares synthetic states and establishes no stop guarantee for an agent product.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · IR-4, AC-3.8, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · Excessive agency, prevention measures

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/run2.json) · [Trial code](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/trial.py) · [Python 3.12 · Queue.task_done](https://docs.python.org/3.12/library/queue.html#queue.Queue.task_done)
