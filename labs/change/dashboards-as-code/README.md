# Dashboard delivery example

[한국어](README.ko.md)

Use this directory as a separate repository root. It targets self-managed Kibana 9.6.0 with Bash, curl and jq. The [definition](dashboards/web-logs-overview.json) references Web logs installed at the destination. Keep the [earlier API key replay](../../replay/) separate from the [new time and read checks](../dashboard-time/). Only a summary survives for Hosted 9.5.5 requests. This workflow was not run on GitHub.

Copy the environment examples without the .example suffix and set URLs and spaces for separate deployments. Keep keys outside those files. To read an existing definition, set KIBANA_URL and KIBANA_API_KEY and run `./scripts/export.sh web-logs-overview staging` in a working copy. Save local edits first because a clean read replaces the file. The example omits only the exact default access setting on the wire. Do not use it to change access policy.

The [workflow](github-actions.yml) updates existing IDs. Pull requests only validate files. A push to main deploys to staging and verifies it. Configure production reviewers separately and supply KIBANA_API_KEY_STAGING and KIBANA_API_KEY_PROD as environment secrets. Set LAST_DEPLOYED_SHA to the full commit ID of the last verified release. Review bootstrapping, additions and removals separately. Stop if the baseline is unknown.

Compare production with the last release using `./scripts/drift.sh production released/dashboards`. Only on a match run `./scripts/deploy.sh production` and compare with the candidate using `./scripts/verify.sh production`. Advance LAST_DEPLOYED_SHA after verifying production data. Control concurrent edits between the check and the write. Recheck each ID after a partial deployment.
