---
title: "How do you verify least privilege?"
description: "Use task tests alongside activity history to decide which grants to retain."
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
  label: "02. How do you verify least privilege?"
  order: 2
related:
  - security/identity/01-account-cutoff
  - security/agents/01-agent-scope
---

A quarter-end privilege has been idle for a month. An automated report still exercises an old department’s read grant every day. Which would you remove?

[Try the cases](#decision-15) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/plan.json)

## Conditions for the exercise

<section id="decision-15" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;Recent use&quot;, &quot;Required task test&quot;, &quot;Include drills&quot;]" data-outcomes="[&quot;Retain&quot;, &quot;Review removal&quot;, &quot;Unresolved&quot;]" data-start="0">

**Does removal break an approved task??**

Each row is a current grant. Retain an approved right when removing it breaks a required task. A dedicated drill can justify emergency access. An untested task is not a failed test.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Quarter close (A) | Recent use 0 · Approved 1 · Removal breaks task 1 · Drill justified 0 |
| Old report (B) | Recent use 1 · Approved 0 · Removal breaks task 0 · Drill justified 0 |
| Redundant read (C) | Recent use 1 · Approved 1 · Removal breaks task 0 · Drill justified 0 |
| Emergency restore (D) | Recent use 0 · Approved 1 · Removal breaks task 0 · Drill justified 1 |
| Missing test (E) | Recent use 0 · Approved 1 · Removal breaks task Unknown · Drill justified 0 |
| Retest succeeds (F) | Recent use 0 · Approved 1 · Removal breaks task 0 · Drill justified 0 |
| Daily payment (G) | Recent use 1 · Approved 1 · Removal breaks task 1 · Drill justified 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 7 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (7 cases) | Differs from policy |
| --- | --- | --- |
| Recent use | Retain 3 · Review removal 4 · Unresolved 0 | A, B, C, D, E |
| Required task test | Retain 2 · Review removal 4 · Unresolved 1 | D |
| Include drills | Retain 3 · Review removal 3 · Unresolved 1 | None |

Quarter close (A) has no recent use but fails without the grant. The old report (B) runs daily outside the current assignment. Recency reverses both decisions.

A redundant grant (C) can be removed on its own. Removing both roles may still break the task. Routine tests omit emergency restore (D). Leave missing evidence (E) open until the retest (F).

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Does removal break an approved task??"}
  A -->|Yes| B["Keep the required scope"]
  A -->|No| C["Check drills and overlapping roles"]
```

Remove one grant at a time on a test identity. Exercise both required and prohibited actions. Record the prior role and restore approved access if a required task fails.

A failure after removal might reflect a broken dependency. Restore only the grant and repeat the same input with healthy dependencies. Task outcomes here are supplied fixtures.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-6.7](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
