---
title: "Is revoking access enough after a file has been shared?"
description: "Trace existing copies and onward sharing after closing a link."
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
  label: "06. Is revoking access enough after a file has been shared?"
  order: 6
related:
  - security/data-loss/04-receipt-evidence
  - security/identity/01-account-cutoff
tags: [protection, storage]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A shared link sent to the wrong recipient has been disabled. The recipient downloaded the file yesterday and forwarded it. Can the team close recovery after a failed link test?

[Try the cases](#decision-33) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/33-existing-copies/plan.json).

## Conditions for the exercise

<section id="decision-33" data-reasons="{&quot;A&quot;:&quot;The link is closed with no known download or onward transfer.&quot;,&quot;B&quot;:&quot;A downloaded copy remains. Verify its disposition with the recipient.&quot;,&quot;C&quot;:&quot;Follow up with the additional recipient.&quot;,&quot;D&quot;:&quot;Recover the recipient list to verify further sharing.&quot;,&quot;E&quot;:&quot;Known copies and downstream recipients have been addressed.&quot;,&quot;F&quot;:&quot;The original link is active again. Restrict access first.&quot;,&quot;G&quot;:&quot;Recover download history to establish whether a copy exists.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;]}" data-methods="[&quot;Link only&quot;, &quot;First copy&quot;, &quot;Follow the chain&quot;]" data-outcomes="[&quot;Close known scope&quot;, &quot;Continue response&quot;, &quot;Unresolved&quot;]" data-start="1">

**Is the link closed with all known copies and recipients accounted for?**

Decide whether work on the known distribution chain can close. Require link revocation, resolved known copies and completed follow-up for downstream recipients. A confirmed absence of copies needs no deletion. A verified absence of further recipients satisfies follow-up.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| No download (A) | Revoked yes · Copied no · Copy resolved unknown · Follow-up complete yes |
| Local copy remains (B) | Revoked yes · Copied yes · Copy resolved no · Follow-up complete yes |
| Forward unresolved (C) | Revoked yes · Copied yes · Copy resolved yes · Follow-up complete no |
| Recipient list missing (D) | Revoked yes · Copied yes · Copy resolved yes · Follow-up complete unknown |
| Follow-up complete (E) | Revoked yes · Copied yes · Copy resolved yes · Follow-up complete yes |
| Link reopened (F) | Revoked no · Copied yes · Copy resolved yes · Follow-up complete yes |
| Download log unavailable (G) | Revoked yes · Copied unknown · Copy resolved no · Follow-up complete yes |

</details>

</section>

<span id="what-changed"></span>

## Copies left after a link was disabled

The seven cases test whether responders can close the known scope. They cannot establish that every copy has disappeared.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Link only | Close known scope 6 · Continue response 1 · Unresolved 0 | B, C, D, G |
| First copy | Close known scope 4 · Continue response 2 · Unresolved 1 | C, D |
| Follow the chain | Close known scope 2 · Continue response 3 · Unresolved 2 | None |

Of six disabled links, only A and E qualify for closure within the known scope. A has evidence of no downloads. E has records of action on copies already distributed. The same decision rests on different evidence.

B leaves a copy with the first recipient. In C the first copy was addressed, but the next recipient still needs follow-up. D lacks a recipient list. G lacks download history. Each gap calls for a different record.

## Applying the decision

<aside id="key-takeaway" data-next="Follow downloads and forwarding records by file version. Verify each recipient’s disposition of the copy." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**After closing a shared link, trace copies that recipients already downloaded.**

Only 2 of 6 closed links supported closure within the known scope. One had no downloads. In the other, forwarded copies had also been addressed.

Record recipients and the disposition of each copy by file version. Reopen the investigation if a new recipient emerges. Keep unverified copies marked as such and document the business owner’s decision on residual risk before closing the case.

Even if the original recipient confirms deletion, track the forwarded copy separately. Another person may be responsible for removing it.

</aside>

```mermaid
flowchart TD
  A{"Is the link closed and every known copy addressed?"} -->|Yes| D
  A -->|No| A2["Continue addressing access and copies"]
  A -->|Unknown| A3["Recover download records and locate copies"]
  D{"No further recipients or all follow-ups complete?"} -->|Yes| D1["Close only the verified scope"]
  D -->|No| D2["Follow up with remaining recipients"]
  D -->|Unknown| D3["Recover sharing records"]
```

Record file versions and delivery times per recipient and preserve necessary evidence. Confirm isolation, deletion or authorized retention with the owner and recipients. Retest the old link to catch a reopening like F.

Offline copies and photographs remain possible. Reopen the relevant investigation if another recipient emerges. Assess reporting and notification separately against the verified impact and applicable requirements.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/33-existing-copies/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/33-existing-copies/run2/observations.csv)

Checked December 19, 2026. AC-3.8 covers revocation, AC-21 sharing permissions and IR-4 incident handling. Here the response continues after link closure until known copies and onward transfers are accounted for.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3.8, AC-21, IR-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
