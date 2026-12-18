---
title: Security
description: Decide which data transfers to investigate and where to check approval before dispatch. Compare synthetic receipts across three routes.
translatedFrom: 790bb6d0a1c384891b4e3736718a769591920461
---

An audit team sends 80,000 approved records to its auditor. A branch employee uploads 20 records to a personal account. Which transfer should trigger an investigation?

The answer depends on who can send the data, where it can go and what the logs can prove. These notes cover decisions you can make with any SIEM.

## [Security detection engineering](../security-detection/)

[What should we detect? Designing SIEM use cases](../security-detection/01-what-to-detect/) follows a compromised contractor account, an employee handling customer data and an AI agent acting outside its delegated task.

| Question | Where to start |
| --- | --- |
| Which action warrants an investigation? | [Choose a use case](../security-detection/01-what-to-detect/) and identify the logs that distinguish it from an approved action. |
| What if an approval record is missing? | [Triage an alert](../security-detection/01-what-to-detect/#triage-lab) and compare a blocked attempt with a completed transfer. |
| Does an extra condition help? | [Compare rules](../security-detection/01-what-to-detect/#rule-lab) and inspect the cases each rule misses. |

Both exercises run in your browser with synthetic data. No cluster or sign-in is required.

## [Security architecture](./architecture/)

An export was approved at intake but expired in the queue. [Choose where to recheck approval](./architecture/01-control-placement/) and [compare receiver records](./architecture/01-control-placement/#placement-lab) for desk, batch and direct transfers.

## Implementing controls in Elastic Stack

See [Security and access control](../access/) for permissions and audit logs, and [Alerting design](../detection/) for rule execution and notification delivery.
