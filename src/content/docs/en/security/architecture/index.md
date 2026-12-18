---
title: Security architecture
description: Choose where to stop a transaction along multiple routes. Compare the remaining exposure with the effect on legitimate work.
translatedFrom: fa42fc3e948d5e4ac0151671fd02c1d8bdef7413
sidebar:
  label: Overview
  order: 0
---

Restricting access to the ledger still leaves previously exported files in the queue. If approval must hold until dispatch, who can stop the transfer?

## Reading order

| Article | Try it |
| --- | --- |
| [01. Should you protect the most critical server first?](01-control-placement/) | [Move the approval check](01-control-placement/#placement-lab) and decide which jobs to resume after recovery. |
| [02. What does a second security control actually add?](02-second-control/) | [Count the routes a second control adds and the ones both controls miss.](02-second-control/#decision-21) |
| [03. What does network segmentation protect?](03-network-boundary/) | [Separate denied direct connections from requests handled by an approved intermediary.](03-network-boundary/#decision-22) |
| [04. Should a security outage stop the business?](04-outage-policy/) | [Decide which reads may continue and which payments must wait during an approval outage.](04-outage-policy/#decision-13) |
| [05. When should you block an action and when should you investigate?](05-intervene/) | [Compare the options available before and after a payment settles.](05-intervene/#decision-20) |

## Common questions

### Should I design the alert first?

Identify who can stop the job and what an analyst would need to investigate it. [Security detection engineering](../../security-detection/) compares the evidence you could send to the analyst.

### Does the exercise send real data?

The browser reads recorded synthetic results. You need no account or files.
