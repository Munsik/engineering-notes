---
title: Security architecture
description: Choose where to stop a transaction along multiple routes. Compare the remaining exposure with the effect on legitimate work.
translatedFrom: 790bb6d0a1c384891b4e3736718a769591920461
sidebar:
  label: Overview
  order: 0
---

Restricting access to the ledger still leaves previously exported files in the queue. If approval must hold until dispatch, who can stop the transfer?

## Reading order

| Article | Try it |
| --- | --- |
| [01. Should you protect the most critical server first?](01-control-placement/) | [Move the approval check](01-control-placement/#placement-lab) and decide which jobs to resume after recovery. |

## Common questions

### Should I design the alert first?

Identify who can stop the job and what an analyst would need to investigate it. [Security detection engineering](../../security-detection/) compares the evidence you could send to the analyst.

### Does the exercise send real data?

The browser reads recorded synthetic results. You need no account or files.
