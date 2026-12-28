---
title: "Who is accountable for a service account?"
description: "Check whether a successor actually took over the workload and its credentials."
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
  label: "04. Who is accountable for a service account?"
  order: 4
related:
  - security/identity/01-account-cutoff
  - security/identity/02-needed-rights
tags: [access, automation]
measuredVersions: []
lastReviewed: '2026-12-28'
---

Settlement ran last night. The person on call moved departments two months ago. With no incident reports, should the account be renewed?

[Try the cases](#decision-24) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/plan.json).

## Conditions for the exercise

<section id="decision-24" data-reasons="{&quot;A&quot;:&quot;Recent activity does not establish that a new owner accepted the account.&quot;,&quot;B&quot;:&quot;Remove unnecessary write access before renewal.&quot;,&quot;C&quot;:&quot;The previous credential still works.&quot;,&quot;D&quot;:&quot;Handover, access review and rotation tests passed despite inactivity.&quot;,&quot;E&quot;:&quot;The scheduled job failed with the new credential.&quot;,&quot;F&quot;:&quot;Verify rejection of the previous credential.&quot;,&quot;G&quot;:&quot;Only the new credential worked on retest.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Recent use&quot;, &quot;Owner and rights&quot;, &quot;Both credential checks&quot;]" data-outcomes="[&quot;Renew&quot;, &quot;Remediate&quot;, &quot;Unresolved&quot;]" data-start="0">

**Are ownership and grant review complete?**

Before renewal, confirm that the new owner accepted the service and reviewed its permissions. The job must succeed with the new credential and access must fail with the old one. Recent activity is only a clue.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Transferred owner (A) | Recent use yes · Owner accepts no · Grants reviewed yes · New credential works yes · Old credential rejected yes |
| Unused write access (B) | Recent use yes · Owner accepts yes · Grants reviewed no · New credential works yes · Old credential rejected yes |
| Both credentials work (C) | Recent use yes · Owner accepts yes · Grants reviewed yes · New credential works yes · Old credential rejected no |
| Quarterly drill (D) | Recent use no · Owner accepts yes · Grants reviewed yes · New credential works yes · Old credential rejected yes |
| Replacement failed (E) | Recent use yes · Owner accepts yes · Grants reviewed yes · New credential works no · Old credential rejected yes |
| Missing rejection log (F) | Recent use yes · Owner accepts yes · Grants reviewed yes · New credential works yes · Old credential rejected unknown |
| Recovery test (G) | Recent use yes · Owner accepts yes · Grants reviewed yes · New credential works yes · Old credential rejected yes |

</details>

</section>

<span id="what-changed"></span>

## Ownership transfer and credential rotation

Among seven scenarios, C and G both support the job with the new credential. Compare whether the old credential still works.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Recent use | Renew 6 · Remediate 1 · Unresolved 0 | A, B, C, D, E, F |
| Owner and rights | Renew 5 · Remediate 2 · Unresolved 0 | C, E, F |
| Both credential checks | Renew 2 · Remediate 4 · Unresolved 1 | None |

A check based on recent use would renew the account after its owner changed teams (A) and overlook the quarterly job (D). In D a separate drill verified replacement even though no recent production run occurred.

A successful new job leaves the old credential untested (C). Rejecting the old one does little for continuity if its replacement fails (E). Distinguish unavailable rejection evidence (F) from a verified recovery test (G).

## Applying the decision

<aside id="key-takeaway" data-next="Record when the new credential worked and when the old one was rejected in the handover log." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Have the incoming service owner verify that the old credential no longer works.**

A regularly used account lacked a handover record. A quarterly job had a rotation test despite no recent production run.

Record when the job succeeded with the new credential and when the old one was rejected. If both are valid during a transition, repeat the test at the cutoff before closing the change.

Identify which credential completed settlement after the handover. A successful retry with the old credential leaves the new owner’s readiness untested.

</aside>

```mermaid
flowchart TD
  A{"Are handover and access review complete?"} -->|Yes| D
  A -->|No| A2["Assign an owner and review access"]
  A -->|Unknown| A3["Verify handover and permissions"]
  D{"Does the new credential work and the old one fail?"} -->|Yes| D1["Renewal criteria met"]
  D -->|No| D2["Rotate credentials and retest both"]
  D -->|Unknown| D3["Verify rejection of old credentials"]
```

The service owner maintains the caller list and handover record. Track credential identifiers and last-use times without recording secrets. Use an approved recovery method if the replacement fails.

If a live rotation allows overlap, set an end time and retest then. The exercise evaluates the point at which rotation is declared complete.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/run2/observations.csv)

Checked December 19, 2026. AC-2 and IA-5 cover accounts and authenticators. PS-5 addresses personnel transfers. We test the handover by trying both the replacement credential and the retired one.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2, IA-5, PS-5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
