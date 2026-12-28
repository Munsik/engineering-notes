---
title: "Does permission to read include permission to send?"
description: "Separate permission to view, save internally and send outside the organization."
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
  label: "01. Does permission to read include permission to send?"
  order: 1
related:
  - security/architecture/01-control-placement
  - security/identity/01-account-cutoff
tags: [protection, access]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A reconciliation analyst can view transactions and save an internal copy. The auditor has supplied an address. Can the analyst attach the file now?

[Try the cases](#decision-05) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/plan.json).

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

<span id="what-changed"></span>

## Permissions for direct delivery and temporary copies

All eight requests have read access. The comparison starts after that grant and covers saving and sending.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Read access alone | Allow 8 · Deny 0 · Unresolved 0 | C, E, F, H |
| Operation grant | Allow 5 · Deny 2 · Unresolved 1 | E |
| Operation and version | Allow 4 · Deny 3 · Unresolved 1 | None |

The internal copy (B) and auditor attachment (C) differ only in the operation. Both have permission to save locally and neither has recipient approval. A read check passes both. Requiring local save permission for every send would block the approved direct route (D).

An operation check still permits the revised retry (E). The file changed after approval. The staging copy (H) has the reverse problem. Permission to send does not cover keeping it locally.

## Applying the decision

<aside id="key-takeaway" data-next="Trace where the transfer leaves a copy and check permission to store it there." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before sending records to the auditor, check the recipient and file version on the export approval.**

One test allowed an internal copy without authorizing delivery to the auditor. Another allowed direct delivery without granting permission to stage a copy.

Verify read access and trace the delivery route. If it creates a temporary copy, check write access there too. Hold the send if you cannot verify recipient approval.

Verifying the auditor’s address cannot extend an internal storage approval. Record who authorized the external transfer.

</aside>

```mermaid
flowchart TD
  A{"Does the user have read access?"} -->|Yes| B
  A -->|No| A1["Deny all operations"]
  A -->|Unknown| A2["Hold and check read access"]
  B{"Which operation?"} -->|Read| B1["Allow reading only"]
  B -->|Save| C{"Storage grant and version match?"}
  B -->|Send| D{"Recipient grant and version match?"}
  C -->|Yes| C1["Allow storage"]
  D -->|Yes| D1["Allow sending"]
  C -->|No| E["Deny that operation"]
  D -->|No| E
  C -->|Unknown| F["Hold and recover approval records"]
  D -->|Unknown| F
```

Match the view log, storage location and file identifier on the send grant. Hold an unknown recipient until the grant is recovered, then check the same version again.

A workflow that must stage a copy needs both permissions. Ask the storage owner to verify deletion of existing copies after revocation.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run2/observations.csv)

Checked December 19, 2026. AC-3 covers access, AC-4 covers information flows and AC-21 addresses the sharing partner’s authorization. The version check on save and send comes from this exercise’s policy.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, AC-4, AC-21](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
