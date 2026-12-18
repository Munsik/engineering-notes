---
title: "Does permission to read include permission to send?"
description: "Separate permission to view, save internally and send outside the organization."
translatedFrom: ef89dcfed699dfb8b164178faf425e48b0d481d9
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

[Try the cases](#decision-05) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/plan.json)

## Conditions for the exercise

<section id="decision-05" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Read access alone&quot;, &quot;Operation grant&quot;, &quot;Operation and version&quot;]" data-outcomes="[&quot;Allow&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="2">

**Where will the data go??**

All operations require read access. Saving requires a storage grant. Sending requires a grant for that recipient. Both require the approved version. Operation 1 means view, 2 means save, 3 means external send. A direct send needs no local copy.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Screen view (A) | Operation 1 · Read 1 · Save 0 · Recipient approved 0 · Version match 0 |
| Internal copy (B) | Operation 2 · Read 1 · Save 1 · Recipient approved 0 · Version match 1 |
| Auditor attachment (C) | Operation 3 · Read 1 · Save 1 · Recipient approved 0 · Version match 1 |
| Approved direct send (D) | Operation 3 · Read 1 · Save 0 · Recipient approved 1 · Version match 1 |
| Revised file retry (E) | Operation 3 · Read 1 · Save 1 · Recipient approved 1 · Version match 0 |
| Missing recipient grant (F) | Operation 3 · Read 1 · Save 1 · Recipient approved Unknown · Version match 1 |
| Grant recovered (G) | Operation 3 · Read 1 · Save 1 · Recipient approved 1 · Version match 1 |
| Local staging copy (H) | Operation 2 · Read 1 · Save 0 · Recipient approved 1 · Version match 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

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

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Where will the data go??"}
  A -->|Internal| B["For a save, check the storage location"]
  A -->|External| C["For a send, match recipient and version"]
```

Match the view log, storage location and file identifier on the send grant. Hold an unknown recipient until the grant is recovered, then check the same version again.

A workflow that must stage a copy needs both permissions. Ask the storage owner to verify deletion of existing copies after revocation.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, AC-4, AC-21](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
