---
title: "Deploying Kibana dashboards from Git with CI/CD"
description: "Deploy the reviewed definition to a test space and then to production. Check data view references in each environment and compare the deployed dashboard with Git."
translatedFrom: dc1315a60b6ccb554ac97d5e5a2aeec546ab94f7
sidebar:
  label: 06. Dashboard CI/CD
  order: 6
---

Two dashboards have the same name, but production shows a different count. Did the query change, or is it reading a different index? Fetch the dashboard through Kibana’s Dashboards API and compare it with the release in Git.

:::note[Scope]
- Kibana 9.5.x. The [Dashboards API](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards) and [Visualizations API](https://www.elastic.co/docs/api/kibana/group/endpoint-visualizations) were experimental in 9.4. Both became generally available with breaking changes in 9.5. Validate 9.4 payloads on the target version before deployment ([Create dashboards programmatically](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically)).
- The Terraform `elasticstack_kibana_dashboard` resource is tech preview.
- Scripts, sample dashboards and the GitHub Actions workflow are in [`labs/change/dashboards-as-code/`](https://github.com/Munsik/engineering-notes/tree/main/labs/change/dashboards-as-code). The `PUT` and `GET` requests the scripts send were called in the same order on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. At that time only syntax was checked. The 9.6.0 replay below runs the scripts directly.
- The Export JSON screenshot was retaken on Elastic Cloud Hosted 9.6.0 on December 14, 2026.
- Follow-up on Kibana 9.6.0 (local) covered dashboard deployment, drift detection and repair.
:::

[Key takeaway](#key-takeaway)

If the panels are empty, check whether you can read `kibana_sample_data_logs` in the target space. The dashboard references an index. [Install Web logs in Kibana](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) to supply the data.

## What changed

You could always export dashboards as saved objects NDJSON and keep them in Git. The problem was that the file is hard for people to read and review. Panel settings sit inside JSON serialized as a string, so changing a single query produces a diff of one huge string on one line. The official documentation also says to treat export output as opaque data.

The Dashboards API sends and receives dashboards as structured JSON. Panels, controls, sections and display options are all separate fields, so a PR diff shows right away which query in which panel changed.

| | Saved objects NDJSON | Dashboards API JSON |
| --- | --- | --- |
| Review | Hard. Panel state is inside a string | Easy. Field-level diffs |
| Editing by hand | Not recommended | Possible. Validated against the schema |
| Version rules | Import only into the same version, a newer minor or the next major | Follows the API schema |
| Coverage | Every saved object | Only panels with a schema |

The Dashboards API supports visualization, Discover session, Markdown, image, control (options list, range slider, time slider, ES\|QL), SLO and synthetics panels, and from 9.5 also links, APM service map, and ML and AIOps panels. Panels without a schema, such as Maps, cause errors in write requests. A dashboard can have up to 1,000 top-level items (panels and sections combined), 1,000 panels per section and 100 pinned controls, and the overall total cannot exceed 1,000 either ([Create dashboards programmatically](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically#dashboards-api)).

## Flow

```mermaid
flowchart LR
  A["Edit in the UI<br/>in a development space"] --> B["Export JSON<br/>or GET API"]
  B --> C["Git commit<br/>PR"]
  C --> D["CI: static checks"]
  D --> E["PUT to the staging space<br/>read back and compare"]
  E --> F["Approval"]
  F --> G["PUT to production<br/>read back and compare"]
  G --> H["Periodic drift checks"]
```

This adds post-deployment checks and drift checks to the four steps in the official documentation (export, store, review, deploy) ([Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code#dashboards-as-code-workflow)). Once dashboards are managed as code, Git is the only original, and changes made directly in the UI are overwritten at the next deployment.

## Design decision 1: references that survive a change of environment

The biggest problem when moving dashboards between environments is references. Dashboards reference data views and library visualizations by ID, and generated IDs differ per environment. The official documentation gives three solutions, from most to least automated.

| Approach | What it means | When it fits |
| --- | --- | --- |
| Terraform | The provider tracks which ID corresponds to what in each environment | Organizations that already use Terraform |
| ES\|QL panels | The visualization definition lives inside the dashboard and the query reads the index directly, so no data view is needed | New dashboards |
| Create with chosen IDs | Create dashboards and visualizations with `PUT`, and data views with a specified `id` | Bringing over existing dashboards |

Dashboards with no external references are the easiest to handle. Keep panels that are hard to express in ES|QL by value and use ad hoc data views. Use library visualizations only when several dashboards have to share them. Once they are shared, you have to manage the deployment order (visualizations first, dashboards after).

Do not manage managed dashboards installed by integrations as code. To adapt one, duplicate it and manage the copy as code ([03](../03-managed-assets/#integration-dashboards)).

## Design decision 2: calling the API directly or Terraform

| | Calling the Dashboards API directly | Terraform `elasticstack_kibana_dashboard` |
| --- | --- | --- |
| Status | GA (9.5) | Tech preview |
| Definition format | API JSON. The UI's Export JSON output can be used as is | The provider's HCL schema. Exported JSON is not converted automatically |
| Existing dashboards | Export and start managing right away | `terraform import`, then write the configuration by hand |
| Supported panels | Everything the API supports | Does not yet support every panel type and option in the API |
| Previewing changes | Compare with the GET result in a script | `terraform plan` |
| ID management | You choose them | The provider tracks them |

The official documentation says the Terraform resource suits dashboards written in code from the start, not bringing in dashboards that already exist ([Automate with Terraform](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code#dashboards-as-code-terraform)). If analysts build dashboards in the UI and the operations team deploys them, calling the API directly fits. The rest of this article assumes direct API calls.

Time Terraform’s `plan` with the intended number of dashboards in a test environment. Include the time spent refreshing state when you reserve a deployment window.

## Repository layout

```text
kibana-dashboards/
├── dashboards/
│   ├── web-logs-overview.json        # the data part of the Dashboards API response
│   └── checkout-latency.json
├── environments/
│   ├── staging.env                   # KIBANA_URL, SPACE
│   └── production.env
├── scripts/
│   ├── export.sh                     # GET, then save only data
│   ├── deploy.sh                     # PUT, then read back and compare
│   └── drift.sh                      # compare production with Git
└── .github/workflows/dashboards.yml
```

The file name is the dashboard ID. `web-logs-overview.json` is deployed with `PUT /api/dashboards/web-logs-overview`. Use lowercase letters and hyphens for IDs.

## Implementation

### Export

The GET response is split into `id`, `data` and `meta`, and `warnings` is added when some properties failed validation. `data` is the dashboard definition, and `meta` holds the creation and update times, the user who updated it and an internal version ([Get a dashboard](https://www.elastic.co/docs/api/kibana/operation/operation-get-dashboard)). Store only `data` in Git. `meta` differs per environment and changes every time, which clutters diffs.

```bash
#!/usr/bin/env bash
# scripts/export.sh <dashboard-id> [space]
set -euo pipefail
ID="$1"; SPACE="${2:-${SPACE:-default}}"
curl -sf "$KIBANA_URL/s/$SPACE/api/dashboards/$ID" \
  -H "Authorization: ApiKey $KIBANA_API_KEY" \
  | jq -S '.data' > "dashboards/$ID.json"
```

Saving with keys sorted by `jq -S` prevents diffs caused by the same content coming back in a different order.

In the UI, choosing **Export JSON** from a dashboard's **Export** menu shows JSON in the format the API accepts. This screen was tech preview in Stack 9.4 and 9.5 and became GA in 9.6. 9.6 also added, as GA, exporting the JSON of a single panel and importing a downloaded JSON from the Dashboards app. On Elastic Cloud Hosted 9.6.0, the **Export** menu has **Export JSON**, PDF and PNG reports and **Schedule export**, and the **Export dashboard as JSON** flyout has no tech preview label. The flyout has **Copy to clipboard**, **Open in Console** and **Download JSON** buttons, and the dashboard list has an **Import dashboard** button. Panels and properties the API does not support yet are left out and listed under **Unsupported properties were removed** ([Export JSON](https://www.elastic.co/docs/explore-analyze/dashboards/sharing#export-dashboards)). If this list is not empty, that dashboard cannot be managed as code yet, or the missing parts have to be replaced with other panels.

![The Export dashboard as JSON flyout (Elastic Cloud Hosted 9.6.0). It shows JSON in the format the API accepts, with buttons to copy it, open it in Console and download it. This dashboard was created through the API, so no list of removed properties appears.](../../../../assets/change/dashboard-export-json.jpg)

### Deploy

There are two APIs that create dashboards.

| API | ID | When to use it |
| --- | --- | --- |
| `POST /api/dashboards` | Kibana creates a new one. A new dashboard on every call | Stamping out a per-team dashboard from a shared template once, after which each team manages it in the UI |
| `PUT /api/dashboards/{id}` | The requested ID. Created if missing, replaced if present | Deploying dashboards managed in Git with the same ID in every environment. CI/CD always uses this one |

If CI/CD uses `POST`, each deployment adds another copy of the same dashboard.

`PUT /api/dashboards/{id}` creates the dashboard if it does not exist and replaces it entirely if it does. Panels not in the request are deleted ([Upsert a dashboard](https://www.elastic.co/docs/api/kibana/operation/operation-upsert-dashboard)). There is no request that changes only part of it, so always send the full definition from Git.

```bash
#!/usr/bin/env bash
# scripts/deploy.sh <env>  e.g. deploy.sh staging
set -euo pipefail
source "environments/$1.env"
fail=0
for f in dashboards/*.json; do
  id="$(basename "$f" .json)"
  resp="$(jq 'if .access_control == {"access_mode":"default"} then del(.access_control) else . end' "$f" | curl -s -w '\n%{http_code}' -X PUT "$KIBANA_URL/s/$SPACE/api/dashboards/$id" \
    -H "Authorization: ApiKey $KIBANA_API_KEY" -H 'kbn-xsrf: true' \
    -H 'Content-Type: application/json' --data-binary @-)"
  code="$(tail -n1 <<<"$resp")"; body="$(sed '$d' <<<"$resp")"
  if [[ "$code" != 200 && "$code" != 201 ]]; then
    echo "FAIL $id HTTP $code: $body"; fail=1; continue
  fi
  # warnings in the response: panels or properties dropped because validation failed
  if [[ "$(jq '.warnings // [] | length' <<<"$body")" != 0 ]]; then
    echo "WARN $id"; jq '.warnings' <<<"$body"; fail=1
  fi
  echo "OK   $id ($code)"
done
exit $fail
```

`warnings` in the response lists panels or properties dropped because they failed validation. The dashboard was saved without them, so treat it as a failed deployment.

### Post-deployment checks

After deploying, GET the dashboard again and compare it with the definition in Git. The API stores fields missing from the request with default values. On a November 2026 lab (Kibana 9.5.5), after a `PUT` of a minimal hand-written definition, the read-back version had `options`, `filters`, `pinned_panels`, `tags` and `access_control` added, plus `id`, `sampling`, `styling` and `ignore_global_filters` on every panel and `color` on each metric. A hand-written definition therefore always fails the comparison below with `MISMATCH`.

The first time, deploy it and then pull it back with `export.sh` and commit that. When I sent that version with `PUT` again and read it back on the lab, it matched exactly. From then on, edit the exported form, and no difference is the expected result.

![The "Web logs overview (as code)" dashboard deployed with the Dashboards API. It reads sample web logs without a saved data view object, and both metric panels show values.](../../../../assets/change/dashboard-deployed.jpg)

```bash
for f in dashboards/*.json; do
  id="$(basename "$f" .json)"
  diff <(jq -S . "$f") \
       <(curl -sf "$KIBANA_URL/s/$SPACE/api/dashboards/$id" -H "Authorization: ApiKey $KIBANA_API_KEY" | jq -S '.data') \
    || { echo "MISMATCH $id"; exit 1; }
done
```

The API cannot tell you whether panels actually show data. If the index does not exist in the target environment, or an ES|QL query does not match that environment's fields, the panel is empty. A smoke test that runs each panel's ES|QL query once in the target environment with the `_query` API catches this.

### CI pipeline

```yaml
# .github/workflows/dashboards.yml
name: dashboards
on:
  pull_request:
    paths: ['dashboards/**']
  push:
    branches: [main]
    paths: ['dashboards/**']

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: JSON format and required fields
        run: |
          for f in dashboards/*.json; do
            jq -e '.title and (.panels | type == "array")' "$f" > /dev/null || { echo "invalid: $f"; exit 1; }
            n=$(jq '[.panels[] | (.panels // [.]) | length] | add // 0' "$f")
            [ "$n" -le 1000 ] || { echo "too many panels: $f ($n)"; exit 1; }
          done

  staging:
    needs: validate
    runs-on: ubuntu-latest
    environment: staging
    steps:
      - uses: actions/checkout@v4
      - run: ./scripts/deploy.sh staging
        env: { KIBANA_API_KEY: '${{ secrets.KIBANA_API_KEY_STAGING }}' }
      - run: ./scripts/verify.sh staging
        env: { KIBANA_API_KEY: '${{ secrets.KIBANA_API_KEY_STAGING }}' }

  production:
    if: github.ref == 'refs/heads/main'
    needs: staging
    runs-on: ubuntu-latest
    environment: production   # an environment with required reviewers
    steps:
      - uses: actions/checkout@v4
      - run: ./scripts/deploy.sh production
        env: { KIBANA_API_KEY: '${{ secrets.KIBANA_API_KEY_PROD }}' }
      - run: ./scripts/verify.sh production
        env: { KIBANA_API_KEY: '${{ secrets.KIBANA_API_KEY_PROD }}' }
```

On a PR, run only the static checks and the staging deployment. Once merged to main, deploy to production after approval. If production Kibana is on an air-gapped network, use a self-hosted runner inside the network instead of a GitHub-hosted runner.

### Deployment account

Create the API key from a dedicated account that has only Dashboard privileges in the target space. With a person's key, `meta.updated_by` records that person, and when they leave, the key goes too ([designing CI/CD accounts in 01](../01-change-map/#designing-cicd-accounts)). Use a separate key per environment and set an expiry and rotation schedule.

### Rollback

To roll back, `git revert` and deploy with the same pipeline. If production needs to go back urgently, `PUT` the JSON from the previous commit. Deleting a file in Git does not make the dashboard disappear from production. To delete, run `DELETE /api/dashboards/{id}` separately, or make the deployment script delete managed dashboards that are no longer in Git. If you do the latter, mark managed dashboards clearly with a tag or ID prefix so dashboards created by people are not deleted.

## Drift checks

If someone edits a dashboard in the production UI, it no longer matches Git. Compare them regularly.

```bash
# scripts/drift.sh production
source "environments/$1.env"
for f in dashboards/*.json; do
  id="$(basename "$f" .json)"
  live="$(curl -sf "$KIBANA_URL/s/$SPACE/api/dashboards/$id" -H "Authorization: ApiKey $KIBANA_API_KEY")"
  if ! diff -q <(jq -S . "$f") <(jq -S '.data' <<<"$live") > /dev/null; then
    echo "DRIFT $id updated_at=$(jq -r '.meta.updated_at' <<<"$live") updated_by=$(jq -r '.meta.updated_by' <<<"$live")"
  fi
done
```

`meta.updated_by` is a user profile ID. To find out who made the change, look at it together with the `saved_object_update` events in the Kibana audit log.

Decide in advance what happens when drift is found ([UI change policy in 01](../01-change-map/#deciding-the-source-of-truth)).

| Policy | When drift is found | What prevents it |
| --- | --- | --- |
| No UI changes | Overwrite with the next deployment. Ask the person who made the change to submit it again as a PR | Read-only Dashboard privileges in the production space, the `write_restricted` access mode on the dashboard |
| Bring UI changes back | Export and open a PR automatically for review | Also run the drift check right before deployment, and stop the deployment if there are changes not brought back yet |

For example, a release that ships two dashboards together can overwrite a UI edit on the unchanged one. Compare every deployment target with its approved definition just before release.

## What to watch in production

- Time range: putting `time_range` in the dashboard definition saves it with the dashboard, and opening the dashboard switches to that range. Leave it out and the dashboard does not store a time range, so it keeps whatever range the user was looking at. In the lab (Kibana 9.5.5), a dashboard sent with `PUT` without `time_range` had `timeRestore: false` in its saved object, and one with it had `true`. This is the same as turning off **Store time with dashboard** in the UI.
- Unsupported panels: dashboards with Maps panels cannot be written through the API. Manage those with saved objects NDJSON, or replace the map panel with another panel.
- If drilldowns and links panels point to other dashboards by ID, those dashboards must be deployed with the same ID too. Include them in the deployment list.
- Deploy library visualizations shared by several dashboards with the Visualizations API first, and the dashboards after.
- Tags are referenced by ID. Either create tags with the same ID in every environment, or run without tags.
- Several small dashboards are easier to review and deploy than one large one.

## Check both deployment and repair

On Kibana 9.6.0 the pilot API key request with explicit default `access_control` returned HTTP 500. The deploy script omits only that exact default on the wire and preserves restrictive settings. A PUT using the same ID in another space returned 409 in both runs. We gave independent copies destination-specific IDs.

For both pairs the drift exit code was 0 after deployment, 1 after a manual title edit and 0 after a second PUT (200) and verification. On exit 1 inspect the log for request errors or real changes. Commit intentional edits before redeploying. We compared one definition and did not test panel rendering or restricted ACLs.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [objects1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects1.json) · [objects2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects2.json) · [objects-pilot.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects-pilot.json) · [objects-conflict.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects-conflict.json)

## Summary

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Verify the deployed dashboard with a record unique to production.**

Look up the document by ID and timestamp. If the dashboard opens but the record is missing, compare the referenced data view ID with the change in Git.

</aside>

| Decision | Recommended default |
| --- | --- |
| Tool | Call the Dashboards API directly. If you already use Terraform and are writing new dashboards, consider Terraform |
| Panels | ES\|QL panels or by-value panels, with no external references |
| IDs | File name = dashboard ID, readable |
| Storage format | `data` from the GET response, with keys sorted |
| Deployment | `PUT`, check `warnings`, read back and compare |
| UI changes in production | Not allowed by default. Drift check right before deployment |
| Accounts | A dedicated API key per environment, with privileges only in the target space |

## References

- [Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)
- [Create dashboards programmatically](https://www.elastic.co/docs/explore-analyze/dashboards/create-dashboards-programmatically)
- [Export and share dashboards](https://www.elastic.co/docs/explore-analyze/dashboards/sharing)
- [Import a dashboard](https://www.elastic.co/docs/explore-analyze/dashboards/import-dashboards)
- [Dashboards API reference](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards)
- [Upsert a dashboard](https://www.elastic.co/docs/api/kibana/operation/operation-upsert-dashboard)
- [elasticstack_kibana_dashboard resource](https://registry.terraform.io/providers/elastic/elasticstack/latest/docs/resources/kibana_dashboard)
- [Kibana dashboards as code: GitOps with Terraform](https://www.elastic.co/search-labs/blog/kibana-dashboards-as-code-terraform-api)
