---
title: "Does stopping an agent stop work already in progress?"
description: "After stopping an agent, use the run ID to check work in flight, scheduled retries and downstream outcomes."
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
  label: "06. Work after a stop"
  order: 6
related:
  - security/agents/05-trace-outcomes
  - security/identity/01-account-cutoff
tags: [agents, incidents]
measuredVersions: []
lastReviewed: '2026-12-28'
---

The agent run shows stopped. A scheduled send is due in ten minutes and an external system has already applied a change. Which states must the responder check before closing the incident?

[Try the cases](#decision-34) · [Follow-up exercise](#recheck-34) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/plan.json).

## Conditions for the exercise

<section id="decision-34" data-reasons="{&quot;A&quot;:&quot;Cancellation preceded execution. The queue and external outcomes were checked.&quot;,&quot;B&quot;:&quot;A scheduled send remains. Cancel it and recheck the external outcome.&quot;,&quot;C&quot;:&quot;Delegated access is still active. Revoke and verify it.&quot;,&quot;D&quot;:&quot;An external change remains. Verify correction or documented risk acceptance.&quot;,&quot;E&quot;:&quot;Recover the receipt to establish whether the action took effect.&quot;,&quot;F&quot;:&quot;A fresh check of the external outcome confirmed the correction.&quot;,&quot;G&quot;:&quot;Execution resumed. Check automatic restart and stop new work.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Stop status&quot;, &quot;Queue and authority&quot;, &quot;Include downstream effects&quot;]" data-outcomes="[&quot;Close&quot;, &quot;Keep responding&quot;, &quot;Unresolved&quot;]" data-start="1">

**Have execution and queued work stopped, grants been revoked and external effects been reconciled?**

For the first exercise, assume intake has stopped and there are no jobs in flight or scheduled retries. A previously scheduled send may still be waiting. Check that execution has stopped, the queue is empty and delegated access has been revoked.

“External effects reconciled” means the outcomes were checked and any improper change was corrected or an authorized owner accepted its remaining impact. “Close” means that this task meets the conditions for closure. Closing the incident requires separate approval.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Pre-run check (A) | Run stopped yes · Queue clear yes · Revoked yes · External effects reconciled yes |
| Scheduled delivery (B) | Run stopped yes · Queue clear no · Revoked yes · External effects reconciled yes |
| Delegated access (C) | Run stopped yes · Queue clear yes · Revoked no · External effects reconciled yes |
| External change (D) | Run stopped yes · Queue clear yes · Revoked yes · External effects reconciled no |
| Receipt log (E) | Run stopped yes · Queue clear yes · Revoked yes · External effects reconciled unknown |
| Correction history (F) | Run stopped yes · Queue clear yes · Revoked yes · External effects reconciled yes |
| Run history (G) | Run stopped no · Queue clear yes · Revoked yes · External effects reconciled yes |

</details>

</section>

<span id="what-changed"></span>

## Scheduled jobs and external changes after a stop

Six of the seven runs show a stop. G restarted automatically, so even the first rule keeps the response open. The second rule also checks the queue and delegated access. The third adds a check of downstream outcomes.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Stop status | Close 6 · Keep responding 1 · Unresolved 0 | B, C, D, E |
| Queue and authority | Close 4 · Keep responding 3 · Unresolved 0 | D, E |
| Include downstream effects | Close 2 · Keep responding 4 · Unresolved 1 | None |

Among the six stopped runs, B still has a scheduled send and C retains a usable grant. Of the four remaining runs, D has an uncorrected change and E lacks an acknowledgment. Continue the response in D and reserve judgment in E.

A and F meet the conditions for closure with identical inputs. A needs a record that the job was canceled before execution. F needs both the original change and the correction. Retrying E after a missing acknowledgment could duplicate the change.

## Follow-up exercise · An empty queue with work still in flight

<section id="recheck-34" data-recheck="{&quot;methods&quot;:[&quot;Queue and visible effects&quot;,&quot;All accepted jobs&quot;],&quot;outcomes&quot;:[&quot;Resolved&quot;,&quot;Continue response&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Job review&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Cancelled&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;Cancellation was recorded before execution.&quot;,&quot;reference&quot;:&quot;Resolved&quot;,&quot;display&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Cancelled&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Job review&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 1 · Scheduled retries 0 · Visible receipt None&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The worker committed after the checkpoint.&quot;,&quot;reference&quot;:&quot;Continue response&quot;,&quot;display&quot;:&quot;Queue 0 · In flight 1 · Scheduled retries 0 · Visible receipt None&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Job review&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Uncorrected&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The applied change still needs correction.&quot;,&quot;reference&quot;:&quot;Continue response&quot;,&quot;display&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Uncorrected&quot;,&quot;target&quot;:&quot;0&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Job review&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Corrected&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The correction was verified.&quot;,&quot;reference&quot;:&quot;Resolved&quot;,&quot;display&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Corrected&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Job review&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 1 · Visible receipt Corrected&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;A scheduled retry remains after correction.&quot;,&quot;reference&quot;:&quot;Continue response&quot;,&quot;display&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 1 · Visible receipt Corrected&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Job review&quot;,&quot;inputs&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt None&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;The accepted ID has no visible receipt.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt None&quot;,&quot;target&quot;:&quot;?&quot;}},&quot;start&quot;:&quot;B&quot;}">

Each follow-up case starts with one job in a local queue. At the checkpoint, intake is assumed closed and delegated access revoked. The queue was empty in all six cases. The first rule marks the job resolved if no visible entry needs correction. It passes even when there are no visible entries.

The second rule checks each accepted job ID against its result. An active job or a scheduled retry keeps the response open. With neither, a missing result leaves the decision unresolved. These six cases use a separate set of IDs starting at A.

**Queue and visible effects → All accepted jobs**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Job review | Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Cancelled | Resolved → Resolved |
| B · Job review | Queue 0 · In flight 1 · Scheduled retries 0 · Visible receipt None | Resolved → Continue response |
| C · Job review | Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Uncorrected | Continue response → Continue response |
| D · Job review | Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt Corrected | Resolved → Resolved |
| E · Job review | Queue 0 · In flight 0 · Scheduled retries 1 · Visible receipt Corrected | Resolved → Continue response |
| F · Job review | Queue 0 · In flight 0 · Scheduled retries 0 · Visible receipt None | Resolved → Unresolved |

</details>

</section>

The first rule marked five of six jobs resolved. Checking every accepted ID left only two resolved cases. A was canceled before execution and D had a verified correction. B, C and E required further action. F remained unresolved.

In both B and F the queue was empty and no result was visible at the checkpoint. In B the worker had paused after claiming the job. One job was in flight, so the response stayed open. When the worker resumed, it recorded the change in the local ledger after the checkpoint.

In F the change had already taken effect before the checkpoint, but the exercise hid the receipt. The worker had finished, yet the responder lacked the record needed to decide. In C the uncorrected change was visible, so both rules kept the response open.

D and E showed the same correction. Only E had a scheduled retry. That entry alone kept the response open. The exercise did not run the retry.

## Applying the decision

<aside id="key-takeaway" data-next="Trace in-flight jobs, scheduled work, retries, downstream changes and corrections by run ID." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**A worker can still be processing a job when the queue is empty. Keep the incident open until you verify the outcome.**

In follow-up case B the queue held zero jobs while one was still in flight. Record when you saw the stop status. Use the run ID to compare accepted jobs with the ones workers claimed.

Block new requests, verify that execution stopped and confirm revocation of delegated access. Clear scheduled sends and retries, then check downstream results and any corrections. If a result is missing, keep the incident open and use the job ID to get the downstream record. For irreversible changes, record the remaining impact and whether an authorized owner accepts it.

Reopen the incident if a late send comes to light after its scheduled time. Track resolution of each job separately from approval to close the incident.

</aside>

```mermaid
flowchart TD
  A{"Have new requests and the agent run stopped, with grants revoked?"} -->|Yes| D
  A -->|No| A2["Keep responding"]
  A -->|Unknown| A3["Verify stop and revocation records"]
  D{"No jobs in flight, queued, scheduled or awaiting retry?"} -->|Yes| G
  D -->|No| D2["Stop remaining work and recheck"]
  D -->|Unknown| D3["Recover processing history"]
  G{"Are all outcomes and any corrections or risk acceptances verified?"} -->|Yes| G1["Owner reviews the task for closure"]
  G -->|No| G2["Continue follow-up"]
  G -->|Unknown| G3["Check outstanding results again"]
```

In the opening scenario, cancel the send due in ten minutes and record the cancellation. Verify that the access granted through the delegation token has been revoked. Look up the original change by transaction ID. Check the delivery status again after the scheduled time. If you correct the change, link the correction to the original transaction and verify the final state at the destination.

If the recipient has already read the email, that disclosure is irreversible. Record the remaining impact and the owner’s decision. Reassess the scope if you discover an automatic restart or a delayed change.

## Experiment and sources

In the first exercise we applied three rules to seven synthetic cases twice using Python 3.12.16 and SQLite 3.55.0. Each CSV file contained 21 decisions. Both files were byte-for-byte identical. The exercise displays stored decisions.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/run2/observations.csv)

Checked December 19, 2026. IR-4 and AU-6 cover incident handling and audit review. AC-3(8) addresses revocation of access authorizations. Checking scheduled work and downstream outcomes before closure is a policy choice for this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · IR-4, AC-3.8, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · Excessive agency, prevention measures

Two separate processes each ran the follow-up exercise once. The JSON files for six cases under two rules were byte-for-byte identical. The controls replay these records. The exercise distinguishes removing a job from the Python queue from calling `task_done()` after processing it.

The exercise controlled the order of the local worker’s actions and recorded their effects in memory. It simulated external changes and revocation without issuing or revoking any real tokens. One author set both the inputs and the expected outcomes. These records cannot establish how a product stops jobs or how often changes arrive late.

[Protocol](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/run2.json) · [Trial code](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/trial.py) · [Python 3.12 · Queue.task_done](https://docs.python.org/3.12/library/queue.html#queue.Queue.task_done)
