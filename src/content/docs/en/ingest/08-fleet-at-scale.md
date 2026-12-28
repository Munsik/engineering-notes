---
title: "Rolling out policies and upgrades to large Elastic Agent fleets"
description: "After a Fleet policy or version change, match each canary’s sent sequence numbers to the collecting agent ID before expanding the rollout."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 08. Fleet at scale
  order: 8
tags: [ingest, changes, automation]
measuredVersions: ["9.5.4", "9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

After a container replacement, Fleet lists the same host twice. Both entries are `online`, and new log entries show up in search. Before you roll out to the next group, check which agent collected those logs after the switch.

:::note[Scope]
- This guide covers Elastic Stack 9.6 with self-managed Fleet Server. We checked the documentation on December 25, 2026. The lab used Fleet Server and agents on 9.5.x.
- Automatic upgrades by policy became generally available in Stack 9.1. The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list `Automatic agent binary upgrades` and reusable integration policies under Enterprise. Scheduled upgrades and per-policy output assignment are listed under Platinum and Enterprise for self-managed deployments and under Gold, Platinum and Enterprise for Hosted. Self-managed Platinum is for existing customers only. [Manual rollback](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent) for Fleet-managed Agents reached GA in 9.3. Check eligibility and the local copy of the previous installation separately.

[Policy polling test environment](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation)
:::

[Key takeaway](#key-takeaway)

## Fleet structure: policies, revisions, check-in

- Agents check in to Fleet Server with HTTP long-polling. By default, if there’s no configuration change or action to deliver, the agent checks in again after 5 minutes ([Agent health status](https://www.elastic.co/docs/reference/fleet/agent-health-status)). You can adjust this with the Fleet Server `server.timeouts.checkin_long_poll` setting ([Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)).
- Changing a policy creates a new revision, and that policy's Agents receive it in their next check-in response. Disconnected agents can lag behind.
- [Fleet](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent) shows `Healthy` when an agent has enrolled and checked in and no policy update or automatic binary update is in progress. The installed version can still be out of date. For `Unhealthy`, investigate errors or degraded functionality, such as missing permissions for an input. [Fleet Server](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability) marks an agent `Offline` after 5 minutes without a check-in. Extending the long poll leaves that threshold unchanged. The inactivity timeout determines when an `Offline` agent becomes `Inactive`.

## Policy design

A canary is a small group of agents that tests a change first. Consider these factors when splitting production policies.

| Split by | Why |
| --- | --- |
| OS | Integrations and paths differ. Mixing Windows and Linux in one policy lets errors from unused inputs cloud the status |
| Role (web, DB, receive-only, polling-only) | Collection targets differ. Agents polling the same scope may collect duplicates |
| Network zone | Outputs (Elasticsearch, Logstash) and proxies differ |
| Change risk | Keep a separate canary policy and apply changes there first |

Each agent belongs to one policy. To deploy [inputs that share a component](../04-syslog-udp/#inputs-that-share-a-component-affect-each-other) independently, consider a dedicated receiver host. Elastic supports [one direct installation per host](https://www.elastic.co/docs/reference/fleet/install-elastic-agents). Containerized agents on the same host need separate state volumes.

A [self-managed Fleet instance](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability) supports up to 1,000 agent policies across all Kibana spaces. [Elastic Cloud Serverless](https://www.elastic.co/docs/reference/fleet/agent-policy) supports up to 500. Before creating a policy for each host, see which hosts share a role and a rollout schedule.

## Order for rolling out changes

1. Test the change in a lab. Give a small canary group its own policy with production-equivalent inputs, outputs and monitoring.
2. Check for [integration policies shared across agent policies](https://www.elastic.co/docs/reference/fleet/agent-policy) and shared outputs. Editing either can affect production. If you cannot isolate the setting, keep the test out of production. Check subscription coverage for per-policy outputs and reusable integration policies.
3. Record the agent ID, policy ID, revision and version for each canary and each agent in the control group. If you reenroll a canary, record its old and new IDs together. Verify that the canary has the target policy and version and that the control remains unchanged.
4. Write new logs after the switch. Once the writer stops, [compare sent and stored sequence numbers](../05-count-reconciliation/) and identify the collector for each event. If the send log is missing, pause the rollout and request it from the sender. If no new logs appear, use the [flow dashboard](../06-flow-dashboard/) to locate when input and output diverged.

Check the [policy type](https://www.elastic.co/docs/reference/fleet/agent-policy). For a locked hosted policy, upgrade through the platform that manages the agent, such as Kubernetes or Elastic Cloud. From Stack 9.4, if an integration requires a minimum agent version, Fleet may [reassign the agent to a version-specific policy](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent) after the upgrade. Check the policy ID and revision you expect after reassignment.

A binary auto-upgrade percentage does not limit the scope of ordinary policy edits.

Be especially careful with output changes. Editing the existing output assigned to a policy, such as replacing a static IP address with a load balancer address for the same cluster, does not trigger re-collection. Registering a new output and assigning it to a policy makes Agent recreate its integrations and a new registry, so logs still on the source are likely to be sent again ([Considerations when changing outputs](https://www.elastic.co/docs/reference/fleet/fleet-settings-changing-outputs)). If the destination cluster is the same, edit the existing output, and assign a new output only when the destination really changes. The procedure is in [03](../03-no-gap-ingest/#when-changing-outputs-editing-and-replacing-are-different).

Two agents can use the same sequence number. In a [check of stored records](https://github.com/Munsik/engineering-notes/tree/d673d29a720619e2f18c82f976c717a6f15f03cb/labs/editorial-103/identity-check), we expected sequence 1 once from A and once from B. Changing the sender on the second document from B to A left the sequence numbers at 1 and 1. Pairing each number with its sender revealed a duplicate for A and a missing record for B. Changing the sender back restored both expected pairs. We indexed synthetic documents directly in self-managed Elasticsearch 9.6.0 Basic twice with the same results. This test cannot identify the cause of a retry by a real agent.

## Agent upgrades

| Method | Behavior | Source |
| --- | --- | --- |
| Immediately | Upgrades start immediately. Elastic advises against this option for batches of more than 10 agents. | [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent) |
| Maintenance window | Spread evenly over a time window you set | Same page |
| Rollout period for policy auto-upgrades | Applies when at least 10 agents are due for upgrade. The larger of 10 minutes or `number of Agents x 0.03` seconds | Same page |
| Automatic upgrades per policy (GA in 9.1) | Set a target version and percentage of active agents. New assignments change the target count. The automatic task runs every 30 minutes by default | Same page. Depends on subscription level |
| Rollback (GA in 9.3) | Rolls Fleet-managed Agents back to the previous version | Same page. Depends on subscription level |

- Agents within the rollout period show as `Updating` even before their upgrade starts (same page).
- Allow double the disk space during binary upgrades so both versions fit ([07](../07-collector-sizing/#elastic-agent)).
- Agent restarts during the upgrade. Upgrade receive-only Agents one at a time ([03](../03-no-gap-ingest/#agent)).

![The Agent upgrade dialog in Fleet. After selecting several Agents, you set the target version and a Rollout period (2 hours).](../../../../assets/ingest/ingest-fleet-upgrade.jpg)

The dialog shows three agents selected for an upgrade to 9.5.7 over two hours. It doesn’t tell you whether all three finished within that window. After the rollout, check the installed version and look for new events for each agent ID on your original list.

The [Kibana v9 bulk upgrade API](https://www.elastic.co/docs/api/kibana/v9/operation/operation-post-fleet-agents-bulk-upgrade) requires `agents` and `version` for `POST /api/fleet/agents/bulk_upgrade`. You need the `fleet-agents-all` privilege and the `kbn-xsrf` header. Save the target IDs before the rollout. If you set `rollout_duration_seconds`, the minimum is 600 seconds. The API also accepts a separate `batchSize` option. Neither `actionId` nor `count` in the response confirms completion on individual agents.

### Upgrade order

1. Check [installation and version restrictions](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent). Replace DEB or RPM packages and container images separately. For a new minor release through Fleet, check compatibility and upgrade Fleet Server first. Within the same minor release, agents can run a newer patch.
2. Upgrade the canary first. For example, observe normal delivery for a day before raising the policy auto-upgrade percentage to 10%, 50% and 100% in stages. Without that feature, use maintenance windows by policy. Scheduling a specific start time has separate subscription requirements.
3. Pause if problems appear. Manual rollback in Fleet requires both the previous and current versions to be at least 9.3.0. DEB and RPM packages are ineligible. Check your subscription and the previous installation files on disk, then roll back within seven days of the upgrade. When you select multiple agents, the rollback menu can be available even if some agents will fail. Roll back the canary first, then check each agent’s version and look for duplicates from re-ingestion.

Check [known issues](https://www.elastic.co/docs/release-notes/fleet-server/known-issues). On Fleet Server 9.5.5, the version in the lab, and 9.4.8, policy delivery can stall after a restart even when check-ins succeed. If `Updating` persists, look for `Waiting for initial configuration and composable variables` and check the actual revision. Fleet 9.4.6 and 9.5.3 can trigger a crash loop with a remote Elasticsearch monitoring output. Reproduce production monitoring settings on the canary.

Handle integration upgrades in the same order. Automatic upgrade settings and the risk of mapping changes are covered in [02](../02-where-to-parse/#operations).

## Policy propagation and image changes on one canary

On December 18, 2026, we ran Elasticsearch and Kibana 9.6.0, Fleet Server 9.5.5 and two 9.5.4 Agents on Rancher Desktop (arm64, 2 vCPUs, 5.79 GiB) under a trial license. A canary read a file. The control had a separate policy. We enabled Agent log monitoring on the canary, then the control, and disabled it in the same order. We ran two enable-and-disable cycles in total.

| Policy change | Canary seconds, runs 1 / 2 | Control seconds, runs 1 / 2 |
| --- | --- | --- |
| Enable log monitoring | 3.38 / 3.76 | 3.95 / 4.14 |
| Disable log monitoring | 4.41 / 3.72 | 3.67 / 3.94 |

We timed from sending the update until the Fleet list first showed both the target revision and `online`. The update request returned in 1.37–1.98 seconds. Confirming the revision took 3.38–4.41 seconds. The other policy's revision stayed unchanged in all eight tests. Even a fast confirmation leaves log delivery unverified. If confirmation is slow, separate the save time from the subsequent check-in. If another policy changes, stop expanding the rollout and check assignments. Two clients cannot predict rollout time for thousands of Agents.

<span id="what-happens-if-you-enroll-again-during-replacement"></span>

### Reenrollment during replacement

Both [containerized agents](https://www.elastic.co/docs/reference/fleet/elastic-agent-container) reported `upgradeable: false`, so we replaced the canary image. In both reenrollment trials, Fleet listed 9.5.4 and 9.5.5 as `online` at revision 6. The [second trial’s code](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/reenroll.py) selected entries with the hostname `canary`. The saved lists omit agent IDs. We can’t tell whether both agents read the file at once or when the older entry disappeared.

We kept the state volume and passed a fresh enrollment token with `FLEET_ENROLL=1`. Only the first trial kept writing logs during reenrollment. The [lab notes](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/README.md) report that selecting an entry by list order led to a timeout after 145 seconds even though logs from 9.5.5 were already searchable. The second reenrollment took place after the writer stopped in the image replacement test below. The version counts at that point covered earlier writes, with 600 events from 9.5.4 and 444 from 9.5.5. Compare only the agent lists across the two reenrollment trials.

### Identifying the collector after the switch

[Look up each agent in Kibana](https://www.elastic.co/docs/api/kibana/v9/operation/operation-get-fleet-agents-agentid) with `GET /api/fleet/agents/{agentId}`. Record `id`, `policy_id`, `policy_revision`, `status` and `last_checkin` from `item`, and check the version in Fleet. A document’s [`agent.id`](https://www.elastic.co/docs/reference/ecs/ecs-agent) can identify a Beat. Send test logs from one agent at a time to verify which field in the stored documents matches the Fleet enrollment ID.

[Include agent tags in events](https://www.elastic.co/docs/reference/fleet/agent-policy) became generally available in Stack 9.6. Enable it to find documents by canary tag. The setting is off by default. Self-managed deployments require both [Elastic Agent](https://www.elastic.co/docs/release-notes/elastic-agent) and [Fleet Server](https://www.elastic.co/docs/release-notes/fleet-server) 9.6 or later. On Serverless, Elastic manages Fleet Server, so check that the agent runs 9.6 or later. If both enrollments share a tag, the tag alone cannot tell you which one collected an event.

For this synthetic example, start a new run r after the switch. Write sequences 1 and 2 once each to file f on host h. Only the new enrollment, `new`, should collect this run. Count replays of older logs separately. The canary has the target policy, revision and version, and the control hasn’t changed. At the same cutoff, each sequence appears exactly once in search. The collector for sequence 1 is `new`.

| Collector for sequence 2 | Confirmed under the new ID | Next group |
| --- | --- | --- |
| New enrollment `new` | 2/2 | Proceed |
| Previous enrollment `old` | 1/2 | Hold and check input assignments for both enrollments |
| No ID recorded | 1/2 | Hold while the collector is unknown. Trace where the ID went missing |

Filtering on `new` from the outset hides sequence 2 in both of the last two cases. Search by run, host and file first, then check the collector for each sequence. Resending sequence 2 could duplicate a stored event. After resolving the issue, verify collection in a fresh run. [Decide whether to proceed](#key-takeaway).

[Synthetic collector examples and results](https://github.com/Munsik/engineering-notes/tree/7bba83b5bd66e134b9e69ea1db56a3d220d5fb2b/labs/editorial-103/collector-and-alert)

In [two Elasticsearch 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/582aa64c1163a9871eed52af7c76461bee4e7560/labs/editorial-103/collector-and-cardinality), we indexed synthetic documents containing just the sequence numbers and enrollment IDs. For event 2, we changed the ID from new to old, removed it, then restored the new ID. Every search returned two events. The number matching the new enrollment was 2, 1, 1 and 2 in each run. No Agent collected these events.

### Image changes with the original enrollment

In the main test we reused the existing enrollment and appended one synthetic 256-byte line roughly every 0.1 seconds. We selected the first poll where the searchable count exceeded the number of lines written before replacement and the target version was `online`. For 9.5.4 → 9.5.5, those polls occurred 20.13 and 20.03 seconds after shutdown began. On the return to 9.5.4, the times were 19.97 and 19.62 seconds. We recorded the timestamp after receiving the count and before asking Fleet for status. It tells us neither when the agent connected nor when the last line arrived. The Agent ID survived all four changes. Across the continuous file, all 1,044 sequence numbers from 000000 through 001043 arrived with zero omissions and zero duplicates.

The last poll before the first replacement recorded 113 lines in the file. After 20.13 seconds, the 289 searchable documents exceeded that threshold, but the writer had reached 308 lines. At the first poll that met both conditions for each replacement, subtracting the searchable count from the cumulative line count gave gaps of 19, 20, 16 and 15 events, in order.

For a large gap, check for delays in file reads, output delivery and search refresh. We read the search and writer counts sequentially, so the gap cannot establish queue depth or permanent loss. Even a zero gap can hide one missing sequence number offset by a duplicate. After the writer stops, refresh the index and verify that each sequence number appears exactly once.

Record the policy and agent IDs, version, interval, gaps, duplicates, next count time and owner in the handoff. The retained file allowed catch-up. We did not test UDP without replay, Fleet upgrade or rollback commands, CA rotation or network outages.

In a [separate synthetic test](https://github.com/Munsik/engineering-notes/tree/9c2371efd8a4815b28734f917ca57d20c341f087/labs/editorial-103/receipt-windows), we expected one event from each of two hosts. Replacing the first event from b with a second event from a left the total at two. Checking the host IDs exposed the missing host in both runs. We changed only the records selected for inspection, so the test cannot explain why a host stopped reporting.

Even when every host appears, check the sequence numbers. In a [synthetic Elasticsearch 9.6.0 Basic test](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/editorial-103/query-and-rollout), we expected sequences 1 and 2 once each from a and b. The four receipts from 0 ms up to but excluding 1,000 ms included two copies of b’s first event and no second event from b. Including the second event at 1,000 ms left the duplicate in place. Both runs warrant a hold. We queried synthetic receipts without replacing any agents.

[Use the results to decide whether to proceed](#key-takeaway)

[Procedure](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation) · [Policy polls](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/policy.json) · [Image changes and reconciliation](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/rollout.json) · [Re-enrollment trial 1](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/pilot.json) · [Trial 2](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/field-validation/reenroll.json)

## Rotating CAs and certificates

This [Fleet Server CA rotation](https://www.elastic.co/docs/reference/fleet/certificates-rotation) procedure replaces an expiring CA file at the same path. If you choose reenrollment instead, verify the enrollment IDs again because Fleet adds a new entry. With mutual TLS (mTLS), check trust settings on both sides.

- Agent does not support hot reloading of certificate and CA files. Changes take effect only after Agent restarts.
- Unlike Beats, it does not accept a CA directory or watch a directory for changes. It must point to a specific file.

The steps below cover agents verifying the Fleet Server certificate. If you’re also rotating client certificates for mTLS, add the new client CA to Fleet Server first. Retain the old client CA until every client has switched.

1. Add the new CA to the CA file Agent trusts (alongside the old CA). Restart Agent to apply it. With thousands of Agents, do this step policy by policy.
2. Replace the Fleet Server certificate and private key, then update its CA file. Restart the agent running Fleet Server.
3. Confirm that all Agents check in normally.
4. Once the agents no longer need the old CA, remove it from their CA files and restart them.

If you do it in reverse, Agents that do not know the new CA cannot connect the moment Fleet Server's certificate changes.

## Fleet Server availability

- The recommendation is to run several Fleet Servers behind a load balancer. Put the load balancer name and each host name in the certificate ([Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)).
- Increase the load balancer timeout to fit long-polling. Fleet Server's long-poll timeout defaults to 5 minutes, and the Fleet Server write timeout and Agent request timeout to 10 minutes. With these defaults, set the load balancer timeout to 10 minutes (same page).
- TLS pass-through is recommended, and health checks use `GET /api/status` (same page).
- Size it with the table in [07](../07-collector-sizing/#fleet-server).

## When the network goes down

- If only Fleet Server is unreachable, check the last check-in and the latest event at the destination separately.
- When the [memory queue](https://www.elastic.co/docs/reference/fleet/elasticsearch-output) for the Elasticsearch output fills up, it cannot accept new events. Both acknowledgments and dropped events free up space. Even if the queue shrinks after reconnection, reconcile sent and stored sequence numbers for the outage.
- Users cannot configure a disk queue on Agent ([Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)). For TCP, check sender backpressure, retries and buffer limits. For UDP, expect loss when the receive buffer overflows ([04](../04-syslog-udp/)).
- If rotation leaves unread files inaccessible during an outage, you may lose those events. In zones where the network drops often, keep logs longer.

## Operational checks

For built-in alerts on 9.2 and later, have an eligible subscription or trial license in place before installing or upgrading Agent. Verify that [built-in alert rules](https://www.elastic.co/docs/reference/fleet/alert-templates) are enabled.

| Item | Where to look |
| --- | --- |
| Offline or unhealthy Agents | Fleet Agent list, built-in rules "Offline status" and "Unhealthy status" |
| Repeated restarts | Built-in rule "Excessive restarts" |
| Upgrade progress | The upgrade status screen in Fleet |
| Known issues | [Fleet Server known issues](https://www.elastic.co/docs/release-notes/fleet-server/known-issues), [Elastic Agent release notes](https://www.elastic.co/docs/release-notes/elastic-agent) |

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If all you’ve confirmed is policy delivery, pause the rollout.** For every sequence sent after the switch, verify which enrollment collected it.

Both versions appeared `online` in the reenrollment trials. In the example, only the new enrollment should collect two events. If either carries the old ID, check input assignments even when both sequences are present. A missing ID leaves the collector unknown. In either case, avoid resending events already in storage.

For each canary, record the enrollment ID, target policy, revision and version, file, run interval, gaps, duplicates, and who will check again and when. Proceed once the control remains unchanged and the records show that every canary running the target configuration collected each expected sequence exactly once in a fresh interval.

</aside>

| Situation | Recommendation |
| --- | --- |
| Mixed hosts | Split policies by OS, role and network zone. Dedicated policies for polling |
| Policy changes | Lab → canary policy → production policies |
| Output changes | For the same cluster, edit the existing output. Assigning a new output means planning for re-collection, with a canary and a policy-by-policy rollout |
| Canary policy | Match production output and monitoring conditions while isolating the setting under test |
| Upgrades | For a new minor release, upgrade Fleet Server first and verify the canary before expanding |
| CA rotation | Add the new CA and restart agents → replace the Fleet Server certificate and restart its agent → verify check-ins → restart agents if you remove the old CA |
| Fleet Server | Two or more, adjusted load balancer timeouts, `/api/status` health checks |

## References

- [Agent health status](https://www.elastic.co/docs/reference/fleet/agent-health-status)
- [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)
- [Rotate SSL/TLS CA certificates](https://www.elastic.co/docs/reference/fleet/certificates-rotation)
- [Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)
