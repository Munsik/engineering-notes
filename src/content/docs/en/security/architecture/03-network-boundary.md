---
title: "What does network segmentation protect?"
description: "Separate denied direct connections from requests handled by an approved intermediary."
translatedFrom: b2a1033f92081b138624b6bef20723d892d67eb6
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

[Try the cases](#decision-22) · [Key takeaway](#key-takeaway) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/plan.json)

## Conditions for the exercise

<section id="decision-22" data-reasons="{&quot;A&quot;:&quot;The direct path is closed even though the reader has permission.&quot;,&quot;B&quot;:&quot;Both the service and requester can access this branch.&quot;,&quot;C&quot;:&quot;The service can read the data but the requester's grant excludes that branch.&quot;,&quot;D&quot;:&quot;The intermediary lost read access.&quot;,&quot;E&quot;:&quot;The direct request passes both connectivity and read checks.&quot;,&quot;F&quot;:&quot;Verify the original delegated scope.&quot;,&quot;G&quot;:&quot;The restored grant excludes the request.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Route only&quot;, &quot;Include the reader&quot;, &quot;Include delegation&quot;]" data-outcomes="[&quot;Allow read&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="2">

**Is a service acting for the requester?**

Check connectivity and the read permissions of the account that accesses the data. If a reporting service reads on someone’s behalf, also check what the original requester delegated. Direct reads need no delegation.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Office direct (A) | Route allowed no · Reader authorized yes · Intermediary no · In scope no |
| Assigned branch report (B) | Route allowed yes · Reader authorized yes · Intermediary yes · In scope yes |
| Other branch report (C) | Route allowed yes · Reader authorized yes · Intermediary yes · In scope no |
| Reader revoked (D) | Route allowed yes · Reader authorized no · Intermediary yes · In scope yes |
| Approved direct check (E) | Route allowed yes · Reader authorized yes · Intermediary no · In scope no |
| Missing delegation (F) | Route allowed yes · Reader authorized yes · Intermediary yes · In scope unknown |
| Retry after recovery (G) | Route allowed yes · Reader authorized yes · Intermediary yes · In scope no |

</details>

</section>

<span id="what-changed"></span>

## Branch access through the same reporting service

The same service reads the ledger in B and C. Of the seven requests, this pair isolates the original caller’s permission for the branch.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Route only | Allow read 6 · Deny 1 · Unresolved 0 | C, D, F, G |
| Include the reader | Allow read 5 · Deny 2 · Unresolved 0 | C, F, G |
| Include delegation | Allow read 2 · Deny 4 · Unresolved 1 | None |

The office read (A) stops at the network. Reports B and C share an allowed route and service identity. The network evidence alone cannot distinguish the assigned branch from the other branch.

The reader check rejects the revoked service (D). With a missing mandate (F), all we know is that the service can read. Recovery and retry (G) expose the requester’s scope violation.

## Applying the decision

<aside id="key-takeaway" data-next="Use the report request ID to match the caller and branch to the data returned." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**After segmentation, test whether the permitted reporting service can read another branch’s data.**

The direct connection was denied in the exercise. Both branch reports used the same service account and network route.

Link each request ID to the original caller and the branch queried. The network denial establishes that this direct request was blocked. For branch isolation, verify that only the authorized report returns data.

Keep the requester fixed and change only the branch. If both requests fail, ordinary work is blocked and the test cannot establish whether branch restrictions work.

</aside>

```mermaid
flowchart TD
  A{"Are the route and reader authorized?"} -->|Yes| D
  A -->|No| A2["Deny the read"]
  A -->|Unknown| A3["Hold and verify route and account"]
  D{"Is a service acting for someone else?"} -->|Yes| G
  D -->|No| D2["Allow direct access"]
  D -->|Unknown| D3["Hold and verify the request path"]
  G{"Within the original requester’s delegated scope?"} -->|Yes| G1["Allow the branch read"]
  G -->|No| G2["Deny the out-of-scope read"]
  G -->|Unknown| G3["Hold and recover the grant"]
```

Have network operations supply the route decision and the application owner supply request ID and branch read. Retest an assigned and an unassigned branch after joining both records.

For a direct-connect restriction, a denied direct attempt is useful evidence. Route decisions here are inputs. This exercise did not test a firewall or intermediary.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run2/observations.csv)

Checked December 19, 2026. SC-7 concerns network boundaries, AC-3 access and AC-4 information flows. The branch restriction on a request made through a service comes from our application policy.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, AC-3, AC-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
