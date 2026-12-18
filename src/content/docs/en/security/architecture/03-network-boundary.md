---
title: "What does network segmentation protect?"
description: "Separate denied direct connections from requests handled by an approved intermediary."
translatedFrom: fa42fc3e948d5e4ac0151671fd02c1d8bdef7413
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
  label: "03. What does network segmentation protect?"
  order: 3
related:
  - security/architecture/02-second-control
  - security/agents/01-agent-scope
---

A direct connection from the office network to the ledger fails. A reporting service still accepts office requests and reads the ledger. Who checks the branch requested by the employee?

[Try the cases](#decision-22) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/plan.json)

## Conditions for the exercise

<section id="decision-22" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Route only&quot;, &quot;Include the reader&quot;, &quot;Include delegation&quot;]" data-outcomes="[&quot;Allow read&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="2">

**Is a service acting for the requester??**

The route must be permitted and the executing identity must have read access. For an intermediary, require a matching delegation from the requester. Direct requests need no delegation. Each row tests one read on one route.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Office direct (A) | Route allowed 0 · Reader authorized 1 · Intermediary 0 · In scope 0 |
| Assigned branch report (B) | Route allowed 1 · Reader authorized 1 · Intermediary 1 · In scope 1 |
| Other branch report (C) | Route allowed 1 · Reader authorized 1 · Intermediary 1 · In scope 0 |
| Reader revoked (D) | Route allowed 1 · Reader authorized 0 · Intermediary 1 · In scope 1 |
| Approved direct check (E) | Route allowed 1 · Reader authorized 1 · Intermediary 0 · In scope 0 |
| Missing delegation (F) | Route allowed 1 · Reader authorized 1 · Intermediary 1 · In scope Unknown |
| Retry after recovery (G) | Route allowed 1 · Reader authorized 1 · Intermediary 1 · In scope 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Route only | Allow read 6 · Deny 1 · Unresolved 0 | C, D, F, G |
| Include the reader | Allow read 5 · Deny 2 · Unresolved 0 | C, F, G |
| Include delegation | Allow read 2 · Deny 4 · Unresolved 1 | None |

The office read (A) stops at the network. Reports B and C share an allowed route and service identity. The network evidence alone cannot distinguish the assigned branch from the other branch.

The reader check rejects the revoked service (D). With a missing mandate (F), all we know is that the service can read. Recovery and retry (G) expose the requester’s scope violation.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Is a service acting for the requester??"}
  A -->|Yes| B["Check both identities"]
  A -->|No| C["Check route and reader"]
```

Have network operations supply the route decision and the application owner supply request ID and branch read. Retest an assigned and an unassigned branch after joining both records.

For a direct-connect restriction, a denied direct attempt is useful evidence. Route decisions here are inputs. This exercise did not test a firewall or intermediary.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, AC-3, AC-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
