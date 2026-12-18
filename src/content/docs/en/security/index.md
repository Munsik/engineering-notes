---
title: Security
description: Decide which data transfers to investigate and where to check approval before dispatch. Compare synthetic receipts across three routes.
translatedFrom: 5d41c848217e79ca4620d513ea39cee42bd38620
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
- [When does a detection rule need a new test?](../security-detection/07-rule-lifetime/#decision-31)

### [Security architecture](./architecture/)

- [What does a second security control actually add?](./architecture/02-second-control/#decision-21)
- [What does network segmentation protect?](./architecture/03-network-boundary/#decision-22)
- [Should a security outage stop the business?](./architecture/04-outage-policy/#decision-13)
- [When should you block an action and when should you investigate?](./architecture/05-intervene/#decision-20)
- [Does a successful backup mean you can recover?](./architecture/06-restore-test/#decision-35)

### [Identity and access](./identity/)

- [Does disabling an account cut off access immediately?](./identity/01-account-cutoff/#decision-04)
- [How do you verify least privilege?](./identity/02-needed-rights/#decision-15)
- [Can two legitimate roles create a conflict?](./identity/03-combined-roles/#decision-23)
- [Who is accountable for a service account?](./identity/04-service-owner/#decision-24)
- [Does temporary admin access actually expire?](./identity/05-temporary-admin/#decision-25)

### [Data loss from inside the organization](./data-loss/)

- [Does permission to read include permission to send?](./data-loss/01-read-vs-send/#decision-05)
- [Is watching for large downloads enough?](./data-loss/02-small-exports/#decision-11)
- [Why block a file that was already approved?](./data-loss/03-changed-file/#decision-14)
- [Does a successful transfer prove a data leak?](./data-loss/04-receipt-evidence/#decision-26)
- [How should you investigate a transfer during an employee’s notice period?](./data-loss/05-handover/#decision-27)
- [Is revoking access enough after a file has been shared?](./data-loss/06-existing-copies/#decision-33)

### [Control assessment](./assurance/)

- [Does a configured policy prove that a control worked?](./assurance/01-enforcement-proof/#decision-06)
- [How do you know security logs are arriving?](./assurance/02-log-receipts/#decision-12)
- [Can you trust a 95% detection rate?](./assurance/03-denominator/#decision-17)
- [Do two security systems detecting the same threat make you safer?](./assurance/04-joint-misses/#decision-28)
- [When does a security exception become a risk?](./assurance/05-exception-expiry/#decision-32)
- [How can you demonstrate that a control worked last quarter?](./assurance/06-quarter-evidence/#decision-36)

### [AI agent security](./agents/)

- [Should an AI agent be allowed to do everything its user can?](./agents/01-agent-scope/#decision-07)
- [How far should an agent trust a document it reads?](./agents/02-document-boundary/#decision-18)
- [Can you trust an agent action after human approval?](./agents/03-approval-drift/#decision-19)
- [How should agents pass authority to one another?](./agents/04-delegation-chain/#decision-29)
- [How far can you trace an AI agent’s work?](./agents/05-trace-outcomes/#decision-30)
- [Does stopping an agent stop work already in progress?](./agents/06-agent-stop/#decision-34)

## Implementing controls in Elastic Stack

See [Security and access control](../access/) for permissions and audit logs, and [Alerting design](../detection/) for rule execution and notification delivery.
