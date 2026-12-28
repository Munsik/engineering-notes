---
title: "What should we detect? Designing SIEM use cases"
description: "For suspected data loss, compare approved recipients with actual deliveries. Count false alarms and missed losses in the same simulated transfers."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
head:
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-detection/demo.mjs
  - tag: link
    attrs:
      rel: stylesheet
      href: /engineering-notes/labs/security-detection/lab.css
sidebar:
  label: 01. What should we detect?
  order: 1
related:
  - access/03-audit-log
  - detection/01-trustworthy-alerting
  - search/11-agent-traces
tags: [alerts, protection]
measuredVersions: []
lastReviewed: '2026-12-28'
---
The audit team sends 80,000 customer transactions to an accounting firm. A branch employee uploads 20 to personal cloud storage. Which transfer should an analyst investigate first?

Both teams at this fictional bank may read the records. The bank approved the audit package and the recipient account in advance. It prohibits storing customer data in personal accounts.

A security information and event management (SIEM) system brings records from multiple sources together. For your first rule, would you trigger an alert on the download count or on the receiving account?

:::note[Scope and exercises]
These are synthetic examples. The checks run in your browser. The Kibana Query Language (KQL) examples target Elastic Security 9.x on self-managed clusters and Elastic Cloud Hosted. We checked the rule documentation and subscriptions on December 20, 2026.
[Classify an event](#triage-lab) · [Compare rules](#rule-lab) · [Key takeaway](#key-takeaway) · [Reproduce the tests](https://github.com/Munsik/engineering-notes/tree/main/labs/security-detection)
:::

## Three questions for a detection workshop

| Question | Applied to customer records |
| --- | --- |
| **What are we protecting?** | Keep customer transactions out of unauthorized hands. |
| **What does the business allow?** | Audit staff may send the approved extract to the designated accounting firm's account. |
| **What evidence would justify an investigation?** | Evidence from the same transfer must show that the file contains customer data and that a personal account received it. |

The analyst needs the sending account, the type of data, the destination and the outcome. If the workflow allows exceptions, add the approval history.

In an isolated test, use a file with one fictional transaction. Change only the recipient, from an approved corporate account to a personal one. If both transfers trigger an alert, the rule may be matching the cloud domain alone.

When several rules compete for the first slot, ask which one covers a serious gap that people can still act on. If both staff and agents send through a single export service, compare approvals there first. If a personal browser can bypass the service, verify endpoint coverage before claiming both paths are covered.

### Choose the first rule

```mermaid
flowchart TD
    A["Choose a critical workflow and asset"] --> B{"Can existing rights cause the harm?"}
    B -->|No| C["Monitor new grants and policy changes"]
    B -->|Yes| D{"Can the owner define acceptable use?"}
    D -->|No| E["Agree on permitted use with the owner"]
    D -->|Yes| F{"Can logs show a violation?"}
    F -->|No| G["Collect missing events and identifiers"]
    F -->|Yes| H{"Can analysts act before the harm?"}
    H -->|Yes| I["Detect the earlier action and intervene"]
    H -->|No| J["Block before transfer and detect bypasses or failed blocks"]
```

A cloud service approved for work might also accept personal accounts. A proxy log containing only the service domain cannot distinguish the accounts. Adjusting a threshold won't fix that. Check whether endpoint data loss prevention (DLP) or cloud audit logs identify the file and the organization that owns the destination account.

If an upload takes seconds, an analyst has little chance to prevent the first exposure after receiving an alert. Where possible, use endpoint or cloud controls to block uploads to personal accounts before they start. Use the SIEM to look for devices outside policy coverage, transfers that succeeded despite a blocking policy, and uploads of the same file via a different route after a block.

## Consider both the asset and the access path

Suppose you rank the customer database above a contractor's workstation. Where would you put the first alert if that workstation can reach an administration server with export rights?

| Observation | Interpretation and response |
| --- | --- |
| The contractor account can access the admin server | A path exists. Review whether the contractor needs access. |
| After sign-in, the contractor receives export privileges outside the approved assignment | Investigate the grant and session immediately. A grant alone says nothing about which records were read. |
| The session starts a raw export | Find out whether the job can be stopped and which records it covers. |
| Personal storage receives the file | Stop further transfers and review sharing and access logs. |

For each hop, write down **what the account can now do that it couldn't do before**. Three relays might leave privileges unchanged. One group membership could enable an export of the entire ledger.

Use asset criticality to decide which workflows to protect. Set alert severity based on what happened and the potential impact. Here the unauthorized grant warrants investigation well before a bulk query appears.

## Apply the same questions to three scenarios

The data stays the same. The source of authorization changes.

| Scenario | Permitted use | First detection candidate |
| --- | --- | --- |
| External intrusion | Contractors may view aggregates only | Grant of raw export rights outside the approved assignment |
| Insider data loss | An employee may read assigned records but cannot send them to personal storage | Successful personal upload of customer data |
| AI agent | The user can send email but delegated only a summary | Attempted or completed external send during a summary-only task |

### Requiring failed logins can hide intrusions

Stolen credentials can work on the first attempt. If every scenario begins with five failed logins followed by success, even a subsequent privilege grant may go unnoticed. [Mandiant's UNC5537 investigation](https://cloud.google.com/blog/topics/threat-intelligence/unc5537-snowflake-data-theft-extortion) documented access to Snowflake customer environments using stolen customer credentials.

Distinguish the administrator making a grant from the account receiving it. Link the grantee to the identity running the export. Use session issuance records where role changes alter the name. Keep a separate export rule for compromised accounts that already hold the privilege.

### Read permission does not establish permission to transfer

An employee may download a file while helping a customer and still lack permission to move it to a personal account. [The US Department of Justice summary of trial evidence](https://www.justice.gov/usao-ndca/pr/former-google-engineer-found-guilty-economic-espionage-and-theft-confidential-ai) describes confidential files uploaded to a personal cloud account during employment.

Name the alert “Customer data uploaded to personal cloud storage.” A compromised account or an honest mistake could explain the action. Check for other transfers of the same file and external sharing links before drawing conclusions about intent.

### User permissions can exceed an agent's assignment

An agent asked to summarize last month's transactions writes a report and emails it. The user has permission to send mail and the API works as designed. Did the user delegate sending on this particular job?

If the workflow records the assignment as summary only, have it block the send request before the tool runs. [OWASP ASI02](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/) recommends least privilege per tool and approval before consequential actions. Link the task and tool call IDs to the message ID in the mail system. Distinguish API acceptance from completed external delivery.

Reading an external document immediately before sending is insufficient evidence of indirect prompt injection. Investigate what the document instructed and whether those instructions influenced the tool call.

## Combine conditions into a decision

For these three customer data scenarios, first check the action's outcome. If it succeeded, compare the action with the policy and approval in effect at the time. Success means **the action named in the rule actually completed**, whether that action is a grant, upload or email delivery.

```mermaid
flowchart TD
    A{"Action outcome?"}
    A -->|Blocked| B["Record the attempt and check retries"]
    A -->|Unknown| C["Review the source records"]
    A -->|Succeeded| D{"Prohibited without exception?"}
    D -->|Yes| E["High · Investigate now"]
    D -->|No| F{"Within approved scope?"}
    F -->|No| E
    F -->|Unknown| C
    F -->|Yes| G["No alert from this rule"]
```

If personal storage is forbidden without exception, a confirmed upload warrants action even during an approval service outage. For partner transfers that allow exceptions, an unavailable approval service leaves authorization unresolved.

Blocked attempts can warrant their own investigation. Repeated denials followed by a successful transfer of the same file under a different identity make a separate use case. This tree evaluates a single attempt.

### Exercise 1. Triage one attempt

Start with a completed upload to a prohibited destination. Change only the outcome to blocked. Next, try an allowed partner with an unavailable approval record. Which evidence should the analyst request?

<div id="triage-lab" class="sd-lab not-content" data-pagefind-ignore>Enable JavaScript to try these decisions. The tree above covers each branch.</div>

### Example rule specification

| Field | Design |
| --- | --- |
| Name | Unauthorized external transfer of customer data |
| Required conditions | Customer data **AND** upload completed **AND** (prohibited destination **OR** approval mismatch) |
| Approval fields | Sender, work item, object ID and version, permitted operation, destination account or organization, validity period |
| Evidence and joins | DLP or cloud audit events plus approval history. Link transfer ID, attempt ID and file version |
| Investigation context | Volume, time of day, unfamiliar device, recent grants and other transfers of the same file |
| Severity and response | High. Verify the recipient and file, assess containment and escalate to incident response as warranted |
| Tests | Approved bulk transfer, unauthorized small upload, denial, unavailable approval service, recipient changed after approval |

**Separate required conditions from investigation context.** Requiring a large transfer from a new device outside business hours misses a small daytime transfer from a familiar workstation.

### One transfer, two attempts

The first upload was blocked. Three minutes later the same user successfully uploaded the same file to the same account. Suppose both attempts match one rule within the same [alert suppression window](https://www.elastic.co/docs/solutions/security/detect-and-alert/alert-suppression). Grouping by user and filename alone can leave the success without a separate alert. The source event is still available. Use separate rules for denials and successes or include the outcome in the grouping fields. The immediate investigation rule in the appendix matches only completed transfers, so it skips the initial denial.

The [self-managed](https://www.elastic.co/subscriptions) and [Hosted](https://www.elastic.co/subscriptions/cloud) tables list detection alert suppression under Platinum and Enterprise. For entity risk scoring, they list Platinum and Enterprise on self-managed deployments and Enterprise on Hosted. Only existing customers can renew or expand self-managed Platinum subscriptions. Check your subscription and user privileges separately.

| Event time | Attempt | Treatment |
| --- | --- | --- |
| 10:00 | T42 / 1 · blocked | Keep the denial and look for retries. |
| 10:02 | T42 / 2 · request accepted | Wait for the final outcome. Open a review if it misses the agreed deadline. |
| 10:03 | T42 / 2 · stored in personal storage | Investigate immediately. Link to the earlier denial under T42. |
| 10:04 | T42 / 2 · same storage event replayed | Deduplicate the source event ID. Keep the confirmed success. |

Use a stable transfer ID for the investigation and a separate attempt ID for each outcome. A new destination or a retry with a new ID needs its own check. For a missing outcome, derive the review deadline from normal receipt latency and how soon another transfer can happen. A late receipt updates the open case. The table is a design example, separate from the 20 single attempts below.

## What a stricter rule missed

We tested 20 synthetic cases. Ten placed data under unauthorized control, seven were authorized deliveries and three were blocked. The target was immediate investigation of a realized loss. A rule for blocked attempts would use a different ground truth.

Only an immediate investigation counts as an alert for scoring. A loss with an alert is a true positive (TP). An alert without a loss is a false positive (FP). A loss without an immediate alert is a false negative (FN), even if it went to the review queue. A case with neither a loss nor an alert is a true negative (TN).

### Exercise 2. Inspect the cases that changed

Start with approval mismatch. Predict what happens to false positives and misses when you require a linked read within 15 minutes. Reset and try adding the personal storage ban instead.

<div id="rule-lab" class="sd-lab not-content" data-pagefind-ignore>Enable JavaScript to compare conditions. The table below shows six reference results.</div>

| Condition after confirmed delivery | TP | FP | FN |
| --- | ---: | ---: | ---: |
| At least 3 hops | 2 | 3 | 8 |
| At least 1,000 rows | 2 | 3 | 8 |
| Recipient other than the original audit firm | 4 | 1 | 6 |
| Approval mismatch | 7 | 1 | 3 |
| Mismatch **AND** a linked read within 15 minutes | 3 | 1 | 7 |
| Mismatch **OR** violation of a blanket ban on personal storage | 8 | 1 | 2 |

Compare rows four and five. Requiring a read before the transfer seemed likely to reduce false positives. The false positive remained and four detections disappeared. Two reads occurred 30 minutes earlier, one was missing and one belonged to a different transaction. Keep the prior read as context for investigators and leave it out of the trigger in this case.

The last rule still missed two cases. A missing receipt sent one to review. In the other, an attacker already controlled the accounting firm's account. All sender-side fields used in the exercise were identical for this case (E5) and an authorized delivery (E7). The next evidence has to come from recipient-side sign-ins and file access.

The false positive I4 is worth investigating too. The export was authorized, but the SIEM still had the old approval. Do not exempt the audit team to silence it. Check the approval version and replication lag. If the snapshot cannot be trusted, route it to review until the history is reconciled.

:::note[Scope]
From [the lab directory](https://github.com/Munsik/engineering-notes/tree/main/labs/security-detection), run `python3 check_detection.py` on Python 3.10 or later. Add `--csv` for individual decisions. The last condition was developed after reviewing misses and retested on the same cases. Two runs produced identical per-case decisions. A miss here includes cases sent to review instead of immediate investigation. The 50% loss rate was chosen for testing. These checks do not estimate production detection rates.
:::

## Before deployment

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**In this exercise, requiring a recent read missed four more losses without eliminating a single false positive.**

Restricting investigations to transfers with a read in the preceding 15 minutes cut detections from 7 to 3 of the 10 simulated losses. Both rules flagged 1 of the 10 other attempts in error.

Test the rule by changing only the recipient account. If an approved transfer and an unauthorized one look identical, first capture the evidence that ties the destination account to the approval.

Investigate transfers outside the approved scope even when the read log is missing.

</aside>

Before paging, run in parallel without notifications over a period that includes month-end. Have the business owner sample both alerts and unalerted transfers. Record missed violations, unresolved cases and minutes spent per case. A team with 90 minutes available per day and six minutes per review can handle about 15 reviews. If the rule sends 40, investigate recurring misclassifications and missing data before raising thresholds. These are planning examples.

Ask the business owner for one recent approved transfer. Hold the sender, file and time constant. **Change only the destination to a personal account.** Identify the exact field that changes and its source. Use a test file in place of customer data.

- If the records **distinguish the two transfers**, build the rule around that difference.
- If they **look alike**, collect the missing evidence.
- If the transfer **finishes before an analyst can act**, locate a control that can block it before sending.

## Appendix 1. Elastic Security 9.x example

Assume the export service compares approval history with upload results and produces one decision document per attempt. If systems lack a common identifier, propagate a trace ID from the original request. A similar time and the same username can match unrelated files. The custom `transfer.*` fields use the `keyword` mapping. Use a [custom query rule](https://www.elastic.co/docs/solutions/security/detect-and-alert/custom-query) with [KQL](https://www.elastic.co/docs/reference/query-languages/kql).

### Immediate investigation

```text
transfer.classification: "restricted" and
transfer.result: "delivered" and
(transfer.scope: "mismatch" or transfer.destination_policy: "forbidden")
```

Set `scope` to `match`, `mismatch` or `unknown` using the approval valid at transfer time. Reserve `forbidden` for unconditional prohibitions and `delivered` for confirmed destination storage. The producer performs the approval comparison. KQL filters the resulting documents.

### Review required

```text
transfer.classification: "restricted" and
(transfer.result: "unknown" or
 (transfer.result: "delivered" and transfer.scope: "unknown" and
  not transfer.destination_policy: "forbidden"))
```

A reliable negative lookup showing no valid approval counts as a mismatch. A failed lookup or a delayed approval log leaves scope unknown.

Set `result` to `unknown` after the receipt deadline or when delivery and denial logs conflict. Neither query detects a missing document. Reconcile the export ledger with indexed transfer and attempt IDs.

Consider a [correlation rule in Event Query Language (EQL)](https://www.elastic.co/docs/solutions/security/detect-and-alert/eql) when order matters, such as an export starting after a grant in the same session. [Asset criticality](https://www.elastic.co/docs/solutions/security/advanced-entity-analytics/asset-criticality) and [entity risk scoring](https://www.elastic.co/docs/solutions/security/advanced-entity-analytics/entity-risk-scoring) inform triage. Set [rule severity](https://www.elastic.co/docs/solutions/security/detect-and-alert/common-rule-settings) and document response and escalation criteria in the [investigation guide](https://www.elastic.co/docs/solutions/security/detect-and-alert/write-investigation-guides).

Use [rule preview](https://www.elastic.co/docs/solutions/security/detect-and-alert/validate-and-test-rules) across month-end and audit periods to estimate alert volume. Preview creates no alerts. The scheduled rules in the test below did create alerts. Review [execution history and gaps](https://www.elastic.co/docs/solutions/security/detect-and-alert/monitor-rule-executions) and measure time from alert to intervention separately.

## Alerts from scheduled rules

We ran the test on a self-managed Elastic Security 9.6.0 cluster with a [trial license](https://github.com/Munsik/engineering-notes/blob/1385ae12791d482b78b8d7897335cc45baf6816e/labs/field-validation/lab.py). We did not repeat it on Elastic Cloud Hosted or with another subscription tier.

In each of two runs we loaded the same 20 synthetic cases into separate indices for the KQL searches and the scheduled rules. The rules searched the preceding 15 minutes once a minute. The 15-minute window limits the search by document timestamp. Neither query requires a file read within 15 minutes before a transfer.

The proposed response plan rates an immediate investigation as High. In the test, all four rules used `low` severity and a risk score of 21. We configured neither notifications nor suppression. Comparing source IDs tells us nothing about notification latency or how the system would group retries.

In both runs the source IDs from the searches and the scheduled alerts matched. Nine cases needed immediate investigation and two went to review (E6 and A6). Under the [approval-only policy](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/trials.md), I5 went to review because the approval lookup failed. The scheduled rules also applied a blanket ban on personal storage. Confirmed delivery to a personal account moved I5 to immediate investigation.

Eight of the nine immediate alerts corresponded to a labeled loss, giving precision of 8/9 (88.9%). Those alerts caught eight of the ten losses, giving recall of 8/10 (80%). For low precision inspect authorized cases. For low recall check missing receipts and the unresolved queue. Repeating the same 20 cases cannot estimate production detection rates. We precomputed approval matching and performed no external transfers or blocking.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [kql1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/kql1.json) · [kql2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/kql2.json) · [siem.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/siem.json)

## Appendix 2. ATT&CK mapping and research

Use ATT&CK to identify overlooked actions during design and record what tests actually verified. These examples reflect the [v18 changes to Detection Strategies and Analytics](https://attack.mitre.org/resources/updates/updates-october-2025/) and use [v20.1](https://attack.mitre.org/resources/versions/). The questions are our own. We tested only the scenarios described above.

| Technique and strategy | Validation question |
| --- | --- |
| Cloud accounts [T1078.004](https://attack.mitre.org/techniques/T1078/004/) · [DET0546](https://attack.mitre.org/detectionstrategies/DET0546/) | Can we detect access without failed logins and avoid assuming a grant proves compromise? |
| Cloud storage [T1567.002](https://attack.mitre.org/techniques/T1567/002/) · [DET0570](https://attack.mitre.org/detectionstrategies/DET0570/) | Can we identify small personal uploads as well as bulk transfers? |
| Indirect prompt injection [T1698](https://attack.mitre.org/techniques/T1698/) · [DET0942](https://attack.mitre.org/detectionstrategies/DET0942/) | Can we trace retrieved content and the agent's next action within the same task? |
| AI-enabled exfiltration [T1700](https://attack.mitre.org/techniques/T1700/) | Can we distinguish a tool request from actual delivery? |

### Selected sources

- **Assets and paths.** [NIST CSF 2.0 ID.AM-05](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf), [SP 800-61 Rev. 3 DE.AE-03 and 04](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf) and [ASD's joint SIEM logging guidance](https://www.cyber.gov.au/publication/priority-logs-for-siem-ingestion-practitioner-guidance). [Zhang et al., IEEE CSF 2025](https://hxnguyen.github.io/files/Rethinking_Attack_Path_Management_A_New_Metric_for_Choke_Points_in_Attack_Graphs_CSF_2025.pdf) studied shortcomings of shortest-path choke points in Active Directory graphs. The paper does not derive a live alert score.
- **Alert interpretation.** [Yang et al., USENIX Security 2024, Table 4](https://www.usenix.org/system/files/usenixsecurity24-yang-limin.pdf) classified 3,422,763 of 14,429,534 alerts (23.72%) at one security operations center as unknown. They kept unknowns distinct from false positives. [Virkud et al., at the same conference](https://www.usenix.org/conference/usenixsecurity24/presentation/virkud) showed that rules sharing ATT&CK labels may cover different threats.
- **Insider data loss.** [MITRE](https://insiderthreat.mitre.org/wp-content/uploads/2024/06/MITREInTResearchSolutions-CyberUAM2023Analyses-24-1647_2024-05-24.pdf) identified 13 potentially useful sequences among 5,957,005 candidates. The denominator counts sequences. It cannot establish the fraction of people or incidents a detector would find. [A 154-employee experiment by Doodson et al.](https://www.sciencedirect.com/science/article/abs/pii/S0167404826003561) assigned participants tasks with benign or malicious intent. Most exfiltration and evasion techniques were weak indicators of intent on their own. Keep the 154 participants separate from the sequence count above. We used the public abstract ahead of the January 2027 issue.
- **AI agents.** [OpenAI's Atlas test](https://openai.com/index/hardening-atlas-against-prompt-injection/), [AgentDojo](https://papers.neurips.cc/paper_files/paper/2024/file/97091a5177d8dc64b1da8bf3e1f6fb54-Paper-Datasets_and_Benchmarks_Track.pdf) and [SecFid](https://proceedings.mlr.press/v306/hermon26a.html) inform tests of safe task completion. An agent translating a forwarding instruction should translate the text faithfully without sending the message.
- **Further reading.** [Practical Purple Teaming, chapter 3](https://nostarch.com/download/PracticalPurpleTeaming_chapter3.pdf) provides background on testing individual actions. Check the synthetic inputs and run records for the results of this exercise.

The review focuses on material made public between December 18, 2023 and December 18, 2026. For paywalled sources, we used public abstracts, tables of contents and previews.
