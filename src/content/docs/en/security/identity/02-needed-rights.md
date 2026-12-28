---
title: "How do you verify least privilege?"
description: "Use task tests alongside activity history to decide which grants to retain."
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
  label: "02. How do you verify least privilege?"
  order: 2
related:
  - security/identity/01-account-cutoff
  - security/agents/01-agent-scope
tags: [access, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A quarter-end privilege has been idle for a month. An automated report still exercises an old department’s read grant every day. Which would you remove?

[Try the cases](#decision-15) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 7 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/plan.json).

## Conditions for the exercise

<section id="decision-15" data-reasons="{&quot;A&quot;:&quot;Removing this right breaks the approved quarterly close.&quot;,&quot;B&quot;:&quot;Recent use belongs to a role that is no longer authorized.&quot;,&quot;C&quot;:&quot;Another role still allows the task to finish.&quot;,&quot;D&quot;:&quot;A recovery drill demonstrated the need.&quot;,&quot;E&quot;:&quot;Recover the test result after removal.&quot;,&quot;F&quot;:&quot;The task succeeded without the right on retest.&quot;,&quot;G&quot;:&quot;Removal breaks an approved payment.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Recent use&quot;, &quot;Required task test&quot;, &quot;Include drills&quot;]" data-outcomes="[&quot;Retain&quot;, &quot;Review removal&quot;, &quot;Unresolved&quot;]" data-start="0">

**Does removal break an approved task?**

An unused permission may still be needed at quarter end. Keep an approved right if removing it breaks required work or a drill confirms an emergency need. An untested task is not a failed test.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Quarter close (A) | Recent use no · Approved yes · Removal breaks task yes · Need confirmed in drill no |
| Old report (B) | Recent use yes · Approved no · Removal breaks task no · Need confirmed in drill no |
| Redundant read (C) | Recent use yes · Approved yes · Removal breaks task no · Need confirmed in drill no |
| Emergency restore (D) | Recent use no · Approved yes · Removal breaks task no · Need confirmed in drill yes |
| Missing test (E) | Recent use no · Approved yes · Removal breaks task unknown · Need confirmed in drill no |
| Retest succeeds (F) | Recent use no · Approved yes · Removal breaks task no · Need confirmed in drill no |
| Daily payment (G) | Recent use yes · Approved yes · Removal breaks task yes · Need confirmed in drill no |

</details>

</section>

<span id="what-changed"></span>

## Tasks that fail when a permission is removed

The seven permissions include one whose necessity surfaced only in a recovery drill.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Recent use | Retain 3 · Review removal 4 · Unresolved 0 | A, B, C, D, E |
| Required task test | Retain 2 · Review removal 4 · Unresolved 1 | D |
| Include drills | Retain 3 · Review removal 3 · Unresolved 1 | None |

Quarter close (A) has no recent use but fails without the grant. The old report (B) runs daily outside the current assignment. Recency reverses both decisions.

A redundant grant (C) can be removed on its own. Removing both roles may still break the task. Routine tests omit emergency restore (D). Leave missing evidence (E) open until the retest (F).

## Applying the decision

<aside id="key-takeaway" data-next="Remove a single permission from a test account and run required tasks, including close and emergency recovery." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Retain access required for quarter-end close. Check whether a daily permission still serves a current duty.**

The quarter-end test failed without the idle permission. The daily report belonged to the employee’s former team.

List required tasks with the business owner. Remove one grant from a test account. If a required task fails, restore just that grant to check the cause. Retire grants for work already handed over.

Include the next quarterly close in the review window. Omitting that task from the removal test leaves the interruption risk untested.

</aside>

```mermaid
flowchart TD
  A{"Has the owner approved this access?"} -->|Yes| D
  A -->|No| A2["Review for removal"]
  A -->|Unknown| A3["Recover the approval record"]
  D{"Does removal break a required task or did a drill show a need?"} -->|Yes| D1["Keep only necessary privileges"]
  D -->|No| D2["Review for removal"]
  D -->|Unknown| D3["Check test and drill evidence"]
```

Remove one grant at a time on a test identity. Exercise both required and prohibited actions. Record the prior role and restore approved access if a required task fails.

A failure after removal might reflect a broken dependency. Restore only the grant and repeat the same input with healthy dependencies. Task outcomes here are supplied fixtures.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/run2/observations.csv)

Checked December 19, 2026. AC-6.7 calls for reviewing whether assigned privileges are still needed. Removing a rarely used right and repeating a task or drill is the method chosen here.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-6.7](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
