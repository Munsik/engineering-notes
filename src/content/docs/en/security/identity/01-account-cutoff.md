---
title: "Does disabling an account cut off access immediately?"
description: "Check existing sessions and queued work at the same cutoff as new sign-ins."
translatedFrom: 4bfb43385025fea55d8def2e5e8966858595f11a
head:
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/recheck.mjs
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/compare.mjs
  - tag: link
    attrs:
      rel: stylesheet
      href: /engineering-notes/labs/security-decisions/compare.css
sidebar:
  label: "01. Does disabling an account cut off access immediately?"
  order: 1
related:
  - security/architecture/01-control-placement
  - security-detection/01-what-to-detect
---

A contract ends at 09:00. The operator shows a denied sign-in. What about a new statement request at 09:01 from a tab opened at 08:55? Or a queued job due at 09:04?

[Try the cases](#decision-04) · [Follow-up exercise](#recheck-04) · [Inputs and rules](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/plan.json)

## Conditions for the exercise

<section id="decision-04" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Block only new logins&quot;, &quot;Check current authority&quot;, &quot;Honor approved transfers&quot;]" data-outcomes="[&quot;Allow&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="2">

**Is personal authority still valid?**

Decide whether to allow each request. Personal authority ends at 09:00. Only explicitly transferred work may continue. Minutes are relative to 09:00. A prior credential can be a session or a token valid for that request. Current authority comes from a fresh lookup.

Pick a case from the synthetic records, then change the rule below. For yes/no fields, 1 means yes and 0 means no. Unknown means the record is unavailable.

| Case | Available evidence |
| --- | --- |
| Before cutoff (A) | Minute -1 · Prior credential 1 · Current authority 1 · Transferred 0 |
| New sign-in (B) | Minute 0 · Prior credential 0 · Current authority 0 · Transferred 0 |
| Existing session (C) | Minute 1 · Prior credential 1 · Current authority 0 · Transferred 0 |
| Issued token (D) | Minute 2 · Prior credential 1 · Current authority 0 · Transferred 0 |
| Personal job (E) | Minute 4 · Prior credential 1 · Current authority 0 · Transferred 0 |
| Transferred close (F) | Minute 4 · Prior credential 0 · Current authority 0 · Transferred 1 |
| Lookup failed on retry (G) | Minute 5 · Prior credential 1 · Current authority Unknown · Transferred 0 |
| Lookup restored (H) | Minute 6 · Prior credential 1 · Current authority 0 · Transferred 0 |

<div class="not-content" data-console data-pagefind-ignore>The table below also shows the recorded results.</div>

</section>

## What changed

Each rule ran on the same 8 synthetic cases. Read each row separately. The last column includes any disagreement with the predefined policy, including unresolved cases.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Block only new logins | Allow 6 · Deny 2 · Unresolved 0 | C, D, E, F, G, H |
| Check current authority | Allow 1 · Deny 6 · Unresolved 1 | F |
| Honor approved transfers | Allow 2 · Deny 5 · Unresolved 1 | None |

Reusing prior credentials lets the session (C), token (D) and personal job (E) through. The last observed allowance is the recovery check (H) at 09:06. Observation stops there, so six minutes is not a measured revocation delay.

A current-authority check allows no personal request after cutoff but also denies the transferred close (F). Hold the failed lookup (G) at 09:05 and check again after recovery to establish the final denial.

## Follow-up exercise · When the access cache disagrees with HR

<section id="recheck-04" data-recheck="{&quot;methods&quot;:[&quot;Cache or approval&quot;,&quot;Cutoff and identity&quot;],&quot;outcomes&quot;:[&quot;Allow&quot;,&quot;Deny&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Before cutoff&quot;,&quot;inputs&quot;:&quot;Minute from cutoff -1 · Cached grant 1 · Transfer approved 0 · Successor verified 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Allow&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Stale grant&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 2 · Cached grant 1 · Transfer approved 0 · Successor verified 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Deny&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Previous identity&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 2 · Cached grant 0 · Transfer approved 1 · Successor verified 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Deny&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Verified successor&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 2 · Cached grant 0 · Transfer approved 1 · Successor verified 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Allow&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Missing identity&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 2 · Cached grant 0 · Transfer approved 1 · Successor verified ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Cache updated&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 2 · Cached grant 0 · Transfer approved 0 · Successor verified 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Deny&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;At cutoff&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 0 · Cached grant 1 · Transfer approved 0 · Successor verified 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Deny&quot;}},&quot;start&quot;:&quot;B&quot;}">

Minute zero is the contract cutoff. The first check trusts cached authority or a transfer approval. The second rejects personal requests from the cutoff and verifies the successor for transferred jobs.

This separate set has 7 cases. IDs restart at A. For flags, 1 means yes, 0 means no and ? means unknown.

**Cache or approval → Cutoff and identity**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Before cutoff | Minute from cutoff -1 · Cached grant 1 · Transfer approved 0 · Successor verified 0 | Allow → Allow |
| B · Stale grant | Minute from cutoff 2 · Cached grant 1 · Transfer approved 0 · Successor verified 0 | Allow → Deny |
| C · Previous identity | Minute from cutoff 2 · Cached grant 0 · Transfer approved 1 · Successor verified 0 | Allow → Deny |
| D · Verified successor | Minute from cutoff 2 · Cached grant 0 · Transfer approved 1 · Successor verified 1 | Allow → Allow |
| E · Missing identity | Minute from cutoff 2 · Cached grant 0 · Transfer approved 1 · Successor verified ? | Allow → Unresolved |
| F · Cache updated | Minute from cutoff 2 · Cached grant 0 · Transfer approved 0 · Successor verified 0 | Deny → Deny |
| G · At cutoff | Minute from cutoff 0 · Cached grant 1 · Transfer approved 0 · Successor verified 0 | Allow → Deny |

</details>

</section>

In B the cache still grants access two minutes after expiry. C and D share a transfer approval. Only D runs as the successor. E stays unresolved until the executor can be identified.

This assumes an authoritative HR cutoff. If the job identity conflicts with that record, suspend the personal job and verify the handover before resuming.

## Applying the decision

```mermaid
flowchart TD
  Z{"Enough evidence to decide?"} -->|No| W["Defer and recover evidence"]
  Z -->|Yes| A{"Is personal authority still valid?"}
  A -->|Yes| B["Continue authorized personal work"]
  A -->|No| C["Verify transfer and new operator"]
```

Have the identity team record cutoff, last allowance and first denial per route. The scheduler owner should inspect queued identities, stop personal jobs and retest the transferred close.

Withhold the exception without evidence of a new owner. Logical time here cannot measure session lifetime, token propagation or a product’s disable behavior.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/run2/observations.csv)

Checked December 19, 2026. These sources inform the design. The cases and decision rules are specific to this exercise.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.3, AC-12, AC-3.8](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [RFC 7009 §2.1](https://www.rfc-editor.org/rfc/rfc7009.html#section-2.1) · Token revocation propagation

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/run2.json)
