---
title: "Should a security outage stop the business?"
description: "Decide which reads may continue and which payments must wait during an approval outage."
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
  label: "04. Payments during outages"
  order: 4
related:
  - security/architecture/01-control-placement
  - security/assurance/01-enforcement-proof
tags: [incidents, protection]
measuredVersions: []
lastReviewed: '2026-12-27'
---

A customer wants to check a balance and the treasury team has requested a payment. The approval service is down. Which task can continue? When service returns, which records can show whether the payment already went through?

[Try the cases](#decision-13) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · This exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/plan.json).

## Conditions for the exercise

<section id="decision-13" data-reasons="{&quot;A&quot;:&quot;The approval service authorized the payment.&quot;,&quot;B&quot;:&quot;Valid fallback evidence permits a balance check only.&quot;,&quot;C&quot;:&quot;A balance check cannot authorize payment. Wait for the approval service and check again.&quot;,&quot;D&quot;:&quot;The fallback has expired. Wait for valid evidence.&quot;,&quot;E&quot;:&quot;After recovery the service explicitly denied the payment.&quot;,&quot;F&quot;:&quot;A fresh approval is available. Check for a prior payment before proceeding.&quot;,&quot;G&quot;:&quot;Recover the record showing whether the fallback is valid.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;]}" data-methods="[&quot;Allow during outage&quot;, &quot;Deny during outage&quot;, &quot;Limited fallback&quot;]" data-outcomes="[&quot;Proceed&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="2">

**Did the approval service deny the request or fail to respond?**

When the service responds, follow its approval or denial. During a confirmed outage, this policy permits a fallback only for a preapproved balance check. Verify that the evidence covers the requested view and is still valid. Hold payments and keep them on a list for review after recovery.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Payment request (A) | Service available yes · Approved yes · Payment · Fallback valid no |
| Balance view (B) | Service available no · Approved unknown · Balance check · Fallback valid yes |
| Queued payment (C) | Service available no · Approved unknown · Payment · Fallback valid yes |
| Fallback check (D) | Service available no · Approved unknown · Balance check · Fallback valid no |
| Payment after recovery (E) | Service available yes · Approved no · Payment · Fallback valid yes |
| Resubmitted payment (F) | Service available yes · Approved yes · Payment · Fallback valid no |
| Evidence check (G) | Service available no · Approved unknown · Balance check · Fallback valid unknown |

</details>

</section>

<span id="what-changed"></span>

## Balance checks and payments during an outage

In B and C the approval service is down and the fallback evidence is valid. Only the task changes across the four inputs. B is a balance check and C is a payment.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Allow during outage | Proceed 6 · Deny 1 · Unresolved 0 | C, D, G |
| Deny during outage | Proceed 2 · Deny 5 · Unresolved 0 | B, C, D, G |
| Limited fallback | Proceed 3 · Deny 1 · Unresolved 3 | None |

Allowing everything during an outage marks payment C as ready to proceed. Denying everything blocks balance check B and turns three holds (C, D and G) into denials. With the limited exception, expired evidence in D and missing evidence in G both leave the read on hold. If new evidence arrives, evaluate a fresh read request. Do not resume a held read automatically.

Ordinary payment A and reapproved payment F have identical inputs. In E, the service denies payment after recovery, and valid fallback evidence cannot override that decision. Expiry in E is part of the scenario. The table shows the denial but has no timestamps to establish expiry.

### When approval and the payment ledger disagree

A separate simulation sent 6 balance checks and 8 payment attempts to a local service. Each payment could store one marker per request ID. No money moved. We applied the allow-all outage rule and a procedure following the diagram below to the same 14 attempts.

The allow-all rule disagreed with policy on 5 decisions. Including storage, immediate replies and late replies brought the count to 8 attempts. P1.1 stored a marker during the outage. The receipt arrived when the service denied P1.2 after recovery.

The ordered procedure matched all 14 policy decisions. One attempt still left the wrong entry in the ledger.

- The procedure held P2 during the outage and first recorded it on approval at P2.2. The allow-all rule had already recorded the same ID before approval at P2.1.
- P3.2 found the existing ID and wrote no second marker. The receipt for P3.1 arrived late.
- In P4.1 we deliberately changed the ID at storage. The ledger contained P2, P3 and Q4 in place of P2, P3 and P4. Both lists had three entries.

## Applying the decision

<aside id="key-takeaway" data-next="Check the fallback scope and expiry. After recovery, verify approval and check for duplicates before releasing payments." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**During an approval outage, the exception depends on the task. Allow only balance checks with valid fallback evidence and hold payments.**

First check which tasks the evidence covers and when it expires. Both requests have valid evidence, but the exception covers the balance check (B) and excludes the payment (C). Hold even a preapproved read if the evidence has expired or its scope or expiry is unknown.

After recovery, use the original payment request ID to reconcile the ledger before and after the outage. Never resend a completed payment. Keep the payment on hold if its status is unclear. For an unpaid request, check current approval again. Proceed only with approval. Record an explicit denial and remove that request from the pending list.

</aside>

```mermaid
flowchart TD
  A{"Did the approval service respond?"} -->|Yes| A1{"Does the reply explicitly allow or deny?"}
  A1 -->|Yes| A4["Apply its allow or deny decision"]
  A1 -->|No| A5["Hold until the decision is known"]
  A -->|No| D
  A -->|Unknown| A3["Hold until service status is known"]
  D{"Is this a balance check with valid fallback proof?"} -->|Yes| D1["Show only the balance"]
  D -->|No| D2["Hold until approval is available"]
  D -->|Unknown| D3["Hold and verify fallback proof"]
```

During the outage, the team handling reads logs when it used the exception, which fields it disclosed and when the evidence expires. End the exception as soon as service returns. Treasury reconciles the pending list with the ledger and checks for late responses. Pause automated retries for suspected duplicates until a reviewer resolves them.

Match the payment ID and the first attempt that wrote it to the approval record. For an incorrect payment, verify the correction and recipient outcome before the owner decides whether to resume. The simulated ledger’s primary key prevented duplicate inserts. We did not test other systems or actual corrections.

If even balance disclosure is unacceptable, hold reads too and notify customers of the delay. The simulated exception ended at expiry. With evidence expiring at logical time 40, the ordered procedure allowed a read at 39 and held reads at 40 and 41. At 42 it honored an online denial despite a later expiry.

The third rule and the diagram’s decision order agreed on the original 7 cases. Of three added cases, only H differed. With the service response status unknown, the rule allowed a balance check based on valid fallback evidence. The ordered procedure waited for confirmation of service status. In I the service responded without an approval decision. We extended the diagram’s procedure to hold in that case. Both approaches held I and allowed J, which changed only the online decision in E to approval.

## Experiment and sources

In the original exercise, each of two runs with Python 3.12.16 and SQLite 3.55.0 recorded 21 decisions across 7 synthetic cases and three rules. The CSV files were byte-for-byte identical. The author chose the cases and expected decisions. The exercise did not measure payment execution, duplicate prevention, queue throughput or customer wait times.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run2/observations.csv)

The follow-up ran on macOS arm64 with Python 3.15.0 and SQLite 3.54.0. The two captures were byte-for-byte identical. Each retry counted as another attempt on the same request. A single departure from the registered predictions, including the deliberate faults, would put the corresponding conclusion on hold. These cases cannot estimate production error rates.

[Follow-up plan](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/PLAN.md) · [Plan in Korean](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/PLAN.ko.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run.py) · [Expected outcomes](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/expected.json) · [Follow-up run 1](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run1/capture.json) · [Follow-up run 2](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run2/capture.json)

Checked December 19, 2026. SC-24 addresses the state to enter and information to preserve for specified failures. CP-2 covers contingency planning for essential functions and recovery. The balance-only exception and payment hold are choices in this scenario.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-24, CP-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
