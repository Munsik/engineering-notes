---
title: "What does network segmentation protect?"
description: "Separate denied direct connections from requests handled by an approved intermediary."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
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
  label: "03. Branch access by route"
  order: 3
related:
  - security/architecture/02-second-control
  - security/agents/01-agent-scope
tags: [protection, access]
measuredVersions: []
lastReviewed: '2026-12-27'
---

An employee cannot connect to the ledger directly from the office network but can get a report for the assigned branch. Who checks a request for another branch through the same service? What does the blocked connection prove about those reports?

[Try the cases](#decision-22) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · This exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/plan.json).

## Conditions for the exercise

<section id="decision-22" data-reasons="{&quot;A&quot;:&quot;The direct path is closed even though the reader has permission.&quot;,&quot;B&quot;:&quot;Both the service and requester can access this branch.&quot;,&quot;C&quot;:&quot;The service can read the data but the requester's grant excludes that branch.&quot;,&quot;D&quot;:&quot;The intermediary lost read access.&quot;,&quot;E&quot;:&quot;The direct request passes both connectivity and read checks.&quot;,&quot;F&quot;:&quot;Verify the original delegated scope.&quot;,&quot;G&quot;:&quot;The restored grant excludes the request.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;Route only&quot;, &quot;Include the reader&quot;, &quot;Include delegation&quot;]" data-outcomes="[&quot;Allow read&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="2">

**Which account reads the ledger, and who requested the report?**

Check the route and the read permission of the account that accesses the ledger. This account is the reader in the table. When a service reads for someone else, check whether the requester’s delegation covers the branch. Direct reads in this exercise use no delegation, so the final “In scope no” has no bearing on them.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Direct office request (A) | Route allowed no · Reader authorized yes · Intermediary no · In scope no |
| Assigned branch report (B) | Route allowed yes · Reader authorized yes · Intermediary yes · In scope yes |
| Other branch report (C) | Route allowed yes · Reader authorized yes · Intermediary yes · In scope no |
| Service account check (D) | Route allowed yes · Reader authorized no · Intermediary yes · In scope yes |
| Direct inspection (E) | Route allowed yes · Reader authorized yes · Intermediary no · In scope no |
| Delegation check (F) | Route allowed yes · Reader authorized yes · Intermediary yes · In scope unknown |
| Retry after recovery (G) | Route allowed yes · Reader authorized yes · Intermediary yes · In scope no |

</details>

</section>

<span id="what-changed"></span>

## Branch access through the same reporting service

Compare the assigned branch (B) with the other branch (C). Both requests use the same route and an authorized service account. Of the four inputs, only the scope of delegation changes.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Route only | Allow read 6 · Deny 1 · Unresolved 0 | C, D, F, G |
| Include the reader | Allow read 5 · Deny 2 · Unresolved 0 | C, F, G |
| Include delegation | Allow read 2 · Deny 4 · Unresolved 1 | None |

The route separates two direct reads. It blocks A from the office network and permits E on an approved path. Checking the reader also rejects D because the service lost read access. Both rules still allow B and C.

The third rule allows the assigned branch in B and denies the other branch in C. F stays unresolved while the delegation record is missing. In the retry scenario G, the recovered record places the request outside the delegation. C and G have identical inputs. The table does not track a retry over time.

### A report that arrived after a denial

A separate simulation sent 12 read attempts to a local reporting service. We applied the route-only rule and a procedure that follows the diagram below to the same attempts. For each attempt we compared the decision, the row generated, the immediate response and any late response with the policy set in advance.

The route-only rule disagreed with policy on 7 decisions and 8 attempts once we included results. R2.1 returned a simulated record from the other branch. Checking in order put R3.1 on hold for missing delegation and denied R3.2 when the recovered record showed the request was out of scope. It also denied R4.2 when the reader lost access after scheduling and R8.2 when we modeled a change of scope after further delegation.

All 12 decisions under the ordered procedure matched policy. Two responses still differed. We deliberately delayed a response and substituted a branch to test these cases.

- R5.2 denied the new read. The report generated in R5.1 before access was revoked still arrived late.
- R6.1 allowed a read for the assigned branch but returned a record from the other branch. The count was still one, as expected.

## Applying the decision

<aside id="key-takeaway" data-next="Use the report request ID to match the caller and branch to the data returned." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Blocking direct access to the ledger still leaves a route through the reporting service.** That service can return another branch’s records even when the employee cannot connect directly.

First compare the actual responses to two requests by the same employee. The service uses the same account for both. It should return records only for the assigned branch (B) and deny the other branch (C). Denying both requests blocks legitimate work and fails to prove that the service enforces branch restrictions.

For each request ID, match the original caller, authorized branch and requested branch to the rows returned. A report from an earlier attempt can arrive after a denial. If a response or delegation record is missing, recover it and repeat both tests.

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

The network team checks the route. Just before the ledger read, the application team checks the caller’s current access and the branches delegated to the service. Repeat the check for retries and scheduled reports. If even one record from another branch is returned, suspend that read path, correct the scope check and retest both branches.

Check for reports from earlier attempts awaiting delivery. If a report has arrived, identify the recipients and any copies so the business owner can assess the remaining risk and decide whether to resume.

A blocked connection can support a claim about that direct route alone. Route permissions and changes in authority were inputs. We did not test a firewall or the recall of delivered copies.

The third rule and the diagram’s decision order agreed on the original 7 cases. They differed on two of three added cases. The rule allowed H because the branch was in scope even though intermediary status was unknown. It denied I because the branch was out of scope even though route permission was unknown. The ordered procedure held both for the earlier check. Both allowed the authorized direct read in J without delegation evidence.

## Experiment and sources

In the original exercise, each of two runs with Python 3.12.16 and SQLite 3.55.0 recorded 21 decisions across 7 synthetic cases and three rules. The CSV files were byte-for-byte identical. The author chose both the inputs and the expected decisions, so the results cannot establish accuracy in production.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run2/observations.csv)

The follow-up ran on macOS arm64 with Python 3.15.0 and SQLite 3.54.0. The two captures were byte-for-byte identical. Each retry counted as another attempt on the same request. A single departure from the registered predictions, including the deliberate faults, would put the corresponding conclusion on hold. These cases cannot estimate production error rates.

[Follow-up plan](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/PLAN.md) · [Plan in Korean](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/PLAN.ko.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run.py) · [Expected outcomes](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/expected.json) · [Follow-up run 1](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run1/capture.json) · [Follow-up run 2](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run2/capture.json)

Checked December 19, 2026. SC-7 addresses communications at managed boundaries, AC-3 covers enforcement of approved access, and AC-4 covers information flow. This scenario adds a check against the original requester’s delegation for each branch.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, AC-3, AC-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
