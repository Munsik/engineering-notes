---
title: "Does disabling an account cut off access immediately?"
description: "Check existing sessions and queued work at the same cutoff as new sign-ins."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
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
tags: [access]
measuredVersions: []
lastReviewed: '2026-12-28'
---

A contract ends at 09:00. The operator shows a denied sign-in. What about a new statement request at 09:01 from a tab opened at 08:55? Or a queued job due at 09:04?

[Try the cases](#decision-04) · [Follow-up exercise](#recheck-04) · [Key takeaway](#key-takeaway)

**Exercise setup** · December 19, 2026 · The first exercise compares rules on 8 synthetic cases with fixed [inputs and decision criteria](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/plan.json).

## Conditions for the exercise

<section id="decision-04" data-reasons="{&quot;A&quot;:&quot;The contract and access are still valid.&quot;,&quot;B&quot;:&quot;Personal sign-in ends at the cutoff.&quot;,&quot;C&quot;:&quot;An existing session cannot authorize a new request after the cutoff.&quot;,&quot;D&quot;:&quot;The token remains but personal authority has ended.&quot;,&quot;E&quot;:&quot;Scheduling before expiry does not extend authority to execution time.&quot;,&quot;F&quot;:&quot;The close was formally transferred. The follow-up also verifies the operator.&quot;,&quot;G&quot;:&quot;Restore the lookup and verify authority at execution time.&quot;,&quot;H&quot;:&quot;The restored lookup confirms the grant has ended.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;Block only new logins&quot;, &quot;Check current authority&quot;, &quot;Honor approved transfers&quot;]" data-outcomes="[&quot;Allow&quot;, &quot;Deny&quot;, &quot;Unresolved&quot;]" data-start="2">

**Is personal authority still valid?**

Personal access ends at 09:00. Only formally transferred work can continue after that. Compare an existing session or token with a fresh check of permission at execution time.

<div class="not-content" data-console data-pagefind-ignore>Open the case list and compare it with the results below.</div>

<details class="sd-all">
<summary>View all cases and inputs</summary>

| Case | Available evidence |
| --- | --- |
| Before cutoff (A) | Action at 08:59 · Existing session or token yes · Authorized now yes · Transferred no |
| New sign-in (B) | Action at 09:00 · Existing session or token no · Authorized now no · Transferred no |
| Existing session (C) | Action at 09:01 · Existing session or token yes · Authorized now no · Transferred no |
| Issued token (D) | Action at 09:02 · Existing session or token yes · Authorized now no · Transferred no |
| Personal job (E) | Action at 09:04 · Existing session or token yes · Authorized now no · Transferred no |
| Transferred close (F) | Action at 09:04 · Existing session or token no · Authorized now no · Transferred yes |
| Lookup failed on retry (G) | Action at 09:05 · Existing session or token yes · Authorized now unknown · Transferred no |
| Lookup restored (H) | Action at 09:06 · Existing session or token yes · Authorized now no · Transferred no |

</details>

</section>

<span id="what-changed"></span>

## The last allowed request after deactivation

The eight request times are simulated. At 09:04, E and F differ in both prior credentials and handover status.

| Rule | Decisions (8 cases) | Differs from policy |
| --- | --- | --- |
| Block only new logins | Allow 6 · Deny 2 · Unresolved 0 | C, D, E, F, G, H |
| Check current authority | Allow 1 · Deny 6 · Unresolved 1 | F |
| Honor approved transfers | Allow 2 · Deny 5 · Unresolved 1 | None |

Reusing prior credentials lets the session (C), token (D) and personal job (E) through. The last observed allowance is the recovery check (H) at 09:06. Observation stops there, so six minutes is not a measured revocation delay.

A current-authority check allows no personal request after cutoff but also denies the transferred close (F). Hold the failed lookup (G) at 09:05 and check again after recovery to establish the final denial.

## Follow-up exercise · When the access cache disagrees with HR

<section id="recheck-04" data-recheck="{&quot;methods&quot;:[&quot;Cache or approval&quot;,&quot;Cutoff and identity&quot;],&quot;outcomes&quot;:[&quot;Allow&quot;,&quot;Deny&quot;,&quot;Unresolved&quot;],&quot;reference&quot;:&quot;Policy target&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;Before cutoff&quot;,&quot;inputs&quot;:&quot;Minute from cutoff -1 · Cached grant 1 · Transfer approved 0 · Successor verified 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Allow&quot;,&quot;display&quot;:&quot;Minute from cutoff -1 · Cached grant yes · Transfer approved no · Successor verified no&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;Stale grant&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 2 · Cached grant 1 · Transfer approved 0 · Successor verified 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Minute from cutoff 2 · Cached grant yes · Transfer approved no · Successor verified no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;Previous identity&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 2 · Cached grant 0 · Transfer approved 1 · Successor verified 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Minute from cutoff 2 · Cached grant no · Transfer approved yes · Successor verified no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;Verified successor&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 2 · Cached grant 0 · Transfer approved 1 · Successor verified 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Allow&quot;,&quot;display&quot;:&quot;Minute from cutoff 2 · Cached grant no · Transfer approved yes · Successor verified yes&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;Missing identity&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 2 · Cached grant 0 · Transfer approved 1 · Successor verified ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Unresolved&quot;,&quot;display&quot;:&quot;Minute from cutoff 2 · Cached grant no · Transfer approved yes · Successor verified unknown&quot;,&quot;target&quot;:&quot;?&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;Cache updated&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 2 · Cached grant 0 · Transfer approved 0 · Successor verified 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Minute from cutoff 2 · Cached grant no · Transfer approved no · Successor verified no&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;At cutoff&quot;,&quot;inputs&quot;:&quot;Minute from cutoff 0 · Cached grant 1 · Transfer approved 0 · Successor verified 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;The cutoff ends personal authority. A transferred job still requires a verified successor.&quot;,&quot;reference&quot;:&quot;Deny&quot;,&quot;display&quot;:&quot;Minute from cutoff 0 · Cached grant yes · Transfer approved no · Successor verified no&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

Minute zero is the contract cutoff. The first check trusts cached authority or a transfer approval. The second rejects personal requests from the cutoff and checks that the approved successor actually runs the transferred job.

This separate set has 7 cases. IDs restart at A.

**Cache or approval → Cutoff and identity**

<div class="not-content" data-replay data-pagefind-ignore>Expand the table below to see the inputs and results.</div>

<details>
<summary>All additional inputs and both results</summary>

| Case | Inputs | Results in order |
| --- | --- | --- |
| A · Before cutoff | Minute from cutoff -1 · Cached grant yes · Transfer approved no · Successor verified no | Allow → Allow |
| B · Stale grant | Minute from cutoff 2 · Cached grant yes · Transfer approved no · Successor verified no | Allow → Deny |
| C · Previous identity | Minute from cutoff 2 · Cached grant no · Transfer approved yes · Successor verified no | Allow → Deny |
| D · Verified successor | Minute from cutoff 2 · Cached grant no · Transfer approved yes · Successor verified yes | Allow → Allow |
| E · Missing identity | Minute from cutoff 2 · Cached grant no · Transfer approved yes · Successor verified unknown | Allow → Unresolved |
| F · Cache updated | Minute from cutoff 2 · Cached grant no · Transfer approved no · Successor verified no | Deny → Deny |
| G · At cutoff | Minute from cutoff 0 · Cached grant yes · Transfer approved no · Successor verified no | Allow → Deny |

</details>

</section>

In B the cache still grants access two minutes after expiry. C and D share a transfer approval. Only D runs as the successor. E stays unresolved until the executor can be identified.

This assumes an authoritative HR cutoff. If the job identity conflicts with that record, suspend the personal job and verify the handover before resuming.

## Applying the decision

<aside id="key-takeaway" data-next="Check which account used each session, token or scheduled job around the cutoff." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Deny the former operator’s session even after handover approval. Test that the successor can run the close.**

The same handover approval covered two test runs. The former operator’s run was denied and the successor’s was allowed.

For sign-ins, sessions, tokens and scheduled jobs, record the last success and first denial around cutoff. If no denial was observed, leave the time access actually ended unverified. Let the transferred job continue only after matching the actual operator to the approved successor.

Give new sign-ins, existing sessions and scheduled work separate entries in the handover. Copying the sign-in denial time into all three entries hides any remaining access window.

</aside>

The chart uses the follow-up policy. In the first exercise, G lacks a current access decision. In the follow-up, G is a personal request that the HR cutoff alone rules out.

```mermaid
flowchart TD
  A{"Was this task formally transferred?"} -->|Yes| B
  A -->|No| D
  A -->|Unknown| C["Hold and recover the transfer approval"]
  B{"Is the approved successor running it?"} -->|Yes| B1["Allow only the transferred task"]
  B -->|No| B2["Deny execution"]
  B -->|Unknown| B3["Hold and verify the operator"]
  D{"Before cutoff with valid personal access?"} -->|Yes| D1["Allow only authorized personal work"]
  D -->|No| D2["Deny the personal request"]
  D -->|Unknown| D3["Hold and verify HR and access records"]
```

Have the identity team record cutoff, last allowance and first denial per route. The scheduler owner should inspect queued identities, stop personal jobs and retest the transferred close.

Withhold the exception without evidence of a new owner. Logical time here cannot measure session lifetime, token propagation or a product’s disable behavior.

## Experiment and sources

Two runs using Python 3.12.16 and SQLite 3.55.0 produced identical CSV files. The same author designed the cases and reference decisions. This comparison cannot estimate production accuracy.

[Reproduce the runs](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [Run 1](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/run1/observations.csv) · [Run 2](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/run2/observations.csv)

Checked December 19, 2026. Check account disabling (AC-2.3), session termination (AC-12) and access revocation (AC-3.8) separately. The contract in this exercise ends at 09:00. A successful token revocation request alone cannot establish when every service stopped accepting the token.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.3, AC-12, AC-3.8](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [RFC 7009 §2.1](https://www.rfc-editor.org/rfc/rfc7009.html#section-2.1) · Token revocation propagation

Two fresh processes produced identical additional records. The controls replay those observations.

[Protocol](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/README.md) · [Runner](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/replay.py) · [Inputs](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/plan.json) · [Reference](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/expected.json) · [Run 1](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/run1.json) · [Run 2](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/run2.json)
