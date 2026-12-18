---
title: Security
description: Decide which data transfers to investigate and where to check approval before dispatch. Compare synthetic receipts across three routes.
translatedFrom: ba283f435be4bda5b73937e2bc78d77bf3ba94f3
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
- [What can a successful sign-in tell you about account takeover?](../security-detection/03-after-sign-in/#decision-09)
- [When should you correlate events instead of using one alert?](../security-detection/04-event-link/#decision-08)
- [Does cutting false alarms make a rule better?](../security-detection/05-alert-exceptions/#decision-10)
- [Do more ATT&CK mappings mean broader detection coverage?](../security-detection/06-technique-evidence/#decision-16)

### [Security architecture](./architecture/)

- [Should a security outage stop the business?](./architecture/04-outage-policy/#decision-13)
- [When should you block an action and when should you investigate?](./architecture/05-intervene/#decision-20)

### [Identity and access](./identity/)

- [Does disabling an account cut off access immediately?](./identity/01-account-cutoff/#decision-04)
- [How do you verify least privilege?](./identity/02-needed-rights/#decision-15)

### [Data loss from inside the organization](./data-loss/)

- [Does permission to read include permission to send?](./data-loss/01-read-vs-send/#decision-05)
- [Is watching for large downloads enough?](./data-loss/02-small-exports/#decision-11)
- [Why block a file that was already approved?](./data-loss/03-changed-file/#decision-14)

### [Control assessment](./assurance/)

- [Does a configured policy prove that a control worked?](./assurance/01-enforcement-proof/#decision-06)
- [How do you know security logs are arriving?](./assurance/02-log-receipts/#decision-12)
- [Can you trust a 95% detection rate?](./assurance/03-denominator/#decision-17)

### [AI agent security](./agents/)

- [Should an AI agent be allowed to do everything its user can?](./agents/01-agent-scope/#decision-07)
- [How far should an agent trust a document it reads?](./agents/02-document-boundary/#decision-18)
- [Can you trust an agent action after human approval?](./agents/03-approval-drift/#decision-19)

## Implementing controls in Elastic Stack

See [Security and access control](../access/) for permissions and audit logs, and [Alerting design](../detection/) for rule execution and notification delivery.
