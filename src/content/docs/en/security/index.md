---
title: Security
description: Decide which data transfers to investigate and where to check approval before dispatch. Compare synthetic receipts across three routes.
translatedFrom: ef89dcfed699dfb8b164178faf425e48b0d481d9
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

## Find an exercise by decision

Each link opens the exercise in its article. Make a prediction from the inputs before comparing the recorded decisions.

### [Security detection engineering](../security-detection/)

- [Does a longer attack path mean greater risk?](../security-detection/02-path-length/#decision-03)
- [When should you correlate events instead of using one alert?](../security-detection/04-event-link/#decision-08)

### [Identity and access](./identity/)

- [Does disabling an account cut off access immediately?](./identity/01-account-cutoff/#decision-04)

### [Data loss from inside the organization](./data-loss/)

- [Does permission to read include permission to send?](./data-loss/01-read-vs-send/#decision-05)

### [Control assessment](./assurance/)

- [Does a configured policy prove that a control worked?](./assurance/01-enforcement-proof/#decision-06)

### [AI agent security](./agents/)

- [Should an AI agent be allowed to do everything its user can?](./agents/01-agent-scope/#decision-07)

## Implementing controls in Elastic Stack

See [Security and access control](../access/) for permissions and audit logs, and [Alerting design](../detection/) for rule execution and notification delivery.
