---
title: "Why block a file that was already approved?"
description: "Compare file contents, recipient and expiry at approval and dispatch."
translatedFrom: ba283f435be4bda5b73937e2bc78d77bf3ba94f3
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
  label: "03. Why block a file that was already approved?"
  order: 3
related:
  - security/data-loss/01-read-vs-send
  - security/architecture/01-control-placement
---

A spelling correction is saved under the original audit filename. The operator retries with the old approval number. Does the unchanged name preserve approval?

[Try the cases](#decision-14) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/plan.json)

## Conditions for the exercise

<section id="decision-14" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Filename&quot;, &quot;Content and recipient&quot;, &quot;Include expiry&quot;]" data-outcomes="[&quot;Send&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Do content and destination still match??**

Every case once had approval. Require matching content, recipient and unexpired approval. A rename alone is harmless under this policy. Content equality is an input from a separate comparison. Zero minutes remaining means expired.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Original (A) | Name match 1 · Content match 1 · Recipient match 1 · Minutes left 2 |
| Edited in place (B) | Name match 1 · Content match 0 · Recipient match 1 · Minutes left 2 |
| Rename only (C) | Name match 0 · Content match 1 · Recipient match 1 · Minutes left 2 |
| Different address (D) | Name match 1 · Content match 1 · Recipient match 0 · Minutes left 2 |
| Retry at expiry (E) | Name match 1 · Content match 1 · Recipient match 1 · Minutes left 0 |
| Missing comparison (F) | Name match 1 · Content match Unknown · Recipient match 1 · Minutes left 1 |
| Revision reapproved (G) | Name match 1 · Content match 1 · Recipient match 1 · Minutes left 5 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Filename | Send 6 · Deny 1 · Unresolved 0 | B, C, D, E, F |
| Content and recipient | Send 4 · Deny 2 · Unresolved 1 | E |
| Include expiry | Send 3 · Deny 3 · Unresolved 1 | None |

The edited file (B) passes a filename check. The renamed original (C) fails it. A name cannot establish what a reviewer approved when the grant covers the contents.

Content and destination checks still pass the expired retry (E). Recover the evidence for a missing comparison (F). For a confirmed edit (B), submit the change for approval.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Do content and destination still match??"}
  A -->|Yes| B["Check remaining validity"]
  A -->|No| C["Show the change and seek approval"]
```

Bind the reviewed version to the outgoing copy. If staging permits changes, reconcile the copy actually delivered with the one checked.

Define permissible transformations if formatting changes need no review. This comparison did not inspect file bytes or concurrent edits between check and dispatch.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-4, SI-10](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP §2.6, §2.8](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) · Changes and final authorization
