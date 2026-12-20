---
title: "Planning Elastic Stack changes and rollback options"
description: "Identify the authoritative copy and recovery method for each layer, from the platform to Kibana objects. Test recovery before making irreversible changes."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
sidebar:
  label: 01. What changes
  order: 1
---

Your index template lives in Git. Someone edited the dashboard directly in production Kibana. Which versions would you restore if the release failed? Pair each item in the change inventory with its authoritative copy and a recovery owner.

:::note[Scope]
- Elasticsearch and Kibana 9.5.x. The official documentation and the Terraform provider repository were rechecked in November 2026.
- The commands are in [`labs/change/change-map.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/change-map.console).
- All commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026 and returned 200.
:::

[Key takeaway](#key-takeaway)

## Split it into four layers

| Layer | Examples | Source of truth | How to apply | How to roll back | How to verify |
| --- | --- | --- | --- | --- | --- |
| Platform | Elasticsearch, Kibana and Agent versions, JDK, OS, nodes, certificates, license | Configuration management (Ansible and similar), ECK manifests, ECH deployment definitions | Rolling upgrade, rolling restart | Versions cannot be rolled back. Restore from a snapshot into a new cluster | `_nodes`, `_health_report`, Kibana status |
| Cluster configuration | `elasticsearch.yml`, dynamic cluster settings, roles, role mappings, snapshot repositories, SLM | Settings files and API requests in Git, Terraform | Deploy settings files, API | Apply the previous values again | `GET _cluster/settings`, `GET _security/role` |
| Data definitions | Index templates, component templates, ingest pipelines, ILM policies, enrich policies, synonym sets, transforms, ML jobs | API requests in Git, or Terraform | API, Terraform | Apply the previous definition again. Does not apply retroactively to indices already created | Simulate APIs, the mapping of the new backing index |
| Kibana objects and settings | Dashboards, data views, rules, connectors, SLOs, spaces, Kibana roles, `kibana.yml` | JSON and NDJSON in Git, Terraform | Kibana API, import | Apply the previous definition again | Read back through the API and compare |

There is one more: managed assets, which Elastic installs and updates during upgrades. The built-in `logs` template, templates and pipelines installed by integrations, policies such as `logs@lifecycle`, integration dashboards and prebuilt detection rules belong here. Elastic manages the definitions of these assets. If you edit them, your changes disappear at the next update, so leave managed assets as they are and manage only the `@custom` assets that override their settings. Details are in [03. Managed assets](../03-managed-assets/).

## Changes you can and cannot roll back

A dashboard that relies on a data view needs that view when you restore it. The [Kibana UI](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) includes related objects by default. The [export API](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export) defaults to `includeReferencesDeep: false`. Set it to `true` in your script, import into a test space without the data view and check which index the panels query.

How carefully to plan a change depends on whether you can roll it back.

| Change | Rollback | Why |
| --- | --- | --- |
| Elasticsearch version upgrade | No | Once even one node runs the new version, you cannot go back to the old one. You have to build a new cluster on the old version and restore from a snapshot taken before the upgrade ([Upgrade Elasticsearch](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch)) |
| Kibana upgrade | Conditional | Saved object migrations run, so the old Kibana version does not simply start again. You have to restore the `kibana` feature state from a snapshot taken before the upgrade ([Roll back Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana-roll-back)) |
| Mappings of documents already indexed | No | A field's type cannot be changed in an existing index. Reindex into a new index, or apply it to new data after a rollover |
| Deleting indices or documents | Only with a snapshot | Deletes are applied to replicas as well |
| Template, pipeline and ILM policy changes | Yes | Apply the previous definition again. Indices created and documents processed in the meantime are not changed retroactively |
| Dashboard and rule changes | Yes | Only if the previous definition still exists. If you edit directly in production Kibana, it does not |
| Integration upgrades | Limited | Fleet integration rollback (GA from Stack 9.3) returns the package, integration policies and assets to the previous version. It works only within 7 days of the upgrade (adjustable with `xpack.fleet.integrationRollbackTTL`), needs access to the integration policies in every space, and depends on the subscription. After a rollback, automatic upgrades stay off for that integration until you upgrade it manually ([Roll back an integration](https://www.elastic.co/docs/reference/fleet/roll-back-integration)). Documents already processed by the new version and backing indices created since stay as they are |
| Losing the encryption key | No | If you lose `xpack.encryptedSavedObjects.encryptionKey`, the connector and rule secrets encrypted with it can no longer be read ([05](../05-kibana-objects/#encryption-key)) |

Try changes you cannot roll back in a test environment first. For changes you can roll back, keeping the definition in Git is often enough.

## Deciding the source of truth

There is one principle. Git is the source of truth, and the production cluster is the result of applying what is in Git.

With that decided:

- Every change comes in as a pull request, with a record of review and approval.
- Rolling back is `git revert` and applying again.
- Anything edited directly in the production UI disappears at the next deployment. The team needs to know this.

Because of the last point, you need a policy for UI changes. There are two options.

| Policy | How | When it fits |
| --- | --- | --- |
| Block UI changes | Give read-only access to those objects in the production space. Make changes in a development space, export them and open a PR | Objects that only certain people change, such as production dashboards and rules |
| Bring UI changes into Git | Export regularly, compare with Git and turn the differences into a PR | Dashboards that analysts change often |

Decide who can edit the production space. If all releases go through code, grant ordinary users read access and name someone to bring emergency edits back into version control.

## Tools for managing as code

The same thing can be managed with several tools. Pick only one tool per target, so they do not overwrite each other.

| Tool | Scope | Status | When it fits |
| --- | --- | --- | --- |
| API request files and scripts | Every Elasticsearch and Kibana API | Follows each API's status | When you do not want more tools, air-gapped networks |
| Terraform `elastic/elasticstack` provider | Index templates, component templates, ILM, ingest pipelines, cluster settings, roles, role mappings, SLM, snapshot repositories, transforms, watches, ML jobs, enrich policies, alerting rules, connectors, data views, SLOs, spaces, Fleet agent policies and integration policies, detection rules, dashboards and more | The provider supports Elastic Stack 8.0 and later. Status varies by resource, and the dashboard resource is tech preview | Organizations that already use Terraform |
| ECK manifests | Elasticsearch, Kibana, Agent and Fleet Server configuration on Kubernetes | GA | Running on Kubernetes |
| Terraform `elastic/ec` provider | The ECH deployment itself (size, version, settings) | GA | ECH |
| Elastic CLI | Calls Elasticsearch and Kibana APIs from the command line | Tech preview | Help with writing scripts |
| Synthetics project monitors | Write synthetic monitors as code and `push` them | GA | Synthetic monitors |
| Detections as code in the detection-rules repository | Import, export and version control of detection rules | Follows the support scope in the repository's documentation | Security teams running many detection rules |

The Terraform resource list was checked in [docs/resources in the provider repository](https://github.com/elastic/terraform-provider-elasticstack/tree/main/docs/resources). For detections as code, the [detection-rules repository](https://github.com/elastic/detection-rules#detections-as-code-dac) states the `kibana export-rules` and `kibana import-rules` commands as its support scope.

For Terraform, check the version proposed by the next `plan` after a UI upgrade. If the plan replaces an agent policy, account for the agents still enrolled in it before reaching the deletion step.

## Checking for drift

A difference between the definition in Git and the actual cluster state is called drift. Read the actual state regularly and compare it with Git.

```console
# Dynamically changed cluster settings. Defaults are left out, so only values you changed appear
GET _cluster/settings?flat_settings=true

# version and _meta of index templates and component templates
GET _index_template?filter_path=index_templates.name,index_templates.index_template.version,index_templates.index_template._meta
GET _component_template?filter_path=component_templates.name,component_templates.component_template.version,component_templates.component_template._meta

# version and _meta of ingest pipelines
GET _ingest/pipeline?filter_path=*.version,*._meta

# version (goes up on every change) and last modified time of ILM policies
GET _ilm/policy?filter_path=*.version,*.modified_date
```

When each request is useful:

| Situation | Request |
| --- | --- |
| Right before the maintenance window, you want to keep the definitions as they were | GET the target templates, pipelines and policies and save them to files. To roll back, PUT them again as is |
| In a monthly check, confirm that Git and production match | Run the requests above in a script and compare with the definitions in Git |
| During an incident, find settings someone changed and left in place | `GET _cluster/settings?flat_settings=true`. Only non-default values appear, so it is short |
| You suspect a previous owner edited templates in Dev Tools | Look for templates whose `version` and `_meta` are empty or differ from Git |

`version` is set by the user and does not go up on its own (ILM policy `version` is the exception: Elasticsearch increments it on every change). So when you manage templates and pipelines in Git, set a rule that every PR raises `version` and records the reason for the change (PR number, owning team) in `_meta`. Then the requests above alone tell you which point in Git the definitions in production come from.

```console
PUT _component_template/app-logs-mappings
{
  "version": 12,
  "_meta": {
    "owner": "platform-team",
    "source": "git:infra-elastic@a1b2c3d",
    "change": "PR-482 add http.response.time"
  },
  "template": {
    "mappings": {
      "properties": {
        "http.response.time": { "type": "long" }
      }
    }
  }
}
```

For Kibana objects, read them with saved objects export and compare with the files in Git. For dashboards, the GET response from the Dashboards API is easier to compare ([06](../06-dashboards-as-code/#drift-checks)).

## Recording who changed what

To find changes made outside Git, you need audit logs.

- Turn on Elasticsearch audit logging with `xpack.security.audit.enabled: true` in `elasticsearch.yml`. Find requests that changed templates or pipelines by action name (`indices:admin/index_template/put`, `cluster:admin/ingest/pipeline/put` and so on) ([Elasticsearch audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events)).
- Turn on Kibana audit logging with `xpack.security.audit.enabled: true` in `kibana.yml`. Saved object changes are recorded as `saved_object_create`, `saved_object_update` and `saved_object_delete` events, and moves between spaces as `saved_object_update_objects_spaces` ([Kibana audit events](https://www.elastic.co/docs/reference/kibana/kibana-audit-events)).

Audit logging depends on your subscription. Check which tier applies on the [subscriptions page](https://www.elastic.co/subscriptions). The log volume is large, so also set include and exclude rules to keep only the events you need.

## Designing CI/CD accounts

Keep the accounts automation uses separate from people's accounts, for these reasons.

- When you change a detection rule with an API key, that key is attached to the rule. If the key is deleted or the user is deactivated, the rule stops. If the key has different privileges from before, the rule can behave differently ([Patch a detection rule](https://www.elastic.co/docs/api/kibana/operation/operation-patchrule)). Alerting rules use API keys the same way.
- After a UI edit to an automated rule, check the owner and privileges of the key used at the next execution. The saved object’s last editor alone cannot establish which identity ran the rule.

So:

- Create a dedicated deployment user or service account, and put only API keys issued from it in CI.
- Give keys only the privileges they need. For dashboard deployment, Dashboard privileges in the target space. For template deployment, split them into `manage_index_templates`, `manage_ilm`, `manage_pipeline` and so on.
- Give keys an expiry, and write the rotation procedure down as a runbook. In a test environment, check whether rules have to be saved again after rotation for the new key to be used.
- Separate privileges so people do not edit rules directly in the production space.

## Summary

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Cluster settings alone cannot restore a Kibana dashboard.**

Export the dashboard and its data view as [Kibana saved objects](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects). Defer the change until a test import displays the expected data.

</aside>

| Decision | Recommended default |
| --- | --- |
| Source of truth | Git. The production cluster is the result of applying it |
| Managed assets | Do not manage them directly. Manage only `@custom` |
| UI change policy | Production space is read-only |
| Tools | One per target. Terraform if you already have it, otherwise API request files |
| Version tracking | Update `version` and `_meta` of templates and pipelines in every PR |
| Tracking | Elasticsearch and Kibana audit logs |
| Automation accounts | Dedicated accounts and least-privilege API keys, with expiry and a rotation procedure |

The next article, [02. Change procedure](../02-change-process/), covers the order in which to carry out a single change.

## References

- [Upgrade Elasticsearch](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch)
- [Roll back to a previous version of Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana-roll-back)
- [Elasticsearch audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events)
- [Kibana audit events](https://www.elastic.co/docs/reference/kibana/kibana-audit-events)
- [Terraform provider for Elastic Stack](https://registry.terraform.io/providers/elastic/elasticstack/latest/docs)
- [Patch a detection rule](https://www.elastic.co/docs/api/kibana/operation/operation-patchrule)
