---
title: "Is revoking access enough after a file has been shared?"
description: "Trace existing copies and onward sharing after closing a link."
translatedFrom: 5d41c848217e79ca4620d513ea39cee42bd38620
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
---

A shared link sent to the wrong recipient has been disabled. The recipient downloaded the file yesterday and forwarded it. Can the team close recovery after a failed link test?

[Try the cases](#decision-33) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/33-existing-copies/plan.json)

## Conditions for the exercise

<section id="decision-33" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;]}" data-methods="[&quot;Link only&quot;, &quot;First copy&quot;, &quot;Follow the chain&quot;]" data-outcomes="[&quot;Close known scope&quot;, &quot;Continue response&quot;, &quot;Unresolved&quot;]" data-start="1">

**Is the link closed with all known copies and recipients accounted for?**

Decide whether work on the known distribution chain can close. Require link revocation, resolved known copies and completed follow-up for downstream recipients. A confirmed absence of copies needs no deletion. A verified absence of further recipients satisfies follow-up.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| No download (A) | Revoked 1 · Copied 0 · Copy resolved Unknown · Follow-up complete 1 |
| Local copy remains (B) | Revoked 1 · Copied 1 · Copy resolved 0 · Follow-up complete 1 |
| Forward unresolved (C) | Revoked 1 · Copied 1 · Copy resolved 1 · Follow-up complete 0 |
| Recipient list missing (D) | Revoked 1 · Copied 1 · Copy resolved 1 · Follow-up complete Unknown |
| Follow-up complete (E) | Revoked 1 · Copied 1 · Copy resolved 1 · Follow-up complete 1 |
| Link reopened (F) | Revoked 0 · Copied 1 · Copy resolved 1 · Follow-up complete 1 |
| Download log unavailable (G) | Revoked 1 · Copied Unknown · Copy resolved 0 · Follow-up complete 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Link only | Close known scope 6 · Continue response 1 · Unresolved 0 | B, C, D, G |
| First copy | Close known scope 4 · Continue response 2 · Unresolved 1 | C, D |
| Follow the chain | Close known scope 2 · Continue response 3 · Unresolved 2 | None |

Of six disabled links, only A and E qualify for closure within the known scope. A has evidence of no downloads. E has records of action on copies already distributed. The same decision rests on different evidence.

B leaves a copy with the first recipient. In C the first copy was addressed, but the next recipient still needs follow-up. D lacks a recipient list. G lacks download history. Each gap calls for a different record.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Is the link closed with all known copies and recipients accounted for?"}
  A -->|Yes| B["Close the known distribution chain"]
  A -->|No| C["Follow outstanding paths"]
```

Record file versions and delivery times per recipient and preserve necessary evidence. Confirm isolation, deletion or authorized retention with the owner and recipients. Retest the old link to catch a reopening like F.

Offline copies and photographs remain possible. Reopen the relevant investigation if another recipient emerges. Assess reporting and notification separately against the verified impact and applicable requirements.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/33-existing-copies/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/33-existing-copies/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3.8, AC-21, IR-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
