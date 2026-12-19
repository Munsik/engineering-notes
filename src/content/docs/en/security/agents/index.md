---
title: AI agent security
description: Match an agent’s assigned task to what the tool actually did using the request identifier.
translatedFrom: 5d41c848217e79ca4620d513ea39cee42bd38620
sidebar:
  label: Overview
  order: 0
---

Match an agent’s assigned task to what the tool actually did using the request identifier.

## Reading order

| Article | Exercise |
| --- | --- |
| [01. Should an AI agent be allowed to do everything its user can?](01-agent-scope/) | [Check a tool request against both the employee’s access and the task they delegated.](01-agent-scope/#decision-07) |
| [02. How far should an agent trust a document it reads?](02-document-boundary/) | [Distinguish a request found in a document from work the user actually assigned.](02-document-boundary/#decision-18) |
| [03. Can you trust an agent action after human approval?](03-approval-drift/) | [Match the reviewed content, destination and tool to the action about to run.](03-approval-drift/#decision-19) |
| [04. How should agents pass authority to one another?](04-delegation-chain/) | [Check both the original grant and the delegated subtask when handing off work.](04-delegation-chain/#decision-29) |
| [05. How far can you trace an AI agent’s work?](05-trace-outcomes/) | [Match an agent’s completion claim to the tool response and business ledger.](05-trace-outcomes/#decision-30) |
| [06. Does stopping an agent stop work already in progress?](06-agent-stop/) | [Check queued tasks, delegated rights and external changes after stopping a run.](06-agent-stop/#decision-34) |

## Common questions

### Do I need a model?

The exercises use synthetic requests to test execution decisions. They do not measure a model’s safety.
