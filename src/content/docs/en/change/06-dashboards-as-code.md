---
title: "Deploying Kibana dashboards from Git with CI/CD"
description: "Deploy the reviewed definition to a test space and then to production. Check data view references in each environment and compare the deployed dashboard with Git."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 06. Dashboard CI/CD
  order: 6
tags: [automation, changes]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

A new order is missing from the production dashboard. Should you redeploy the file or change the time filter? First compare the live definition with **the last deployed commit**. Comparing it with the newly approved file can make a pending change look like an edit in production.

:::note[Scope]
- On 2026-12-21 we tested [saved time ranges](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/README.md) twice on self-managed Elasticsearch and Kibana 9.6.0 Basic. The [Dashboards API](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards) is generally available from Stack 9.5. The [Terraform dashboard resource](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code) is in technical preview. We use the API to update an existing dashboard.
- [Self-managed Basic](https://www.elastic.co/subscriptions) and [Hosted Standard](https://www.elastic.co/subscriptions/cloud) include Dashboards and Kibana Spaces. Check [feature privileges](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/kibana-privileges) in the target space and permission to read the data separately. The [workflow](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/github-actions.yml) is an example for a separate repository. We did not run a production deployment through GitHub.
:::

[Key takeaway](#key-takeaway)

<span id="what-changed"></span>

## Check what the export left out

Suppose a [GET](https://www.elastic.co/docs/api/kibana/operation/operation-get-dashboard) of the live dashboard returns `warnings`. What happens if you edit just the title and send the result back with [PUT](https://www.elastic.co/docs/api/kibana/operation/operation-upsert-dashboard)? PUT creates the dashboard if the ID is missing and replaces the entire definition if it exists. **A panel omitted on read can be deleted on write.**

| Path | What to check before accepting the file |
| --- | --- |
| [Export JSON](https://www.elastic.co/docs/explore-analyze/dashboards/sharing) | Use the dashboard menu in Stack 9.6. If Kibana reports removed properties, inspect Show details. A single panel export omits dashboard-level filters and the dashboard time range. |
| [Dashboards API](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically) | Panels without a schema, such as Maps, and settings that fail validation may be missing. The [example](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/scripts/read-dashboard.sh) stops before replacing the file on a warning or empty response. A clean export stores `data` with sorted keys. |
| [Saved objects](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) | If you need unsupported panels, consider the [migration procedure](../05-kibana-objects/). Preserve the [NDJSON export](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export) unchanged. |

Check the exported `panels` against the live dashboard. If your team relies on both response size and visitor count, look for both metrics. Hold the PUT if either is missing.

[Importing JSON through the Dashboards app](https://www.elastic.co/docs/explore-analyze/dashboards/import-dashboards) in Stack 9.6 requires the Dashboard All privilege and a file no larger than 1 MB. This path leaves referenced data views, tags and library visualizations for you to provision. For example, check that a [library visualization](https://www.elastic.co/docs/api/kibana/group/endpoint-visualizations) referenced by `config.ref_id` exists under that ID at the destination.

## Switch comparison points after deployment

In the [example repository](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/README.md), the filename without `.json` is the dashboard ID. Before deploying `web-logs-overview.json`, check the destination space with the path below. Reserve [POST](https://www.elastic.co/docs/api/kibana/operation/operation-create-dashboard) for creating a dashboard with a new ID.

```console
GET kbn:/s/staging/api/dashboards/web-logs-overview
```

```mermaid
flowchart TD
  A["Read production"] --> B{"Matches last release without warnings?"}
  B -->|No| C["Stop and inspect omissions or local edits"]
  B -->|Yes| D["PUT the approved definition"]
  D --> E["Compare with the new release and look up an order"]
```

1. **Staging.** The [workflow](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/github-actions.yml) checks JSON structure and panel counts on pull requests. [API limits](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically) allow up to 1,000 top-level items, 1,000 panels per section and 100 pinned controls. Panels, sections and pinned controls together must also fit within 1,000 items. Staging deployment and readback run only after a push to main.
2. **Before writing to production.** Set `LAST_DEPLOYED_SHA` to the last production commit. [drift.sh](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/scripts/drift.sh) compares its definitions under `released/dashboards` with production. Investigate any difference for an intentional hotfix. The example stops on a missing baseline or a change in the set of files.
3. **After writing to production.** Once the [deployment script](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/scripts/deploy.sh) runs, compare production with the newly approved files. Advance the baseline after finding an order unique to production. Coordinate UI edits because a change can land between comparison and write. After a partial failure, read each ID again before deciding what to restore.

The [shell test](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/guards.sh) replayed real GET responses with an edited candidate title. The candidate comparison flagged a difference even while production matched the previous release. A separate edit to the simulated live title triggered a difference against that release too. In [both trials](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/raw/guards.txt) a synthetic warning or empty response stopped export and preserved the original file.

## Check both deployment and repair

In an earlier Kibana 9.6.0 trial, a pilot API key request with an explicit default `access_control` returned HTTP 500. That response alone does not establish the cause. The [original script](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/change/dashboards-as-code) omitted the field only for the exact default. The documented response for insufficient privileges to [change access mode](https://www.elastic.co/docs/api/kibana/operation/operation-upsert-dashboard) is 403. We did not test changing restricted access.

Reusing the same ID in another space on the same Kibana deployment returned 409 in both trials. Independent copies with destination-specific IDs returned 201. In both trials the comparison exit codes were 0 after deployment, 1 after a title edit and 0 after another PUT (200). Here 1 reflected a title difference. Check the logs to distinguish read failures from content differences.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [objects1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects1.json) · [objects2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects2.json) · [objects-pilot.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects-pilot.json) · [objects-conflict.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects-conflict.json)

### What happens if the replacement omits the time range?

In [two fresh deployments](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/run.py) we indexed one order called `receipt` at 10:30 UTC on 2026-12-01. We kept the dashboard ID and panel fixed and changed only `time_range`. At each step we retrieved the definition with GET and [checked](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/check.py) the exported saved object’s `timeRestore` flag for a stored time range.

| Definition sent | Range returned by GET (UTC) | [Trial 1](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/raw/run1.jsonl) timeRestore | [Trial 2](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboard-time/raw/run2.jsonl) timeRestore |
| --- | --- | --- | --- |
| With range | 10:00–11:00 | true | true |
| Range omitted | Field absent | false | false |
| Range restored | 10:00–11:00 | true | true |

In both trials **omitting the range cleared the previous stored range**. Separately, we [queried Elasticsearch](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-search) with [an inclusive start and exclusive end](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query). We found 1 order from 10:00–11:00 and 0 from 11:00–12:00. The difference between trials was 0 for each window. We specified both search windows explicitly. We did not measure which window the browser selected after omission or what the panel displayed.

On 2026-12-27 we [repeated the test in two fresh environments](https://github.com/Munsik/engineering-notes/tree/006509778ac489433ee2eb3b1d922268e236143b/labs/change/dashboard-time). Both returned `true → false → true` for `timeRestore` as we saved, omitted and restored the range. Both direct searches again returned 1 order in the first window and 0 in the second. You still need to check whether the order appears on the deployed dashboard.

[Go to the key takeaway](#key-takeaway)

## When the definitions match but the order is missing

Check both the [dashboard time filter and any panel-specific range](https://www.elastic.co/docs/explore-analyze/dashboards/using). If the production document falls inside the window, inspect the indices and filters in the panel request. For a library panel, compare the referenced visualization as well.

The [web log example](https://github.com/Munsik/engineering-notes/blob/67357004b23cacb64aa8f54edb4e20e4df378a77/labs/change/dashboards-as-code/dashboards/web-logs-overview.json) sets `kibana_sample_data_logs` and `timestamp` in an inline `data_view_spec`. There is no saved data view ID to resolve here. Check the [Web logs installation](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) and index read privileges first. The panels use sample traffic. The order test above uses separate data.

| Panel title | Operation and field in JSON | What it measures |
| --- | --- | --- |
| Median response size | `median` on `bytes` | The median response size |
| Unique visitors | `unique_count` on `clientip` | An [estimate](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-cardinality-aggregation) of distinct client IPs. Several people can share an IP |

A field change can alter the meaning of a metric without changing the title. Compare each panel’s aggregation and field with the approved definition.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Matching titles alone cannot establish that a dashboard shows production data, so check an order unique to production.**

Look up the order by ID and timestamp, then check whether it appears on the dashboard. In our test, saving the same dashboard without `time_range` cleared its saved range. If the order is missing, first check whether the dashboard and panel time ranges include its timestamp.

If the ranges are correct, inspect the panel’s data view (its ID or inline `data_view_spec`) and the indices and filters in the actual request. Update the deployment baseline only after the live definition matches the approved Git version and you can see the production order.

</aside>
