---
title: Identity and access
description: A scheduled close ran after an account was disabled. Trace who still had authority at execution.
translatedFrom: fa42fc3e948d5e4ac0151671fd02c1d8bdef7413
sidebar:
  label: Overview
  order: 0
---

A scheduled close ran after an account was disabled. Trace who still had authority at execution.

## Reading order

| Article | Exercise |
| --- | --- |
| [01. Does disabling an account cut off access immediately?](01-account-cutoff/) | [Check existing sessions and queued work at the same cutoff as new sign-ins.](01-account-cutoff/#decision-04) |
| [02. How do you verify least privilege?](02-needed-rights/) | [Use task tests alongside activity history to decide which grants to retain.](02-needed-rights/#decision-15) |
| [03. Can two legitimate roles create a conflict?](03-combined-roles/) | [Join initiation and approval rights across accounts belonging to one person.](03-combined-roles/#decision-23) |
| [04. Who is accountable for a service account?](04-service-owner/) | [Check whether a successor actually took over the workload and its credentials.](04-service-owner/#decision-24) |
| [05. Does temporary admin access actually expire?](05-temporary-admin/) | [Test an open session, an approved extension and an emergency task at expiry.](05-temporary-admin/#decision-25) |

## Common questions

### Which times should I compare?

Compare the access change with the last allowance and first denial on each route.
