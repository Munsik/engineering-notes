---
title: "Should you protect the most critical server first?"
description: "Approval can expire after a file leaves the ledger. Check where each sender can stop a transfer and which jobs reach the receiver without passing through the shared service."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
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
tags: [protection, access]
measuredVersions: []
lastReviewed: '2026-12-27'
---

One server holds the transaction ledger. Another service sends transaction records outside the organization. This quarter you can add one more approval check. Where would you put it?

Follow one scheduled export through the queue. Compare the approval at two points, when the records are retrieved and when they are about to leave.

- **09:01** An approved export request arrives.
- **09:02** The ledger releases the records while approval is still valid.
- **09:10** Approval expires.
- **09:11** The job reaches the front of the queue.

**Can the operator send the records now?** If approval at intake guarantees processing, yes. If approval must still be valid when the transfer starts, the operator must stop the job. The ledger released the same records at the same time under either policy.

Under the second policy, I would look for **the last point where someone can stop the transfer**. Two jobs scheduled for the same time can go through different senders.

[Try the nine jobs](#placement-lab) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · Nine synthetic jobs. Two processes on one host exchanged job metadata over HTTP. Times and failures were inputs. [Code and inputs](https://github.com/Munsik/engineering-notes/tree/8fb71d5b2314791b4e0e1039026b6b33414fe7df/labs/security/architecture/01-control-placement)

<span id="where-do-the-records-go-after-extraction"></span>

## Delivery paths after extraction

Staff can send records from the export screen or schedule a batch job. Both use a shared transfer service. A direct integration with another system has its own sender.

```mermaid
flowchart TD
  L["Extract ledger records"] --> D["Screen (D)"]
  L --> B["Scheduled batch (B)"]
  L --> P["Direct integration (P)"]
  D --> S["Shared transfer service"]
  B --> S
  S --> R["Receiver"]
  P --> R
```

Each arrow shows a possible route. To find out whether a particular job arrived, match the sender's log to a receipt number at the destination. Finding out who opened the records after delivery takes separate evidence.

<span id="where-would-you-add-one-more-check"></span>

## Placement of a second check

<section id="placement-lab">

**Exercise · How many expired jobs will reach the receiver?**

Every request needs approval at intake. For these nine jobs, approval must also be valid at dispatch. **Deny a job at 09:10 or later.** If the approval lookup fails before then, hold the job.

Screen and batch jobs go through the **shared service**. The **direct integration** sends separately. Only the last request arrived at 09:10. The other eight arrived at 09:01 and the ledger released their records at 09:02.

| Job | Due | Approval |
| --- | --- | --- |
| Screen D1 | 09:03 | Valid |
| Batch B1 | 09:09 | Valid |
| Direct P1 | 09:09 | Valid |
| Screen D2 | 09:10 | Expired at dispatch |
| Batch B2 | 09:11 | Expired at dispatch |
| Direct P2 | 09:11 | Expired at dispatch |
| Batch B3 | 09:09 | Lookup unavailable at dispatch |
| Direct P3 | 09:09 | Lookup unavailable at dispatch |
| Screen D3 | 09:12 | Expired at intake |

Start with a recheck at the shared service alone. Predict how many of the four expired jobs will arrive. In the results, expand **batch job B2 and direct job P2**, both due at 09:11. Compare the recheck times and new receipt numbers. Then compare the direct sender alone with both senders together.

<div data-controls class="not-content" data-pagefind-ignore>Enable JavaScript to explore the recorded runs. You can also compare the results in the table below.</div>

</section>

<span id="why-did-the-two-jobs-due-at-0911-have-different-outcomes"></span>

### Two different outcomes at 09:11

**Only the shared service rechecked approval in this run.** Approval for B2 and P2 expired at 09:10. At 09:11 the shared service denied batch job B2. The direct sender relied on the intake approval and sent P2. The receiver saved it under **receipt 27**.

The receiver also saved **direct job P3** as receipt 28. At 09:09 there was still time left, but the approval lookup was unavailable. We know the sender sent a job it should have held. We cannot tell whether anyone had revoked approval. The security analyst should check the approval history first.

<span id="how-many-jobs-arrived-under-each-configuration"></span>

### Deliveries by configuration

Every configuration checks approval at intake. The table counts new records at the receiver. The target is **all three valid jobs, none of the four expired jobs and neither of the two jobs with an unavailable lookup**.

| Extra check | Valid (3) | Expired (4) | Lookup unavailable (2) |
| --- | ---: | ---: | ---: |
| None | 3 | 3 | 2 |
| At extraction | 3 | 3 | 2 |
| Screen only | 3 | 2 | 2 |
| Shared service | 3 | 1 | 1 |
| Direct only | 3 | 2 | 1 |
| Shared and direct | 3 | 0 | 0 |

- **Why did only three expired jobs arrive with intake checks alone?** Screen job D3 arrived for approval at 09:10 and failed immediately. Checking again at extraction did nothing for the other three. All three were still valid at 09:02.
- **What if only the screen changes?** The sender also denies screen job D2 at 09:10. Batch and direct jobs follow their original routes.
- **What if you can change only one sender?** The shared service alone denies D2 and B2 and holds B3. The direct sender alone denies P2 and holds P3, but D2, B2 and B3 reach the receiver.

With intake alone, five jobs arrived that should have been denied or held. The shared check prevented **three** of those deliveries. The direct check prevented **two**. Counting only expired jobs gives two versus one. The mix of cases determines that difference. These counts cannot tell us the likelihood or cost of a real incident.

<span id="what-if-even-one-delivery-is-unacceptable"></span>

## Routes with no tolerance for unauthorized delivery

For these nine jobs, I would start with the shared service if the cost of a change, harm per delivery and disruption to legitimate work were comparable. Now suppose **only direct job P2 carries records that identify individuals**. The other routes carry aggregates, and the organization cannot accept even one such disclosure.

I would fix or suspend the direct integration first. Selecting this assumption in the exercise leaves every receipt unchanged. What changes is which outcome the business can accept. Resuming the entire workflow after fixing one sender requires someone with authority to accept the remaining risk.

```mermaid
flowchart TD
  A{"Must we prevent extraction?"} -->|Yes| B["Check access at the ledger"]
  A -->|No| C{"Must approval hold at dispatch?"}
  C -->|No| D["Review intake terms and allowed changes"]
  C -->|Yes| E{"Is one delivery unacceptable on any route?"}
  C -->|Unknown| H["Ask the owner when approval must be valid"]
  E -->|Yes| F["Control or suspend that route first"]
  E -->|No| G["Compare harm, cost and disruption"]
```

If the policy is unclear, ask the business owner when approval must be valid. The rule here is clear. A failed lookup at dispatch requires a hold. **When only the shared service rechecked approval**, B3 went on hold and P3 reached the receiver as receipt 28. **When both senders rechecked approval**, B3 and P3 both went on hold.

If the goal is to prevent extraction itself, dispatch is already too late. The experiment also changed both the location and the time of the check. A ledger that can stop all three routes just before dispatch would be another candidate. We did not test that design.

<span id="what-if-the-approval-expires-or-the-file-changes-after-the-check"></span>

## Expiry and file changes between check and dispatch

We ran three jobs separately from the original nine. Approval covers only version v1. Each number identifies a new record at the receiver.

| Job | Early check | Check at dispatch |
| --- | --- | --- |
| Expiry (E) · check at 09:09, send at 09:10 | 38 | Denied on expiry |
| File change (V) · check v1 at 09:08, attempt v2 at 09:09 | 39 | Denied on version mismatch |
| Extension (X) · valid until 09:12, send at 09:10 | 40 | 41 |

A blanket cutoff at 09:10 would block the legitimate extension (X). Check the expiry and approved file for each job. The file change test (V) compared only version labels. If someone can overwrite a file under the same version, compare the contents too. This test also leaves open the possibility of a change between the final check and the send.

<span id="can-you-retry-as-soon-as-service-returns"></span>

## Retry conditions after recovery

**If a lookup failure put a job on hold**, verify the expiry and what the approval covers before retrying. Batch job H went on hold at 09:08. With recovery at 09:09, reusing the approval yielded receipt 42 and rechecking yielded receipt 43. With recovery at 09:10, only reuse produced a receipt, number 44. A fresh check denied the expired job.

**If a send gets no response**, check the destination first. At 09:08 we dropped the response just after the receiver saved batch job R. The first receipt numbers below come from the receiver’s log. At 09:09 the sender, still unsure of the outcome, retried through the direct integration.

| Receiver matched on | First receipt | Retry response | Records saved |
| --- | --- | --- | ---: |
| Job ID and route | 45 | 46 | 2 |
| Same job ID across routes | 47 | 47 | 1 |

In the second configuration the receiver returned the original number. A single database enforced uniqueness for the job ID within that trial. Separate receivers or IDs reused for different jobs fall outside this result. Avoid automatic retries unless you know the first request had no effect or repeating it has the same effect. Look up the receipt by job ID first.

**If the shared service went down**, check the valid jobs too. In a separate outage test only direct job P1 arrived out of three valid jobs. The service held screen job D1 and batch job B1. When it came back at 09:11, both had expired and were denied.

<span id="what-should-you-check-in-your-own-organization"></span>

## Checks for your own environment

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**A check at the shared service stops expired scheduled sends but cannot stop direct exports.** Scheduled jobs go through the shared service. The direct integration sends straight to the receiver.

First, match the sender’s job IDs to the receiver’s receipts. Approval must still be valid at dispatch in this exercise. Two approvals expired at 09:10. At 09:11 the shared service rejected scheduled job B2. The receiver stored direct job P2 as receipt 27.

If even one delivery like P2 is unacceptable, suspend the direct integration and recheck approval just before dispatch. If the harm per delivery, cost of change and disruption are similar, test the shared service first. Compared with checking only at intake, the shared service stopped two more of the four expired jobs. A check on the direct route alone stopped one more.

After adding checks at both points, repeat the test before resuming exports. All three valid jobs should arrive. None of the four expired jobs or the two with failed approval lookups should arrive.

</aside>

Pick a recent export request and trace it with three people.

1. Ask the **business owner** how long approval must last. Agree on how to renew expired approvals and which routes cannot tolerate a single unauthorized delivery.
2. With the **transfer operator**, follow the job ID through scheduled transfers, direct integrations and retries. Identify who can still stop each route just before dispatch.
3. Have the **security analyst** match the approval ID, file version and each attempt to the destination's receipt number. If the outcome is uncertain, inspect the receiver's records. If an improper transfer is confirmed, stop further sends and investigate access, sharing and whether copies can be recalled.

After recovery or a change to the routes or approval policy, test valid jobs, expired jobs and failed lookups again. Match the results to the receiver's records.

## Appendix · Environment and sources

On December 19, 2026, we used Python 3.12.16 and SQLite 3.55.0. Two processes on one host exchanged synthetic job metadata over HTTP. Times and failures were inputs. Minute zero in the CSV files means 09:00. Receipt numbers follow test execution order.

We ran the [test plan and reproduction steps](https://github.com/Munsik/engineering-notes/tree/8fb71d5b2314791b4e0e1039026b6b33414fe7df/labs/security/architecture/01-control-placement) twice. Each run produced 77 sender records including denials, holds and retries, and 48 receiver records. Corresponding CSV files were byte-for-byte identical. The exercise replays those records. The totals cannot establish a detection rate.

We checked these sources on December 19, 2026.

- [NIST IR 8286D, 2025 update, section 1, printed page 4](https://nvlpubs.nist.gov/nistpubs/ir/2025/NIST.IR.8286D-upd1.pdf#page=11) discusses asset criticality and information sensitivity. The priority here is a judgment about the fictional workflow.
- [OWASP Transaction Authorization Cheat Sheet, sections 2.6 and 2.8](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) recommends controlling changes to transaction data and tying a final check to execution.
- [RFC 9110, section 9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) covers automatic retries for requests such as the POST in this experiment, where repetition can change the outcome.

[Sender 1](https://github.com/Munsik/engineering-notes/blob/8fb71d5b2314791b4e0e1039026b6b33414fe7df/labs/security/architecture/01-control-placement/run1/sender.csv) · [Receiver 1](https://github.com/Munsik/engineering-notes/blob/8fb71d5b2314791b4e0e1039026b6b33414fe7df/labs/security/architecture/01-control-placement/run1/receiver.csv) · [Sender 2](https://github.com/Munsik/engineering-notes/blob/8fb71d5b2314791b4e0e1039026b6b33414fe7df/labs/security/architecture/01-control-placement/run2/sender.csv) · [Receiver 2](https://github.com/Munsik/engineering-notes/blob/8fb71d5b2314791b4e0e1039026b6b33414fe7df/labs/security/architecture/01-control-placement/run2/receiver.csv)
