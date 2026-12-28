---
title: "Choosing a patch version from an Elastic security advisory"
description: "Match affected versions and conditions in the advisory to the components you run. For a bundled JDK issue, check which JDK the process actually uses."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 09. Security advisories
  order: 9
tags: [changes, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-21'
---

A scanner finds a JDK named in a security advisory in the Elasticsearch installation directory. Is it the one serving order searches? Before scheduling emergency maintenance, check what the process is running and which conditions the advisory specifies.

:::note[Scope]
- Reviewed on December 21, 2026 for patch decisions on self-managed Elastic Stack 9.x. We distinguish the [reports collected on 9.6.0](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/inventory.json) from a [replay with synthetic inputs](https://github.com/Munsik/engineering-notes/blob/74836db21030ccda8065bc4d183815a6beee2f2c/labs/change/inventory-scope/README.md).
- The [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes the Fleet app and Elastic Agent in Basic. Check API privileges separately. We did not install a patch or change subscription tiers in this test.
:::

[Key takeaway](#key-takeaway)

## Version ranges and applicability conditions

Read the [Elastic Security Advisory (ESA)](https://www.elastic.co/product-security) for the advisory ID, CVE, affected products and versions, severity, fixes and mitigations. A dependency issue may carry the upstream CVE. Assign someone to review notices from the [announcements forum](https://discuss.elastic.co/c/announcements/security-announcements/31) or its [RSS feed](https://discuss.elastic.co/c/announcements/security-announcements.rss).

| Evidence | What to record |
| --- | --- |
| The running version is in range and all required conditions hold. | Plan remediation. Check the fixed versions and any interim measures the advisory offers. |
| Configuration and runtime records show a required feature is off. | Document where and when the condition was absent. Reassess before enabling it. |
| Some nodes did not respond or their versions are missing. | Keep them in scope as unverified. Assign an owner and a deadline for the next check. |

## Checking the running JDK

The [nodes info API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info) requires the cluster privilege `monitor` or `manage`. Compare the response with the expected node list and check for failed nodes.

```console
GET _nodes/jvm,plugins?filter_path=_nodes,nodes.*.name,nodes.*.version,nodes.*.jvm.version,nodes.*.jvm.using_bundled_jdk,nodes.*.plugins.name,nodes.*.plugins.version
```

A true value for `jvm.using_bundled_jdk` indicates that the node uses the bundled JDK. As [Elastic explains](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/installing-elasticsearch), Elasticsearch uses only a subset of JVM features. Even when the file version matches, check whether Elasticsearch uses the affected feature. Failing to find an ESA does not establish safety either.

For a separately installed JDK, compare `ES_JAVA_HOME` with the observed `jvm.version`. Check the [support matrix](https://www.elastic.co/support/matrix) and the JDK supplier’s advisories. If applicability is unclear, collect the runtime versions and a redacted scanner report and follow [Elastic’s product security inquiry process](https://www.elastic.co/product-security).

## What the inventory covers

The [inventory script](https://github.com/Munsik/engineering-notes/blob/main/labs/change/version-inventory.sh) records JVM details by node, a [plugin listing](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-plugins), [Kibana status](https://www.elastic.co/docs/api/kibana/operation/operation-get-status) and Fleet counts by version. The plugin listing is for human inspection. Use nodes info for automated decisions. The script keeps only values under `nodes` through `filter_path`, so nodes that fail to respond do not appear in its node table. Check the failure count in the `_nodes` object from the request above. If you run multiple Kibana instances, verify each one individually rather than relying on one response from a load balancer.

The [Fleet agents API](https://www.elastic.co/docs/api/kibana/operation/operation-get-fleet-agents) requires `fleet-agents-read`. The script queries the default space. By default, the API excludes inactive agents and includes agentless entries. This example requests the first page with inactive agents included and agentless entries excluded. Align spaces, filters, collection times and page coverage before comparing reports.

```console
GET kbn:/api/fleet/agents?page=1&perPage=100&showInactive=true&showAgentless=false
```

![A separate Fleet view filtered to 9.5.4 shows three offline agents.](../../../../assets/change/fleet-agent-versions.jpg)

The screenshot, captured on Elastic Cloud Hosted 9.5.5 on November 28, 2026, illustrates filtering. The experiment below used a different list.

## Reconciling the report with the source

The [Hosted 9.5.5 summary](https://github.com/Munsik/engineering-notes/blob/main/labs/change/README.md) covers API calls and shell checks only. On December 18, 2026 the [test harness](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/inventory.py) used a separate directory and a key with a ten-minute lifetime for each run on [local 9.6.0](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks). Runs on the same day would otherwise write to the same filename.

[Both reports](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/inventory.json) recorded one node running bundled JDK 27.0.1.1, two agents on 9.5.4 and one on 9.5.5. The distribution matched all three entries from a [separate query](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/server.py) in each run. Elapsed times were 0.218 and 0.208 seconds, a difference of 0.010 seconds. All three entries fit on one page, leaving multi-page coverage untested.

### When the counts match but the targets change

In a [new offline test](https://github.com/Munsik/engineering-notes/blob/74836db21030ccda8065bc4d183815a6beee2f2c/labs/change/inventory-scope/replay.py), we supplied synthetic responses to the original shell script. In the reference list, A and B ran 9.5.4 and C ran 9.5.5. Would the report reveal a swap of the versions on A and C?

To measure overlap, add the smaller of the reference and observed counts for each version. Separately, count reference IDs with the expected version. Both denominators are three. The report omits IDs, so we used the synthetic source records for the second calculation.

| Measured with synthetic input | [Run 1](https://github.com/Munsik/engineering-notes/blob/74836db21030ccda8065bc4d183815a6beee2f2c/labs/change/inventory-scope/run1.json) | [Run 2](https://github.com/Munsik/engineering-notes/blob/74836db21030ccda8065bc4d183815a6beee2f2c/labs/change/inventory-scope/run2.json) |
| --- | --- | --- |
| Version counts before swap | 3/3 | 3/3 |
| ID and version before swap | 3/3 | 3/3 |
| Version counts after swap | 3/3 | 3/3 |
| ID and version after swap | 1/3 | 1/3 |

The difference between runs was zero in each row. The report still showed two agents on 9.5.4, but the pair changed from A and B to B and C. **Counts alone cannot identify patch targets.** Recheck agent IDs and versions immediately before maintenance. Leave missing versions marked as unverified.

[Go to the key takeaway](#key-takeaway)

## Choosing which version to go to

Start with the products and fixes listed in the advisory. If your current minor release has a fix, include it as a candidate. Otherwise, check the [maintenance policy](https://www.elastic.co/support/eol) and [upgrade path](https://www.elastic.co/docs/deploy-manage/upgrade). Support may continue after the maintenance term ends.

Read the candidate’s [release notes](https://www.elastic.co/docs/release-notes/elasticsearch) and [known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues), then replay representative requests in staging. Even if the advisory only names Kibana, the [self-managed upgrade procedure](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana) calls for upgrading Elasticsearch first and bringing Kibana to the same version. Report affected products separately from components that must change with them.

## What to send to the security team

- The advisory link, check time, node or agent ID, runtime version and separate findings for the version range and applicability conditions
- Unverified assets and owners, the basis and review date for temporary measures, target versions and test dates
- Runtime versions collected after maintenance, application test results and any outstanding exceptions

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Scope an advisory against each running component.**

The product version alone may not settle a bundled JDK issue. Compare each node’s runtime with the advisory conditions and keep unverified nodes in scope. Matching version counts can hide a change in targets, so recheck agent IDs and versions immediately before maintenance. Reassess when a disabled feature is turned on or the advisory conditions change.

</aside>
