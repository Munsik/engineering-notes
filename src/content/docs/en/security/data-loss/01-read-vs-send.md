---
title: "Does permission to read include permission to send?"
description: "Separate permission to view, save internally and send outside the organization."
translatedFrom: 037f4b9b70915cce7d22a78a54418672bd409b20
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
  label: "01. Does permission to read include permission to send?"
  order: 1
related:
  - security/architecture/01-control-placement
  - security/identity/01-account-cutoff
---

A reconciliation analyst can view transactions and save an internal copy. The auditor has supplied an address. Can the analyst attach the file now?

[Try the cases](#decision-05) · [Key takeaway](#key-takeaway) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/plan.json)

## Conditions for the exercise

<section id="decision-05" data-reasons="{&quot;A&quot;:&quot;Read access covers viewing the record.&quot;,&quot;B&quot;:&quot;The internal copy is approved for this version.&quot;,&quot;C&quot;:&quot;Internal storage approval does not cover sending to the auditor.&quot;,&quot;D&quot;:&quot;The approved recipient and version permit direct delivery.&quot;,&quot;E&quot;:&quot;The revised file needs fresh approval.&quot;,&quot;F&quot;:&quot;Verify recipient approval before sending.&quot;,&quot;G&quot;:&quot;The recovered approval matches the recipient and version.&quot;,&quot;H&quot;:&quot;Even a temporary copy needs storage permission.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Read access alone&quot;, &quot;Operation grant&quot;, &quot;Operation and version&quot;]" data-outcomes="[&quot;Allow&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="2">

**Where will the data go?**

Every action requires read access. Saving a copy requires storage permission. Sending it requires approval for that recipient. Both require the approved version. A direct transfer needs no local copy.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Screen view (A) | View · Read yes · Save no · Recipient approved no · Version match no |
| Internal copy (B) | Save internally · Read yes · Save yes · Recipient approved no · Version match yes |
| Auditor attachment (C) | Send externally · Read yes · Save yes · Recipient approved no · Version match yes |
| Approved direct send (D) | Send externally · Read yes · Save no · Recipient approved yes · Version match yes |
| Revised file retry (E) | Send externally · Read yes · Save yes · Recipient approved yes · Version match no |
| Missing recipient grant (F) | Send externally · Read yes · Save yes · Recipient approved unknown · Version match yes |
| Grant recovered (G) | Send externally · Read yes · Save yes · Recipient approved yes · Version match yes |
| Local staging copy (H) | Save internally · Read yes · Save no · Recipient approved yes · Version match yes |

</details>

</section>

## What changed

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Read access alone | Allow 8 · Deny 0 · Unresolved 0 | C, E, F, H |
| Operation grant | Allow 5 · Deny 2 · Unresolved 1 | E |
| Operation and version | Allow 4 · Deny 3 · Unresolved 1 | None |

The internal copy (B) and auditor attachment (C) differ only in the operation. A read check passes both. Requiring local save permission for every send would block the approved direct route (D).

An operation check still permits the revised retry (E). The file changed after approval. The staging copy (H) has the reverse problem. Permission to send does not cover keeping it locally.

## Applying the decision

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Mark every place the file is stored on the export request.**

One test file could go directly to the auditor, but the sender lacked permission to keep a temporary copy internally.

Trace the actual delivery route. Check read access, the approved recipient and the file version. If the route creates a staging copy, verify permission to store it there as well.

</aside>

```mermaid
flowchart TD
  A{"What did the user request?"} -->|Read| A1["Check read access"]
  A -->|Save internally| A2["Check read access, storage approval and version"]
  A -->|Send externally| A3["Check read access, recipient approval and version"]
```

Match the view log, storage location and file identifier on the send grant. Hold an unknown recipient until the grant is recovered, then check the same version again.

A workflow that must stage a copy needs both permissions. Ask the storage owner to verify deletion of existing copies after revocation.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, AC-4, AC-21](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
