---
title: "What does a second security control actually add?"
description: "Count the routes a second control adds and the ones both controls miss."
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
  label: "02. What does a second security control actually add?"
  order: 2
related:
  - security/architecture/01-control-placement
  - security/architecture/04-outage-policy
---

One control reports blocking three transfers. A second also reports three. Can the budget review claim six blocked transfers?

[Try the cases](#decision-21) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/plan.json)

## Conditions for the exercise

<section id="decision-21" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;First only&quot;, &quot;Second only&quot;, &quot;Either control&quot;]" data-outcomes="[&quot;Blocked&quot;, &quot;Passed through&quot;, &quot;Unresolved&quot;]" data-start="3">

**Did the second device stop a missed request??**

Assume separate tests matched by request ID. Each request should be blocked. In the proposed arrangement either control can stop a transfer. A shared outage disables both by design.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Web request (A) | First match 1 · Second match 1 · Shared outage 0 |
| Scheduled send (B) | First match 1 · Second match 1 · Shared outage 0 |
| Legacy integration (C) | First match 1 · Second match 0 · Shared outage 0 |
| New integration (D) | First match 0 · Second match 1 · Shared outage 0 |
| Retry during outage (E) | First match 1 · Second match 1 · Shared outage 1 |
| Unsupported format (F) | First match 0 · Second match 0 · Shared outage 0 |
| Second record missing (G) | First match 0 · Second match Unknown · Shared outage 0 |
| Recovered evidence (H) | First match 0 · Second match 0 · Shared outage 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| First only | Blocked 3 · Passed through 5 · Unresolved 0 | D, G |
| Second only | Blocked 3 · Passed through 4 · Unresolved 1 | C |
| Either control | Blocked 4 · Passed through 3 · Unresolved 1 | None |

Both controls stop the web request (A) and scheduled send (B). The legacy route (C) is unique to the first control and the new route (D) to the second. That gives four distinct confirmed blocks. Adding the second control contributes one.

During the outage (E), both match conditions hold but the retry passes. Withhold credit for a missing second record (G). In the recovered example (H) neither control stopped the request.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Did the second device stop a missed request??"}
  A -->|Yes| B["Confirm the added route"]
  A -->|No| C["Separate overlap and shared failures"]
```

Replay routes missed by the first control. If both depend on one policy store or identity service, test that dependency failing. Verify legitimate transfers separately after recovery.

Retiring the new integration changes the value of that extra block. One high-impact route could also justify the investment. These eight cases cannot price disruption or estimate availability.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
