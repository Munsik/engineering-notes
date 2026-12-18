---
title: "Who is accountable for a service account?"
description: "Check whether a successor actually took over the workload and its credentials."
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
  label: "04. Who is accountable for a service account?"
  order: 4
related:
  - security/identity/01-account-cutoff
  - security/identity/02-needed-rights
---

Settlement ran last night. The person on call moved departments two months ago. With no incident reports, should the account be renewed?

[Try the cases](#decision-24) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/plan.json)

## Conditions for the exercise

<section id="decision-24" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Recent use&quot;, &quot;Owner and rights&quot;, &quot;Both credential checks&quot;]" data-outcomes="[&quot;Renew&quot;, &quot;Remediate&quot;, &quot;Unresolved&quot;]" data-start="0">

**Are ownership and grant review complete??**

Renewal here requires an accepting owner, reviewed grants, a successful job with replacement credentials and rejection of the former credentials. Recent use is context. Review scheduled and emergency tasks before removing unused rights.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Transferred owner (A) | Recent use 1 · Owner accepts 0 · Grants reviewed 1 · New works 1 · Old denied 1 |
| Unused write access (B) | Recent use 1 · Owner accepts 1 · Grants reviewed 0 · New works 1 · Old denied 1 |
| Both credentials work (C) | Recent use 1 · Owner accepts 1 · Grants reviewed 1 · New works 1 · Old denied 0 |
| Quarterly drill (D) | Recent use 0 · Owner accepts 1 · Grants reviewed 1 · New works 1 · Old denied 1 |
| Replacement failed (E) | Recent use 1 · Owner accepts 1 · Grants reviewed 1 · New works 0 · Old denied 1 |
| Missing rejection log (F) | Recent use 1 · Owner accepts 1 · Grants reviewed 1 · New works 1 · Old denied Unknown |
| Recovery test (G) | Recent use 1 · Owner accepts 1 · Grants reviewed 1 · New works 1 · Old denied 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Recent use | Renew 6 · Remediate 1 · Unresolved 0 | A, B, C, D, E, F |
| Owner and rights | Renew 5 · Remediate 2 · Unresolved 0 | C, E, F |
| Both credential checks | Renew 2 · Remediate 4 · Unresolved 1 | None |

Recent activity renews the account with a departed owner (A) and misses the quarterly job (D). In D a separate drill verified replacement even though no recent production run occurred.

A successful new job leaves the old credential untested (C). Rejecting the old one does little for continuity if its replacement fails (E). Distinguish unavailable rejection evidence (F) from a verified recovery test (G).

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Are ownership and grant review complete??"}
  A -->|Yes| B["Test the replacement and retire the old credential"]
  A -->|No| C["Assign ownership and review again"]
```

The service owner maintains the caller list and handover record. Track credential identifiers and last-use times without recording secrets. Use an approved recovery method if the replacement fails.

If a live rotation allows overlap, set an end time and retest then. The exercise evaluates the point at which rotation is declared complete.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2, IA-5, PS-5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
