---
title: "Rolling out policies and upgrades to large Elastic Agent fleets"
description: "Start with a small group. Verify agent health and event flow before expanding a rollout, and test connectivity during a Fleet Server outage."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
sidebar:
  label: 08. Fleet at scale
  order: 8
---

Fleet reports a healthy Agent after a policy change, yet the latest log from its host hasn’t advanced. Check the management connection and the data path separately before rolling out to the next group.

:::note[Scope]
- Fleet, Fleet Server and Elastic Agent 9.x, written mainly for self-managed Fleet Server. The official documentation was rechecked in November 2026.
- Automatic upgrades by policy became generally available in Stack 9.1. The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list `Automatic agent binary upgrades` under Enterprise. [Manual rollback](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent) for Fleet-managed Agents reached GA in 9.3. Check eligibility and the local copy of the previous installation separately.

[Policy polling test environment](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation)
:::

[Key takeaway](#key-takeaway)

## Fleet structure: policies, revisions, check-in

- Agents check in to Fleet Server with HTTP long-polling. The request stays open until a configuration change or action comes up, or until 5 minutes pass, and then Agent requests again ([Agent health status](https://www.elastic.co/docs/reference/fleet/agent-health-status)).
- Changing a policy creates a new revision, and that policy's Agents receive it in their next check-in response. That is why a policy change spreads to all of the policy's Agents almost at once.
- The time it takes for `Offline` to become `Inactive` is set by the inactivity timeout (same page).

## Policy design

This is the guide I use.

| Split by | Why |
| --- | --- |
| OS | Integrations and paths differ. Mixing Windows and Linux in one policy lets errors from unused inputs cloud the status |
| Role (web, DB, receive-only, polling-only) | Collection targets differ. Polling integrations on several Agents collect the same data more than once |
| Network zone | Outputs (Elasticsearch, Logstash) and proxies differ |
| Change risk | Keep a separate canary policy and apply changes there first |

An Agent belongs to only one policy, so splitting policies means splitting Agents. If you want to change different kinds of collection on the same host on different schedules (for example, high-volume syslog reception and the server's own logs), you need separate Agents ([04](../04-syslog-udp/#inputs-that-share-a-component-affect-each-other)).

The recommended limit is 1,000 policies per Fleet. More than that can slow down the Fleet UI ([Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)).

Use the same values per integration for common settings, and limit what differs per policy to outputs, network and role-specific integrations. Once you have more than a few dozen policies, the same change has to be repeated across many of them, so manage them with the API or Terraform.

## Order for rolling out changes

1. Validate the change in a lab policy.
2. Apply it to a canary policy (a few Agents) with the same integrations as production, and check Agent status and collection counts.
3. Apply it to production policies. If a policy is large, split its Agents across several policies and apply the change one policy at a time.
4. At each stage, watch the flow dashboard from [06](../06-flow-dashboard/) and Agent status.

There is no feature to apply a change to only some Agents within one policy first, so staged rollouts are built by splitting policies.

Be especially careful with output changes. Editing the settings of the output assigned to a policy (hosts, load balancer address, TLS) does not trigger re-collection. Registering a new output and assigning it to a policy makes Agent recreate its integrations and a new registry, so logs still on the source are likely to be sent again ([Considerations when changing outputs](https://www.elastic.co/docs/reference/fleet/fleet-settings-changing-outputs)). If the destination cluster is the same, edit the existing output, and assign a new output only when the destination really changes. The procedure is in [03](../03-no-gap-ingest/#when-changing-outputs-editing-and-replacing-are-different).

## Agent upgrades

| Method | Behavior | Source |
| --- | --- | --- |
| Immediately | The selected Agents upgrade right away. The documentation advises against it for batches of more than 10 | [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent) |
| Maintenance window | Spread evenly over a time window you set | Same page |
| Automatic rollout | Applied automatically for 10 or more Agents. The larger of 10 minutes or `number of Agents x 0.03` seconds | Same page |
| Automatic upgrades per policy (GA in 9.1) | Set a target version and percentage on the policy | Same page. Depends on subscription level |
| Rollback (GA in 9.3) | Rolls Fleet-managed Agents back to the previous version | Same page. Depends on subscription level |

- Agents within the rollout period show as `Updating` even before their upgrade starts (same page).
- During an upgrade, disk needs to be twice the size of Agent ([07](../07-collector-sizing/#elastic-agent)).
- Agent restarts during the upgrade. Upgrade receive-only Agents one at a time ([03](../03-no-gap-ingest/#agent)).

![The Agent upgrade dialog in Fleet. After selecting several Agents, you set the target version and a Rollout period (2 hours).](../../../../assets/ingest/ingest-fleet-upgrade.jpg)

In Kibana 9.5.5 we selected several Agents and opened the upgrade dialog under Actions. Rollout period offered Immediately and 1, 2, 4, 8, 12 or 24 hours. The dialog says offline Agents upgrade when they reconnect. Canceling an upgrade in progress and restoring the previous version after completion are separate operations.

Recommended order:

1. Check that Fleet Server, Kibana and Elasticsearch support the target version. Upgrade Fleet Server first.
2. Upgrade the Agents in the canary policy and watch them for at least a day.
3. Raise the percentage in stages with automatic upgrades per policy (for example 10%, 50%, 100%). Without that feature, split by policy with maintenance windows.
4. Pause further rollout if a problem appears. On 9.3 or later, try a rollback on a canary only if the subscription supports it and the host still has the previous installation files. They typically remain for seven days. Check the host, then verify that input and output counts rise again after rollback.

Always check known issues in step 1. For example, Fleet 9.4.6 and 9.5.3 had a problem where Agents in policies that used a remote Elasticsearch output as the Agent monitoring output went into a crash loop right after starting or after a policy change. The workaround was to switch the monitoring output to the default Elasticsearch output, and it was fixed in 9.4.7 and 9.5.4 ([Fleet Server known issues](https://www.elastic.co/docs/release-notes/fleet-server/known-issues)). Problems like this appear only with specific combinations of settings, so keep the canary policy identical to production down to the output and monitoring settings.

Handle integration upgrades in the same order. Automatic upgrade settings and the risk of mapping changes are covered in [02](../02-where-to-parse/#operations).

## Policy propagation and image changes on one canary

On December 18, 2026, we ran Elasticsearch and Kibana 9.6.0, Fleet Server 9.5.5 and two 9.5.4 Agents on Rancher Desktop (arm64, 2 vCPUs, 5.79 GiB). A canary read a file. The control had a separate policy. We enabled Agent log monitoring on the canary, then the control, and disabled it in the same order. We repeated the cycle twice.

| Policy change | Canary seconds, runs 1 / 2 | Control seconds, runs 1 / 2 |
| --- | --- | --- |
| Enable log monitoring | 3.38 / 3.76 | 3.95 / 4.14 |
| Disable log monitoring | 4.41 / 3.72 | 3.67 / 3.94 |

We timed from sending the update until the Fleet list first showed both the target revision and `online`. The update request returned in 1.37–1.98 seconds. Confirming the revision took 3.38–4.41 seconds. The other policy's revision stayed unchanged in all eight tests. If propagation is slow, separate the save time from the subsequent check-in. If another policy changes, stop expanding the rollout and check assignments. Two clients cannot predict rollout time for thousands of Agents.

<span id="what-happens-if-you-enroll-again-during-replacement"></span>

### Reenrollment during replacement

Both [containerized Agents](https://www.elastic.co/docs/reference/fleet/elastic-agent-container) reported `upgradeable: false`. We changed image tags on the canary. This leaves Fleet's in-place upgrade and rollback commands untested. Even with the state volume preserved, passing a fresh enrollment token and `FLEET_ENROLL=1` again left two `online` entries with the same hostname and different versions in both trials. The hostname alone could not identify the active collector.

In the main test we reused the existing enrollment and appended one 256-byte line roughly every 0.1 seconds. Starting at shutdown, we waited for the target version to be `online` and for the searchable count to exceed the number sent before replacement. The **9.5.4 → 9.5.5** changes took **20.13 / 20.03 seconds**. Returning to **9.5.4** took **19.97 / 19.62 seconds**. These times include shutdown, startup, batching and refresh. The Agent ID survived all four changes. Across the continuous file, all 1,044 sequence numbers arrived with zero omissions and zero duplicates.

The first replacement met the test condition after 20.13 seconds. The file had 308 lines and the search count was 289. Across the four replacements the observed differences were 19, 20, 16 and 15. We read the search and writer counts sequentially. The difference measures neither exact queue depth nor permanent loss.

Before expanding the rollout, check the version and Agent ID, then reconcile sequence numbers for a closed input interval. A retained file allows catch-up. These results do not cover UDP inputs without replay.

[Procedure](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) · [Policy polls](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/policy.json) · [Image changes and reconciliation](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/rollout.json) · [Re-enrollment trial 1](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/pilot.json) · [Trial 2](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/reenroll.json)

## Rotating CAs and certificates

The constraints from the official documentation ([Rotate SSL/TLS CA certificates](https://www.elastic.co/docs/reference/fleet/certificates-rotation)):

- Agent does not support hot reloading of certificate and CA files. Changes take effect only after Agent restarts.
- Unlike Beats, it does not accept a CA directory or watch a directory for changes. It must point to a specific file.

Because of these constraints, CA rotation follows an order with an overlap period where both the new and old CAs are trusted.

1. Add the new CA to the CA file Agent trusts (alongside the old CA). Restart Agent to apply it. With thousands of Agents, do this step policy by policy.
2. Replace Fleet Server's certificate with one signed by the new CA, and restart it.
3. Confirm that all Agents check in normally.
4. Remove the old CA from the CA file and restart.

If you do it in reverse, Agents that do not know the new CA cannot connect the moment Fleet Server's certificate changes.

## Fleet Server availability

- The recommendation is to run several Fleet Servers behind a load balancer. Put the load balancer name and each host name in the certificate ([Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)).
- Increase the load balancer timeout to fit long-polling. Fleet Server's long-poll timeout defaults to 5 minutes, and the Fleet Server write timeout and Agent request timeout to 10 minutes (same page).
- TLS pass-through is recommended, and health checks use `GET /api/status` (same page).
- Size it with the table in [07](../07-collector-sizing/#fleet-server).

## When the network goes down

- While Agent cannot reach its output, it queues events in its memory queue. When the queue is full, file inputs stop reading and wait, then continue once the connection is back.
- Users cannot configure a disk queue on Agent ([Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)). So I plan on the assumption that sources other than files (TCP and UDP reception) lose data that arrives after the queue fills ([04](../04-syslog-udp/)).
- If log rotation deletes files while the network is down, that data is lost too. In zones where the network drops often, keep logs longer.

## Operational checks

| Item | Where to look |
| --- | --- |
| Offline or unhealthy Agents | Fleet Agent list, built-in rules "Offline status" and "Unhealthy status" |
| Repeated restarts | Built-in rule "Excessive restarts" |
| Upgrade progress | The upgrade status screen in Fleet |
| Known issues | [Fleet Server known issues](https://www.elastic.co/docs/release-notes/fleet-server/known-issues), Elastic Agent release notes |

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Expand a Fleet rollout only after checking data volume from the pilot group.**

Management connectivity and delivery can change independently. If healthy agents stop sending events, pause the rollout and inspect the output path.

</aside>

| Situation | Recommendation |
| --- | --- |
| Mixed hosts | Split policies by OS, role and network zone. Dedicated policies for polling |
| Policy changes | Lab → canary policy → production policies |
| Output changes | For the same cluster, edit the existing output. Assigning a new output means planning for re-collection, with a canary and a policy-by-policy rollout |
| Canary policy | Identical to production, down to the output and monitoring settings |
| Upgrades | Fleet Server first, then canary, then expand the percentage in stages |
| CA rotation | Add the new CA and restart → replace Fleet Server's certificate → remove the old CA |
| Fleet Server | Two or more, adjusted load balancer timeouts, `/api/status` health checks |

## References

- [Agent health status](https://www.elastic.co/docs/reference/fleet/agent-health-status)
- [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)
- [Rotate SSL/TLS CA certificates](https://www.elastic.co/docs/reference/fleet/certificates-rotation)
- [Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)
