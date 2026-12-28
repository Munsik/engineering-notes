---
title: "When should you block an action and when should you investigate?"
description: "Check the payment ledger and the stop record. Identify which payments you can still stop and which have settled and need a recovery review."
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
  label: "05. Payment stops and recovery reviews"
  order: 5
related:
  - security/architecture/04-outage-policy
  - security-detection/05-alert-exceptions
tags: [incidents, automation]
measuredVersions: []
lastReviewed: '2026-12-28'
---

Two payments triggered alerts. One is awaiting approval. The other has settled. Which payment, if either, can the analyst count as blocked? What records would support that conclusion?

[Try the cases](#decision-20) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 simulated payment scenarios with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/plan.json).

## Conditions for the exercise

<section id="decision-20" data-reasons="{&quot;A&quot;:&quot;The violation is confirmed and settlement is still pending. Stop payment.&quot;,&quot;B&quot;:&quot;The payment has settled. Verify the outcome and assess recovery options.&quot;,&quot;C&quot;:&quot;The emergency payment is authorized. An alert alone is insufficient to block it.&quot;,&quot;D&quot;:&quot;Hold payment while you recover the missing evidence.&quot;,&quot;E&quot;:&quot;A separate report confirmed a violation while the payment can still be stopped.&quot;,&quot;F&quot;:&quot;The retry repeats a confirmed violation and can still be stopped.&quot;,&quot;G&quot;:&quot;The recovered evidence confirms a legitimate payment.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Alert only&quot;,&quot;Alert and ability to stop&quot;,&quot;Ability to stop and verified violation&quot;]" data-outcomes="[&quot;Reject now&quot;, &quot;No current block&quot;, &quot;Unresolved&quot;]" data-start="1">

**Which payments would this rule reject now?**

Each row shows a payment at one point in time. “Can still block” tells you whether a stop was possible then. In these examples, “no” means the payment had already settled. Under “Violation”, “no” means the payment was verified as legitimate. “Unknown” means evidence was missing.

The policy calls for rejection only when the violation is confirmed and a stop is still possible. Predict the selected rule’s output, then compare the recorded decision with the policy.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Payment review (A) | Alert yes · Can still block yes · Violation yes |
| Payment review (B) | Alert yes · Can still block no · Violation yes |
| Emergency payment (C) | Alert yes · Can still block yes · Violation no |
| Evidence review (D) | Alert yes · Can still block yes · Violation unknown |
| Separate report (E) | Alert no · Can still block yes · Violation yes |
| Retry (F) | Alert yes · Can still block yes · Violation yes |
| Additional evidence (G) | Alert yes · Can still block yes · Violation no |

</details>

</section>

<span id="what-changed"></span>

## The last chance to stop a payment

“No current block” covers both a settled transfer and a legitimate payment that can proceed. “Unresolved” means the payment should wait while the analyst checks the evidence.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Alert only | Reject now 6 · No current block 1 · Unresolved 0 | B, C, D, E, G |
| Alert and ability to stop | Reject now 5 · No current block 2 · Unresolved 0 | C, D, E, G |
| Ability to stop and verified violation | Reject now 3 · No current block 3 · Unresolved 1 | None |

Both A and B triggered alerts and both violations were confirmed. Only A could still be stopped. For B, verify settlement, assess the impact and review recovery options. Check each subsequent payment separately. Ask the authorized operator to stop it if a violation is confirmed and a stop is still possible.

The second rule rejects an authorized emergency payment (C) and misses the violation confirmed by a separate report (E) because no alert fired. The third rule replaces the alert condition with evidence of a violation. Keep D on hold until the evidence confirms a legitimate payment, as in G. F models a retry with the same inputs as A. The seven rows have no payment IDs linking retries or changes in evidence.

### Stop requests and settlement order

A separate test used 10 payment IDs and 38 events, including 12 decision requests, transfers and retries. We replayed the same sequence twice per run, once using alerts alone and once checking the stage and violation in the order shown in the diagram below. Both policies required an authorized operator to apply a stop.

Both P1 and P2 had stop requests at time 10. The stop on P1 took effect at 12, preventing the transfer at 13 and the retry at 14. P2 settled at 11. The entry at 12 marked it for recovery review. The numbers represent simulated time.

The six payments marked for a stop in advance were P1, P2, P4, P7, P8 and P9. The alert rule also stopped six payments. Only P1, P7 and P9 matched the target list. The other three were legitimate.

| Outcome | Alert only | Stage, then violation |
| --- | --- | --- |
| Stops in the ledger | 6 | 4 |
| Missed stops | P2, P4, P8 | P2, P8 |
| Valid payments stopped | P5, P6, P10 | None |

Consider the two payments that followed the settled transfer P3. Using alerts alone let the confirmed violation P4 settle and stopped the valid payment P5. P4 had no recovery review marker either. Checking the stage and evidence stopped only P4 of the two.

In P7 and P8, only the order of events at time 12 changed. The stop came first in P7, preventing settlement. P8 settled first and went to recovery review. When timestamps match, check the sequence in the ledger.

## Applying the decision

<aside id="key-takeaway" data-next="Use the payment ID to verify when the stop took effect and how the payment ended." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**When a payment alert arrives, check the ledger first. Look up the payment ID to see whether you can still stop the transfer.**

If the payment is pending and you have confirmed a violation, ask the authorized operator to stop it immediately. If evidence is missing, hold the payment until you can verify its status and authorization.

Count a payment as blocked only when the stop record for that ID shows when the stop took effect and the ledger confirms that the payment did not settle. P1 met both conditions. P2 settled before the stop took effect, so the request alone did not count.

For settled payments, confirm that the recovery team received the case. Check each follow-up payment separately.

</aside>

```mermaid
flowchart TD
  A{"Can payment still be stopped?"} -->|Yes| D
  A -->|No| A2["Check settlement and recovery options"]
  A -->|Unknown| A3["Verify payment status in the ledger"]
  D{"Is a violation confirmed?"} -->|Yes| D1["Reject now"]
  D -->|No| D2["Proceed with valid payment"]
  D -->|Unknown| D3["Hold until evidence is available"]
```

If the stage is unclear, reconcile the ledger with the provider’s records. In a separate case H, the payment was verified as legitimate, but its stage was unknown. The third rule returned “No current block”. The diagram calls for checking the stage first. That output alone cannot authorize a transfer.

If you lack authority to stop a payment, request an urgent hold from payments operations. In P9, an analyst’s attempt failed before the authorized operator applied the stop. Link retries to the original payment ID. Under the stage and evidence checks, P6 was released after evidence was restored and the retry settled. In P10, the operator discarded a stale request and reassessed the payment under the revised policy.

## Experiment and sources

The first exercise applied three rules to seven cases twice using Python 3.12.16 and SQLite 3.55.0. Each CSV contained 21 decisions. The files were byte-for-byte identical. The table cannot establish whether a stop took effect on A.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/run2/observations.csv)

On December 27, 2026, we ran two separate local SQLite trials. Each covered three boundary cases, including unknown stages, separately from the ten payment IDs. A recovery review marker cannot establish receipt by the recovery team or recovery of funds.

The test ran on Darwin arm64 with Python 3.15.0 and SQLite 3.54.0. The two JSON records were byte-for-byte identical and matched the preregistered predictions. The author chose the synthetic inputs and expected outcomes. The results cannot establish a production stop rate.

[Korean plan](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/PLAN.ko.md) · [English plan](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/PLAN.md) · [Runner and verifier](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/run.py) · [Fixed inputs](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/inputs.json) · [Predictions](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/expected.json) · [Run 1 record](https://github.com/Munsik/engineering-notes/blob/834ac7df60fe2a0f6b3d50c3c3f4a2b7128be6f2/labs/security/architecture/05-06-ledger-checks/run1/capture.json) · [Run 2 record](https://github.com/Munsik/engineering-notes/blob/834ac7df60fe2a0f6b3d50c3c3f4a2b7128be6f2/labs/security/architecture/05-06-ledger-checks/run2/capture.json)

Checked December 19, 2026. We apply incident handling (IR-4) and risk assessment (RA-3) to payments. The provider’s processing state and agreement determine when a payment can still be stopped.

[NIST SP 800-53 Rev. 5 (5.2.0) · IR-4, RA-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
