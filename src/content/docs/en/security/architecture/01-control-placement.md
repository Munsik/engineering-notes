---
title: "Should you protect the most critical server first?"
description: "Choose where to recheck export approval after a job leaves the ledger. Compare receipts across three routes and see when the direct integration takes priority."
translatedFrom: 790bb6d0a1c384891b4e3736718a769591920461
head:
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/control-placement/replay.mjs
  - tag: link
    attrs:
      rel: stylesheet
      href: /engineering-notes/labs/control-placement/lab.css
sidebar:
  label: 01. Where to check export approval
  order: 1
related:
  - security-detection/01-what-to-detect
  - access/03-audit-log
---

A request to export transaction records arrived at 9:01 a.m. Approval was still valid when the ledger released the records at 9:02. The job reached the front of the queue at 9:11. Approval expired at 9:10.

You can change one component this quarter. Where would you add an approval check? The ledger database, the transfer service shared by the desk and batch jobs, or a separate direct integration?

**If approval must hold at dispatch and the routes have comparable change costs, harm per incident and disruption to legitimate work, I would start with the shared transfer service in this example.** The job above could still get through. It depends on the route.

[Try the exercise](#placement-lab) · [Inputs and code](https://github.com/Munsik/engineering-notes/tree/main/labs/security/architecture/01-control-placement)

:::note[Scope]
On December 19, 2026, two processes on one host exchanged synthetic job metadata over HTTP using Python 3.12.16 and SQLite 3.55.0. Times and failures were inputs. The test confirmed what the receiver stored. It did not measure whether anyone read a file or suffered harm.
:::

## Who owns the job after extraction

The ledger owner controls who can read transaction records. Once the job enters the queue, the transfer operator controls when it runs. Ask the business owner which commitment applies.

- **Approval at intake guarantees processing.** Rejecting a job because its grant expired in the queue would interrupt legitimate work.
- **Approval must still hold at dispatch.** The operator needs a way to stop the job then. The experiment uses this policy. Hold a job if the lookup fails. Deny it if approval has expired or the version differs from the approved one.

[Section 1, printed page 4 of NIST IR 8286D, February 2025 update](https://nvlpubs.nist.gov/nistpubs/ir/2025/NIST.IR.8286D-upd1.pdf#page=11) explains how to assess the criticality of business assets and the sensitivity of information. I choose the location based on the outcome the business wants to prevent. If **extracting the original records without permission** is itself the harm, I would check at the ledger first. By dispatch the records have already left the ledger.

```mermaid
flowchart TD
  L["Ledger export"] --> D["D · Desk"]
  L --> B["B · Batch"]
  L --> P["P · Direct"]
  D --> S["Shared transfer service"]
  B --> S
  S --> R["Receiver records"]
  P --> R
```

The arrows show possible routes. To reconstruct the actual route, connect the approval reference and data version to the job ID, each dispatch attempt and the receiver's receipt number. Here each job has fixed grant terms. The configuration and job ID link the sender and receiver records. Receipt numbers follow test execution order, so use the minute field for the business timeline.

## Choosing one place to intervene

Suppose a check in the shared service stops every expired job. One receipt after expiry would disprove that claim. We also need all three legitimate jobs to arrive.

Predict how many expired jobs will arrive. Expand **P2 and B2** in the results. Both have the same timing. Switch to “Direct only” and compare which job reaches the receiver.

<div id="placement-lab" class="not-content" data-pagefind-ignore>Enable JavaScript to replay matching records from both runs. The table below also shows the results.</div>

### Nine jobs under six configurations

Minutes start at 9 a.m. The grant is valid from minute 0 up to but excluding minute 10. All configurations check at intake. The ledger rechecks at minute 2. Each dispatch check runs immediately before sending. Each cell counts **new records stored by the receiver**. All normal jobs should arrive. The other two columns should be zero.

| Additional check | Normal (3) | Expired (4) | Lookup unavailable (2) |
| --- | ---: | ---: | ---: |
| None | 3 | 3 | 2 |
| Ledger extraction | 3 | 3 | 2 |
| Desk only | 3 | 2 | 2 |
| Shared service | 3 | 1 | 1 |
| Direct only | 3 | 2 | 1 |
| Shared and direct | 3 | 0 | 0 |

One of the four expired jobs, D3, arrived at intake at minute 10. Every configuration denied it there. D2 was due at minute 10, B2 and P2 at minute 11. All three still had approval at extraction at minute 2. Both placement and timing changed. If the ledger can veto every dispatch at the last moment, compare it as another candidate. This experiment did not test that design.

The shared service denied D2 and B2 and held B3 when its lookup failed. The direct integration skipped that check. **P2 received receipt 27 and P3 received receipt 28.** P2 had expired. P3 was still within its time window, but the sender could not verify approval. Treating both as confirmed unauthorized exports would give the analyst a misleading starting point.

Checking only the direct integration stopped P2 and P3 but left D2, B2 and B3. Relative to intake alone, the shared check prevented three receipts that policy required us to deny or hold. The direct check prevented two. This counts policy exceptions, giving each job equal weight. A failed lookup has a different meaning from a known expiry. If only expiry matters, the reduction is two versus one. The mix of test cases determines the difference. It tells us neither traffic volumes nor incident probabilities.

### When the priority changes

Select “Assume that any P2 receipt is unacceptable.” Suppose only the direct integration carries raw identifiers and the other routes carry aggregates. Under that policy I would fix or suspend the direct integration first. If nobody has authority to accept the remaining exposure, changing one component is insufficient grounds to resume all transfers.

```mermaid
flowchart TD
  A{"Must extraction itself stop?"} -->|Yes| B["Check access at the ledger"]
  A -->|No| C{"Approval required at dispatch?"}
  C -->|No| D["Review intake terms and changes"]
  C -->|Yes| E{"Any intolerable exposure?"}
  E -->|Yes| F["Control or suspend that route first"]
  E -->|No| G["Compare harm, cost and disruption"]
```

## What changed after the check

[Sections 2.6 and 2.8 of the OWASP Transaction Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) recommend protecting transaction details from modification and tying the final authorization check to execution. Three additional jobs apply that guidance to exports, separate from the nine above.

| Job | Early check | Dispatch check |
| --- | --- | --- |
| E · checked at 9, sent at 10 | Receipt 38 | Denied, expired |
| V · checked v1 at 8, attempted v2 at 9 | Receipt 39 | Denied, wrong version |
| X · extension until 12, sent at 10 | Receipt 40 | Receipt 41 |

X catches an implementation that would block everything at minute 10. V changes only the version label. If a file can change under the same version, compare the approved content with the content about to leave. The test provides no guarantee against changes between the final check and the actual send.

## Held jobs and missing responses

A failed lookup put H on hold at minute 8. When the lookup recovered at 9, both reusing the intake decision and rechecking allowed delivery. **At minute 10**, only the sender that reused approval produced a receipt, number 44. On recovery, the operator needs to check the remaining approval window and target version for each held job.

R followed a different path. The receiver committed the batch request and deliberately closed the connection without replying. The sender alone could not determine the outcome. We retried the same job through the direct integration.

| Receiver's deduplication key | First receipt | Retry acknowledgement | Rows stored |
| --- | --- | --- | ---: |
| Job ID plus route | 45 | 46 | 2 |
| Same job ID across routes | 47 | 47 | 1 |

A unique constraint in one SQLite table prevented a second insertion under the same key. This does not cover separate receivers or reused job IDs. Following [RFC 9110 section 9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2), I would avoid automatically retrying this POST unless repeating it has the same effect or there is evidence that the original request was never applied. First ask the receiver for the receipt associated with the job ID.

### Conditions for resuming work

In a separate outage test, only direct job P1 arrived out of the three normal jobs. The simulation held desk job D1 and batch job B1. Both had expired when service resumed at minute 11 and were denied. The three normal deliveries in the first table depend on service availability.

1. The transfer operator separates pending jobs from jobs with an unknown outcome. If a transfer already arrived, stop further sends and investigate recipients, access, sharing and whether existing copies can be recovered.
2. The business owner decides whether to renew expired approvals and who can accept the remaining exposure. If receipt evidence is missing, the analyst checks the receiver's ledger and job history.
3. After recovery, the service owner reruns normal, expired and failed-lookup cases and reconciles receipts. Repeat the test whenever a route or approval policy changes.

**When the routes have comparable costs, consequences and availability requirements, I would start with the shared service for these nine jobs.** If the direct integration presents unacceptable harm, suspend it first. In either case, check what still reaches the receiver before choosing the next change.

## Reproduce the results

We ran the [plan and code](https://github.com/Munsik/engineering-notes/tree/main/labs/security/architecture/01-control-placement) twice from scratch. Each run logged 77 attempts, including denials, holds and repeated inputs, and 48 receiver rows. Corresponding CSV files matched byte for byte. These totals do not measure detection rates.

[Sender 1](https://github.com/Munsik/engineering-notes/blob/main/labs/security/architecture/01-control-placement/run1/sender.csv) · [Receiver 1](https://github.com/Munsik/engineering-notes/blob/main/labs/security/architecture/01-control-placement/run1/receiver.csv) · [Sender 2](https://github.com/Munsik/engineering-notes/blob/main/labs/security/architecture/01-control-placement/run2/sender.csv) · [Receiver 2](https://github.com/Munsik/engineering-notes/blob/main/labs/security/architecture/01-control-placement/run2/receiver.csv)
