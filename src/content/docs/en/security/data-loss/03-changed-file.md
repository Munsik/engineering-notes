---
title: "Why block a file that was already approved?"
description: "Compare file contents, recipient and expiry at approval and dispatch."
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
  label: "03. Why block a file that was already approved?"
  order: 3
related:
  - security/data-loss/01-read-vs-send
  - security/architecture/01-control-placement
tags: [protection]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A spelling correction is saved under the original audit filename. The operator retries with the old approval number. Does the unchanged name preserve approval?

[Try the cases](#decision-14) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/plan.json).

## Conditions for the exercise

<section id="decision-14" data-reasons="{&quot;A&quot;:&quot;Content and destination match the active approval.&quot;,&quot;B&quot;:&quot;The filename matches but the contents changed. Obtain approval again.&quot;,&quot;C&quot;:&quot;Only the name changed. Content and destination still match.&quot;,&quot;D&quot;:&quot;The new address requires approval.&quot;,&quot;E&quot;:&quot;Approval expired at the retry time.&quot;,&quot;F&quot;:&quot;Recover the approved copy and compare the contents.&quot;,&quot;G&quot;:&quot;The revised file has fresh approval.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Filename&quot;, &quot;Content and recipient&quot;, &quot;Include expiry&quot;]" data-outcomes="[&quot;Send&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="1">

**Do content and destination still match?**

Every case once had approval. Require matching content, recipient and unexpired approval. A rename alone is harmless under this policy. Content equality is an input from a separate comparison. Zero minutes remaining means expired.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Original (A) | Name match yes · Content match yes · Recipient match yes · 2 min left |
| Edited in place (B) | Name match yes · Content match no · Recipient match yes · 2 min left |
| Rename only (C) | Name match no · Content match yes · Recipient match yes · 2 min left |
| Different address (D) | Name match yes · Content match yes · Recipient match no · 2 min left |
| Retry at expiry (E) | Name match yes · Content match yes · Recipient match yes · Expired |
| Missing comparison (F) | Name match yes · Content match unknown · Recipient match yes · 1 min left |
| Revision reapproved (G) | Name match yes · Content match yes · Recipient match yes · 5 min left |

</details>

</section>

<span id="what-changed"></span>

## Edited contents and renamed originals

All seven transfers are evaluated just before dispatch. Approval can expire between retries even when the filename, contents and recipient stay the same.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Filename | Send 6 · Deny 1 · Unresolved 0 | B, C, D, E, F |
| Content and recipient | Send 4 · Deny 2 · Unresolved 1 | E |
| Include expiry | Send 3 · Deny 3 · Unresolved 1 | None |

The edited file (B) passes a filename check. The renamed original (C) fails it. A name cannot establish what a reviewer approved when the grant covers the contents.

Content and destination checks still pass the expired retry (E). Recover the evidence for a missing comparison (F). For a confirmed edit (B), submit the change for approval.

## Applying the decision

<aside id="key-takeaway" data-next="Compare the outgoing contents, recipient and dispatch time with the approval." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**A matching filename alone is insufficient. Hold the send until you verify the queued copy against the approved version.**

A name check accepted an edited file under its old name and rejected an unchanged file under a new name.

Check the outgoing copy against the approved version, recipient and expiry. If the recipient and timing still match and the filename is unrestricted, a rename is fine. Get fresh approval for any change to the contents.

After renewed approval, inspect the queued copy. If it differs from the approved version, replace the queued item before release.

</aside>

```mermaid
flowchart TD
  A{"Do the contents and recipient match the approval?"} -->|Yes| D
  A -->|No| A2["Request approval for the changes"]
  A -->|Unknown| A3["Recover the approved copy"]
  D{"Is the approval still valid?"} -->|Yes| D1["Send the approved file"]
  D -->|No| D2["Reject at or after expiry"]
  D -->|Unknown| D3["Hold and verify expiry"]
```

Bind the reviewed version to the outgoing copy. If staging permits changes, reconcile the copy actually delivered with the one checked.

Define permissible transformations if formatting changes need no review. This comparison did not inspect file bytes or concurrent edits between check and dispatch.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/run2/observations.csv)

Checked December 19, 2026. AC-4 addresses information flows and SI-10 covers input validation. This exercise checks the approved contents and recipient. Check the actual approval to see whether it also fixes the filename.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-4, SI-10](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP §2.6, §2.8](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) · Changes and final authorization
