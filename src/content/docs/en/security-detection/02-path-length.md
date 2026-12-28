---
title: "Does a longer attack path mean greater risk?"
description: "For payroll exposure, check which account read the ledger and whether its duties allowed that read before prioritizing by the number of handoffs."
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
  label: "02. Does a longer attack path mean greater risk?"
  order: 2
related:
  - security-detection/01-what-to-detect
  - security/architecture/01-control-placement
tags: [protection, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A routine accounting report involved four handoffs between systems. A support account read payroll directly. Which alert would you take to the payroll owner first?

[Try the cases](#decision-03) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/03-path-length/plan.json).

## Conditions for the exercise

<section id="decision-03" data-reasons="{&quot;A&quot;:&quot;Four hops led to a read within scope.&quot;,&quot;B&quot;:&quot;The support account read raw data outside scope in just one hop.&quot;,&quot;C&quot;:&quot;Access expanded without a read. Review the grant.&quot;,&quot;D&quot;:&quot;Expanded rights were used to read raw data outside scope.&quot;,&quot;E&quot;:&quot;Recover the read log to verify access.&quot;,&quot;F&quot;:&quot;The retry failed to read the data. Record the attempt separately.&quot;,&quot;G&quot;:&quot;The emergency check stayed within its approval.&quot;,&quot;H&quot;:&quot;The recovered log confirms an out-of-scope read.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;0&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;]}" data-methods="[&quot;At least three handoffs&quot;, &quot;Privilege gain outside scope&quot;, &quot;Out-of-scope read&quot;]" data-outcomes="[&quot;Investigate now&quot;, &quot;Other queue&quot;, &quot;Unresolved&quot;]" data-start="0">

**Is there evidence of a raw read?**

Investigate confirmed reads of payroll records outside the approved scope first. Review unused grants separately. Count one handoff each time a request moves from one system to another.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Scheduled report (A) | Handoffs 4 · Privilege gain no · Out of scope no · Raw read yes |
| Support read (B) | Handoffs 1 · Privilege gain no · Out of scope yes · Raw read yes |
| New grant (C) | Handoffs 4 · Privilege gain yes · Out of scope yes · Raw read no |
| New grant used (D) | Handoffs 4 · Privilege gain yes · Out of scope yes · Raw read yes |
| Missing read log (E) | Handoffs 1 · Privilege gain no · Out of scope yes · Raw read unknown |
| Retry denied (F) | Handoffs 1 · Privilege gain no · Out of scope yes · Raw read no |
| Authorized emergency check (G) | Handoffs 2 · Privilege gain yes · Out of scope no · Raw read yes |
| Read confirmed after recovery (H) | Handoffs 1 · Privilege gain no · Out of scope yes · Raw read yes |

</details>

</section>

<span id="what-changed"></span>

## The payroll read missed by counting handoffs

In cases C and D, the request passes between systems four times and the account gains a new privilege. Only the payroll read differs.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| At least three handoffs | Investigate now 3 · Other queue 5 · Unresolved 0 | A, B, C, E, H |
| Privilege gain outside scope | Investigate now 2 · Other queue 6 · Unresolved 0 | B, C, E, H |
| Out-of-scope read | Investigate now 3 · Other queue 4 · Unresolved 1 | None |

The support read (B) and the scheduled report (A) switch places. Counting handoffs puts the report with four handoffs first. The support account used an existing right, so a search for new grants also misses it.

The grant (C) and its use (D) have identical paths and privilege changes. The ledger read separates them. In E, the read log is missing, so the read remains unconfirmed. In H, restoring the read log revealed an out-of-scope read. We counted E and H separately because the available evidence differed.

## Applying the decision

<aside id="key-takeaway" data-next="Use the job ID to compare the payroll fields read with the fields approved." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**For a payroll exposure investigation, start with the support account that read the source records directly.**

The report with four handoffs was within the approved scope. The support account used existing access to read payroll data outside its remit.

Match the job ID to the ledger audit log to establish who read which fields. If the goal is to prevent the first read, review unused new grants for revocation too.

Record the number of handoffs separately from the payroll fields actually read. Until you identify those fields, the extent of exposure remains unknown.

</aside>

```mermaid
flowchart TD
  A{"Was raw payroll data read outside the approved scope?"} -->|Yes| A1["Investigate and establish what was read"]
  A -->|No| A2["Review any new grants separately"]
  A -->|Unknown| A3["Recover the read log"]
```

For a privacy investigation, match the support account’s job ID to the ledger read log. Identify which fields the account read and where copies of the source records remain. Restrict access as needed.

A team trying to prevent the first read may prioritize the unused grant (C). After revocation, repeat the same ledger read with the same account and verify that access is denied. These cases cannot estimate compromise likelihood or harm.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/03-path-length/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/03-path-length/run2/observations.csv)

Checked December 19, 2026. RA-3 covers risk assessment and AU-6 covers audit review. We give priority to out-of-scope reads of raw payroll records. Neither control sets a hop threshold for that queue.

[NIST SP 800-53 Rev. 5 (5.2.0) · RA-3, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
