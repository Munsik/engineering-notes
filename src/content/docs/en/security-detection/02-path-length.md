---
title: "Does a longer attack path mean greater risk?"
description: "Choose between a scheduled report with four handoffs and a payroll read with just one."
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
  label: "02. Does a longer attack path mean greater risk?"
  order: 2
related:
  - security-detection/01-what-to-detect
  - security/architecture/01-control-placement
---

Two alerts arrive. A report passed through four systems on its way to accounting. A support account read payroll directly. Which one warrants a call to the payroll owner now?

[Try the cases](#decision-03) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/03-path-length/plan.json)

## Conditions for the exercise

<section id="decision-03" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;0&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;]}" data-methods="[&quot;At least three handoffs&quot;, &quot;Privilege gain outside scope&quot;, &quot;Out-of-scope read&quot;]" data-outcomes="[&quot;Investigate now&quot;, &quot;Other queue&quot;, &quot;Unresolved&quot;]" data-start="0">

**Is there evidence of a raw read??**

Here the queue is for confirmed reads of raw records outside an approved scope. A new entitlement without a read goes to an access review. Count each transfer between systems as one handoff.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Scheduled report (A) | Handoffs 4 · Privilege gain 0 · Out of scope 0 · Raw read 1 |
| Support read (B) | Handoffs 1 · Privilege gain 0 · Out of scope 1 · Raw read 1 |
| New grant (C) | Handoffs 4 · Privilege gain 1 · Out of scope 1 · Raw read 0 |
| New grant used (D) | Handoffs 4 · Privilege gain 1 · Out of scope 1 · Raw read 1 |
| Missing read log (E) | Handoffs 1 · Privilege gain 0 · Out of scope 1 · Raw read Unknown |
| Retry denied (F) | Handoffs 1 · Privilege gain 0 · Out of scope 1 · Raw read 0 |
| Authorized emergency check (G) | Handoffs 2 · Privilege gain 1 · Out of scope 0 · Raw read 1 |
| Read confirmed after recovery (H) | Handoffs 1 · Privilege gain 0 · Out of scope 1 · Raw read 1 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| At least three handoffs | Investigate now 3 · Other queue 5 · Unresolved 0 | A, B, C, E, H |
| Privilege gain outside scope | Investigate now 2 · Other queue 6 · Unresolved 0 | B, C, E, H |
| Out-of-scope read | Investigate now 3 · Other queue 4 · Unresolved 1 | None |

The support read (B) and the scheduled report (A) switch places. Counting handoffs puts the four-step report first. The support account used an existing right, so a search for new grants also misses it.

The grant (C) and its use (D) have identical paths and privilege changes. The ledger read separates them. Treating missing evidence (E) as no read hides the access confirmed after recovery (H). Those two snapshots count as separate cases.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Is there evidence of a raw read??"}
  A -->|Yes| B["Investigate reads outside scope"]
  A -->|No| C["For a grant alone, review whether to revoke"]
```

For a privacy investigation, match the support ticket to the ledger read first. Identify the fields returned and any copies, then restrict access as needed.

A team trying to prevent the first read may prioritize the unused grant (C). After revocation, verify that the same request fails. These cases cannot estimate compromise likelihood or harm.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/03-path-length/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/03-path-length/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · RA-3, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
