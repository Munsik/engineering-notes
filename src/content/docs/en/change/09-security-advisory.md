---
title: "Choosing a patch version from an Elastic security advisory"
description: "Match affected versions and conditions in the advisory to the components you run. For a bundled JDK issue, check which JDK the process actually uses."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 09. Security advisories
  order: 9
---

When a security advisory comes out, the security team asks about impact the same day. "Is our Elasticsearch affected, and when will it be fixed?" If the operations team cannot produce the version of each component right away, a whole day goes into working out whether it applies. It is also common for a vulnerability scanner to flag the JDK in the Elasticsearch install path and report it as "critical."
This article goes through reading the advisory, deciding whether it applies, choosing a target version and reporting, in that order.

:::note[Scope]
- Elastic Stack 9.x. The official pages were rechecked in November 2026.
- The version inventory script is in [`labs/change/version-inventory.sh`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/version-inventory.sh).
- The Elasticsearch, Kibana and Fleet APIs the script calls were called on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026 to check the response structure. We ran the full script twice in a separate local lab on December 18.
:::

[Key takeaway](#key-takeaway)

## Where official information is published

| Information | Where |
| --- | --- |
| Security advisories (Elastic Security Advisory, ESA) | The [Product security](https://www.elastic.co/product-security) page and the [Security Announcements forum](https://discuss.elastic.co/c/announcements/security-announcements/31). The forum can be followed by [RSS](https://discuss.elastic.co/c/announcements/security-announcements.rss) |
| Fixes per version | Release notes per product (for example [Elasticsearch release notes](https://www.elastic.co/docs/release-notes/elasticsearch)) |
| Known problems | Known issues per product (for example [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues), [Fleet Server known issues](https://www.elastic.co/docs/release-notes/fleet-server/known-issues)) |
| Maintenance periods | The [End of life](https://www.elastic.co/support/eol) page, the [support policy](https://www.elastic.co/support_policy) |

Connecting the RSS feed to a team channel gets you advisories fastest. Decide in advance who receives them and who makes the call.

## Reading an advisory

There are five things to check in an ESA.

1. Affected products and version range
2. Fixed versions
3. The conditions under which the vulnerability works. Only with a particular feature turned on, only for authenticated users, only with particular settings, and so on
4. Mitigations. Whether settings can block it before you upgrade
5. Severity and CVE number

Item 3 matters most. Even if your version is in range, the real risk is low if the conditions do not apply. For example, if a vulnerability only works when a particular plugin or feature is in use, whether you use that feature is what decides it. In the report, record whether the version applies and whether the conditions apply separately.

## Version inventory

Collecting versions after an advisory comes out is too late. Keep a table of versions per component at all times.

| Component | How to check |
| --- | --- |
| Elasticsearch | `GET _nodes?filter_path=nodes.*.name,nodes.*.version,nodes.*.jvm.version,nodes.*.jvm.vm_vendor,nodes.*.os.name` |
| Elasticsearch plugins | `GET _cat/plugins?v` |
| Kibana | `version.number` in `GET kbn:/api/status`. Each instance, if there are several |
| Fleet-managed Agents | `local_metadata.elastic.agent.version` from the Fleet API `GET kbn:/api/fleet/agents`. In the Fleet screen, filter with KQL in the search bar, such as `local_metadata.elastic.agent.version : "9.5.4"` |
| Standalone Agents, Beats | The inventory in your configuration management tool, or the version field in the monitoring data Agent and Beats send |
| Logstash | `version` from the node API at `GET :9600/` |
| Application clients | Each application's dependency list |
| OS | The `os` information in `_nodes` |

![The Fleet Agents list filtered with KQL. Entering the version named in an advisory shows the number of affected Agents and their hosts right away.](../../../../assets/change/fleet-agent-versions.jpg)

```console
# Version and JVM per Elasticsearch node
GET _nodes?filter_path=nodes.*.name,nodes.*.version,nodes.*.jvm.version,nodes.*.jvm.vm_vendor,nodes.*.jvm.using_bundled_jdk,nodes.*.os.pretty_name

# List of Fleet Agents. Aggregate by local_metadata.elastic.agent.version in the result. Page through with page and perPage
GET kbn:/api/fleet/agents?perPage=100&page=1
```

If `jvm.using_bundled_jdk` is `true`, the node uses the JDK that ships with Elasticsearch. The script gathers these results into one table and saves it with the date. Run it automatically every week and you have an up-to-date table on the day an advisory comes out.

## Judging bundled JDK vulnerabilities

Elasticsearch ships with a bundled OpenJDK. The official documentation says the bundled JVM is treated like any other Elasticsearch dependency and that Elastic takes care of updates and security fixes. It also says that because Elasticsearch uses only part of the JVM's features, bugs and vulnerabilities in the bundled JVM often concern features Elasticsearch does not use, and that Elastic analyzes dependency vulnerabilities and issues an ESA where needed ([Installing Elasticsearch](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/installing-elasticsearch)).

So the order for deciding is:

1. Check whether there is an ESA for that JDK vulnerability. If there is, follow the fixed version in the ESA.
2. If there is no ESA, Elastic's analysis has often found no impact. Explain this to the security team with the official wording above, and with the point that support for the bundled JVM follows Elastic's support policy and EOL schedule.
3. Check whether the JDK version the scanner flagged is actually in use. If you run a separate JDK through `ES_JAVA_HOME`, that JDK is yours to manage.
4. Whatever the conclusion, plan to move to the latest bundled JDK at the next regular patch upgrade.

If you cannot reach a conclusion, contact Elastic support. Send the nodes' `jvm.version` and the scanner report with it.

## Choosing which version to go to

Fixes are often released on several lines (for example 8.19.x, 9.4.x and 9.5.x). Criteria for choosing:

| Situation | Version to go to |
| --- | --- |
| Your current minor has a fix patch | The latest patch of your current minor. Lowest risk |
| Your current minor is out of maintenance | The latest patch of a supported minor. Follow the minor upgrade procedure |
| On 8.x | Close the gap with the 8.19 fix patch first, and plan the 9.x upgrade separately |
| You need time before upgrading | Apply the ESA's mitigations first and schedule the patch |

Once you have a candidate version, always read its release notes and known issues. There have been real cases where another serious problem was found right after a security patch and the advice was to go straight to the next patch. Treat a patch upgrade within the same minor as a normal change, and a minor upgrade as a high-risk change ([02](../02-change-process/#classify-the-change)).

You do not have to upgrade every component at once. If the ESA only affects Kibana, upgrade only Kibana to a patch of the same minor. But Kibana has to be on the same version as Elasticsearch, so in practice Elasticsearch often goes to the same patch too ([Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)).

## Report template for the security team

| Item | Example |
| --- | --- |
| Advisory | ESA number, CVE, publication date |
| Affected products and versions | The range in the original advisory |
| Versions in our environment | The inventory table (with its date) |
| Version in range | Yes or no |
| Conditions apply | Whether we use the feature, whether there is a path reachable from outside |
| Current mitigation | Settings applied, network controls |
| Action plan | Target version, date applied in the test environment, date applied in production |
| Basis for the decision | The original ESA, links to official documentation |

Separating "version in range" from "conditions apply" lets the security team judge the risk accurately, and lets the operations team avoid unnecessary emergency changes.

## What to have in place beforehand

- A subscription to the security advisory RSS feed, and a named owner
- Weekly automatic collection of the component version inventory
- The EOL dates of the versions in use, in the calendar
- A regular patch cycle that moves to the latest patch of the same minor every quarter. If patches are put off, a security advisory forces you to skip several patches at once and the change gets bigger
- The test environment kept on the same version as production

## Reconcile the report against Fleet

On December 18, 2026 we compared `version-inventory.sh` with the [Fleet agents API](https://www.elastic.co/docs/api/doc/kibana/operation/operation-get-fleet-agents) on local Elasticsearch and Kibana 9.6.0. Each run used a new ten-minute API key restricted to cluster `monitor` and Fleet read access in the default space. We revoked it after use and separated output directories because same-day filenames collide.

Both runs exited 0 and found one node (bundled JDK 27.0.1.1), zero extra plugins, two 9.5.4 clients and one 9.5.5 Fleet Server. Summing matched counts per version and dividing by the API total gave 3/3 twice. Script wall time was 0.218 and 0.208 seconds, a spread of 0.010 seconds.

Equal totals can hide a different set of patch targets. If version counts diverge, check key scope, snapshot timing and pagination. Three agents fit on one page, so this does not validate multi-page traversal.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [inventory.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/inventory.py) · [inventory.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/inventory.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Scope an advisory against each running component.**

The product version alone may not settle a bundled JDK issue. Compare each node’s runtime with the advisory conditions and keep unverified nodes in scope.

</aside>

| Decision | Guide |
| --- | --- |
| Getting notices | Connect the security announcement RSS to a team channel. Decide in advance who receives and who judges |
| Judging a notice | Check separately whether the version is affected and whether the trigger conditions apply |
| Version inventory | Collected automatically every week, before any notice |
| Bundled JDK vulnerabilities | Follow the ESA if there is one. If not, explain with the official statement and support policy. A separate JDK is yours to manage |
| Target version | The latest patch of the current minor. If that minor is out of maintenance, a supported minor. If you need time, apply mitigations first |
| Reporting | A template that separates version applicability, condition applicability, mitigation status and the action plan |
| Routine | Quarterly patch cycle, EOL dates on the calendar, staging kept on the production version |

## References

- [Product security](https://www.elastic.co/product-security)
- [Security Announcements](https://discuss.elastic.co/c/announcements/security-announcements/31)
- [End of life](https://www.elastic.co/support/eol)
- [Installing Elasticsearch (bundled JVM)](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/installing-elasticsearch)
- [Elasticsearch release notes](https://www.elastic.co/docs/release-notes/elasticsearch)
- [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)
