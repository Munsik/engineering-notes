---
title: Security architecture
description: Choose where to stop a transaction along multiple routes. Compare the remaining exposure with the effect on legitimate work.
translatedFrom: 4a79b7d6c4f235483a9b8c06a07938af2758b53e
sidebar:
  label: Overview
  order: 0
---

Restricting access to the ledger still leaves previously exported files in the queue. If approval must hold until dispatch, who can stop the transfer?

## Reading order

| Article | Try it |
| --- | --- |
| [01. Should you protect the most critical server first?](01-control-placement/) | [Move the approval check](01-control-placement/#placement-lab) and decide which jobs to resume after recovery. |
| [02. What does a second security control actually add?](02-second-control/) | [Count the violations only the second control stops, the ones both miss and the legitimate transfers they interrupt.](02-second-control/#decision-21) |
| [03. What does network segmentation protect?](03-network-boundary/) | [Separate denied direct connections from requests handled by an approved intermediary.](03-network-boundary/#decision-22) |
| [04. Should a security outage stop the business?](04-outage-policy/) | [Decide which reads may continue and which payments must wait during an approval outage.](04-outage-policy/#decision-13) |
| [05. When should you block an action and when should you investigate?](05-intervene/) | [Compare your options while a payment awaits approval and after it settles.](05-intervene/#decision-20) |
| [06. Does a successful backup mean you can recover?](06-restore-test/) | [Restore a backup, compare transaction IDs, amounts and balances, and check whether a test entry was saved.](06-restore-test/#decision-35) |

## Common questions

### Should I design the alert first?

Identify who can stop the job and what an analyst would need to investigate it. [Security detection engineering](../../security-detection/) compares the evidence you could send to the analyst.

### Does the exercise send real data?

The browser reads recorded synthetic results. You need no account or files.
