---
title: "When Elasticsearch template, mapping and pipeline changes apply"
description: "Templates apply when an index is created. A pipeline change affects the next document that uses it. Test index creation and ingestion separately."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
sidebar:
  label: 04. Data definitions
  order: 4
---

You’ve chosen [where to customize managed assets](../03-managed-assets/) and changed both the template and the pipeline. The pipeline now emits text into a numeric field. Will the first error wait until rollover?

:::note[Scope]
- Elasticsearch 9.5.x. The official documentation and API reference were rechecked in November 2026.
- There are two simulate APIs with similar names. `POST _ingest/pipeline/_simulate` (the simulate pipeline API) has been GA since 5.0, and `POST _ingest/_simulate` (the simulate ingest API) is an experimental API added in 8.12. The differences are in [two pipeline simulate APIs](#two-pipeline-simulate-apis).
- The commands are in [`labs/change/data-definitions.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/data-definitions.console).
- All commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026 and returned 200.
- The defaults of the pipeline limits added in 9.6.0 (released December 2026) were checked with `GET _cluster/settings?include_defaults=true` on Elastic Cloud Hosted 9.6.0 on December 14, 2026. The lab is shared, so I did not send requests that exceed the limits.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[Key takeaway](#key-takeaway)

## When changes take effect

| Definition | When it takes effect | Existing data |
| --- | --- | --- |
| Index templates, component templates | When a new index or new backing index is created | Unchanged |
| Data stream mappings override (`PUT _data_stream/<name>/_mappings`) | The write index created at the next rollover | Unchanged |
| Data stream settings override (`PUT _data_stream/<name>/_settings`) | Immediately on all backing indices where possible, otherwise at the next rollover | Only allowed settings apply immediately |
| Adding a field to an existing index's mapping (`PUT <index>/_mapping`) | Immediately | Documents already indexed are not searchable by the new field until reindexed |
| Ingest pipelines | Immediately, from the next request | Documents already indexed stay as they are |
| ILM policies | The current phase continues with the cached definition, the new definition applies from the next phase | As phases progress |
| Data stream lifecycle | From the next lifecycle run | Retention changes also apply to existing backing indices |
| Synonym sets | When updated, search analyzers using that set reload it | Index-time synonyms only apply after reindexing |
| Enrich policies | The enrich index is updated only when the policy is executed again | Documents already enriched stay as they are |

The API reference states that template changes do not affect existing indices. Component templates are also used only when creating an index and do not affect existing indices or data stream backing indices ([Create or update an index template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template), [Create or update a component template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-component-template)).

So after changing a template, roll over to create a new backing index and check the result. If you wait for the next automatic rollover, problems show up outside business hours.

```console
POST logs-app-default/_rollover
GET logs-app-default/_mapping
```

### Pipeline size and count limits

From 9.6.0, ingest pipelines have count and size limits (a breaking change). Pipelines are stored in the cluster state, which is held in heap on every node ([Ingest settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)).

| Setting | Default | When it is checked |
| --- | --- | --- |
| `ingest.pipeline.max_pipelines` | 10000 | When a new pipeline is created. Pipelines already over the limit keep working |
| `ingest.pipeline.max_pipeline_size` | 1mb | When a pipeline is created or updated |
| `ingest.pipeline.max_total_metadata_size` | 25mb | On changes that grow the combined size |

On Elastic Cloud Hosted 9.6.0, the defaults returned by `GET _cluster/settings?include_defaults=true` matched this table.

All three can be changed while the cluster runs. `max_pipeline_size` is also applied to the request body first. Whitespace and indentation count toward the body size, so a pretty-printed request can be rejected even though the stored pipeline would fit. If CI deploys pipelines, send compact JSON or raise the setting.

## APIs to check before applying

| What to check | API | Status |
| --- | --- | --- |
| Which template applies to a new index, and the final settings and mapping | `POST _index_template/_simulate_index/<index>` | GA |
| The result of a template not yet saved, or of one saved template | `POST _index_template/_simulate`, `POST _index_template/_simulate/<template>` | GA |
| The output of one pipeline and the change at each processor | `POST _ingest/pipeline/_simulate`, `POST _ingest/pipeline/<id>/_simulate` | GA (since 5.0) |
| The whole flow when actually writing to an index (default and final pipelines, reroute) and mapping validation | `POST _ingest/_simulate`, `POST _ingest/<index>/_simulate` | Experimental (since 8.12) |

### Two template simulate APIs

| API | Input | Question it answers | When to use it |
| --- | --- | --- | --- |
| `_simulate_index/<index>` | An index name | "If an index is created with this name, which template applies and what is the result?" | Before creating a template with a broad pattern such as `logs-*`, pass existing integration data stream names to see which template wins. Overlapping templates appear in `overlapping` in the response |
| `_simulate` (definition in the body) | A template definition that is not saved | "If I save this template, what are the resulting mapping and settings?" | Validating a template change from a PR in CI. Showing reviewers the final mapping with component templates merged |

```console
# Check the result of a PR's template definition without saving it
POST _index_template/_simulate
{
  "index_patterns": ["logs-app-*"],
  "priority": 50,
  "composed_of": ["logs@mappings", "logs@settings", "app-logs-mappings"],
  "data_stream": {}
}
```

### Two pipeline simulate APIs

The names are almost the same, so they are often confused. If the path contains `pipeline`, it is the GA API that tests one pipeline. If not, it is the experimental API that tests the whole process of writing to an index. In the Elasticsearch specification, the simulate pipeline API is marked `stack since=5.0.0 stability=stable` and the simulate ingest API `stack since=8.12.0 stability=experimental` ([elasticsearch-specification](https://github.com/elastic/elasticsearch-specification)).

| | Simulate pipeline API | Simulate ingest API |
| --- | --- | --- |
| Path | `POST _ingest/pipeline/_simulate`, `POST _ingest/pipeline/<id>/_simulate` | `POST _ingest/_simulate`, `POST _ingest/<index>/_simulate` |
| Status | GA | Experimental. It can change or be removed and is not covered by the GA support SLA |
| What it runs | The one pipeline you specify (including pipelines its `pipeline` processors call) | The target index's default and final pipelines. If there is a reroute processor, also the new index's pipelines |
| Target index settings | Not looked at | Looked at. It finds the default pipeline, final pipeline and mapping from the index name |
| Mapping validation | No | Validates the output documents against the mapping that would apply and reports errors per document |
| Substitute definitions | One pipeline in the body | `pipeline_substitutions`, `component_template_substitutions`, `index_template_substitutions`, `mapping_addition` |
| Per-processor results | With `verbose=true`, shows the document change at each processor | None. Only the list of pipelines run (`executed_pipelines`) |
| Saves anything | No | No |

The official descriptions make the same distinction. They say the simulate pipeline API is better for developing a single pipeline, and the simulate ingest API is better for troubleshooting how the several pipelines applied on the way into an index interact ([Simulate data ingestion](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest), [Simulate a pipeline](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate)).

Which API to use when:

| Situation | API | Why |
| --- | --- | --- |
| Adding a grok processor to a `@custom` pipeline and checking that the pattern matches | Simulate pipeline, `verbose=true` | It shows how the document changes at each processor, so you see right away which step is wrong |
| Building a required CI test that blocks bad pipeline changes | Simulate pipeline | It is GA, so the response format is stable and easy to pin in tests that compare with expected output |
| After a pipeline change, documents go to the failure store, though the pipeline on its own was fine | Simulate ingest | Ordering problems with final or integration pipelines, and type conflicts between output fields and the mapping, only show when run per index |
| Deploying a component template with a changed type together with a new pipeline to `logs-app-default` | Simulate ingest with `component_template_substitutions` and `pipeline_substitutions` | Checks in one go, without saving either change, whether real documents pass mapping validation with both in place |
| A pipeline that splits datasets with a reroute processor | Simulate ingest | The response shows which index each document ends up in (`_index`) and the pipelines run there |
| Testing documents a new Agent version will send, before an Agent or integration upgrade | Simulate ingest | Send them with the real data stream name and check for conflicts with the current mapping |

If you put these in CI, split them into two stages. Make tests built on the simulate pipeline API a required stage that blocks deployment when they fail, and tests built on the simulate ingest API a stage that only warns when they fail. Experimental APIs can change their request or response format between versions, and as a required stage they could break the pipeline for no apparent reason after an upgrade.

An example with the simulate pipeline API. Putting a pipeline definition in the body lets you test a pipeline that is not saved.

```console
POST _ingest/pipeline/_simulate?verbose=true
{
  "pipeline": {
    "processors": [
      { "gsub": { "tag": "strip-ms", "field": "http.response.time", "pattern": "ms$", "replacement": "" } },
      { "convert": { "tag": "to-long", "field": "http.response.time", "type": "long" } }
    ]
  },
  "docs": [
    { "_source": { "http": { "response": { "time": "35ms" } } } },
    { "_source": { "http": { "response": { "time": "-" } } } }
  ]
}
```

When the value is `-`, as in the second document, the `verbose` output shows `convert` failing, with the `to-long` tag. Always include the odd values that often show up in production logs in your samples.

An example with the simulate ingest API. Send documents with the real index name, and pass a pipeline and component template that are not saved yet as substitutes.

In the 9.5.5 test, substituting only the nested `logs@custom` pipeline left the output unchanged. In [two 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts), replacing the default pipeline `parent` set `marker` to `new`. Replacing just the child `leaf` left it at `original`. Both responses listed only `parent` in `executed_pipelines`. A missing child name does not establish that its processors never ran. Compare the output fields.

```console
POST _ingest/_simulate
{
  "docs": [
    {
      "_index": "logs-app-default",
      "_id": "sample-1",
      "_source": {
        "@timestamp": "2026-11-28T01:00:00Z",
        "message": "GET /api/orders?id=1 200 35ms",
        "http": { "response": { "time": "35ms" } }
      }
    }
  ],
  "pipeline_substitutions": {
    "logs@default-pipeline": {
      "processors": [
        { "set": { "field": "@timestamp", "copy_from": "_ingest.timestamp", "override": false } },
        { "gsub": { "tag": "strip-ms", "field": "http.response.time", "pattern": "ms$", "replacement": "" } },
        { "convert": { "tag": "to-long", "field": "http.response.time", "type": "long" } }
      ]
    }
  },
  "component_template_substitutions": {
    "logs@custom": {
      "template": {
        "mappings": {
          "properties": {
            "http.response.time": { "type": "long" }
          }
        }
      }
    }
  }
}
```

![The `_ingest/_simulate` result from the 9.5.5 lab with no `_id` in the document. The substitute default pipeline ran and `time` changed to 35, but the document carried an `_id` error, so no mapping validation result came back.](../../../../assets/change/ingest-simulate-result.jpg)

Inspect each document’s `error` even on HTTP 200. In 9.6.0, omitting `_id` produced an ID error after transformation. Including it and sending `35ms` to a `long` field exposed the parsing error. The four simulations left the index empty. The table below describes the earlier 9.5.5 test.

| Request | Result |
| --- | --- |
| No `_id` | The pipeline runs, but the error `_id should have been set on the coordinating node` is attached |
| With `_id`, value that fits the substitute mapping (`35`) | No error |
| With `_id`, pipeline removed so `35ms` goes in as is, substitute mapping `long` | `failed to parse field [http.response.time] of type [long]` |
| Same document, no substitute mapping | No error |

The simulate ingest API is still experimental, so its behavior can change. That is why the simulate ingest tests were put in the warning stage above. Running the same documents once with `component_template_substitutions` and once without lets you see separately whether they pass the new mapping and whether they pass the current mapping that has not rolled over yet. This comparison is the basis for deciding the deployment order (template first, pipeline later).

### Data stream override APIs versus editing templates

There are APIs that override mappings or settings for one data stream without changing the template. Both are GA.

| API | Takes effect | When to use it |
| --- | --- | --- |
| `PUT _data_stream/<name>/_mappings` | The write index created at the next rollover | When you need to add a field to one data stream only, leaving a template that several data streams share untouched |
| `PUT _data_stream/<name>/_settings` | Allowed settings immediately on all backing indices, otherwise at the next rollover | When one data stream's volume suddenly grows and you need more shards for the next backing index, or a higher `index.mapping.total_fields.limit` |

Overrides take precedence over the template, and someone looking only at the template does not see them. Use them as a temporary measure, and if they are still needed, move them to the `<data stream>@custom` component template and manage them in Git. Check for remaining overrides with `GET _data_stream/<name>/_mappings` and `GET _data_stream/<name>/_settings`.

## Breaking and non-breaking changes

| Change | Does it break? | How to handle it |
| --- | --- | --- |
| Adding a new field | No | Add it to the template and roll over |
| Adding a multi-field to an existing field (for example a `keyword` subfield) | No, but existing documents need reindexing for the subfield to be filled | Add it to the template and roll over. If you need past data, update by query |
| Changing a field's type (`keyword` to `long` and so on) | Yes | Roll over so it applies from the new backing index. If types differ across backing indices in a data stream, search and aggregations conflict. To align past data too, reindex |
| Renaming a field | Yes, everywhere that uses it | Keep the old name with the `alias` field type and migrate step by step |
| Removing a field | Wherever it is used | It cannot be deleted from the mapping. Stop collecting it and clean up its consumers first |
| Changing an analyzer | Search results change | Reindex into a new index. An index-time analyzer cannot be changed on an existing index |
| Changing `index.mode` (standard, LogsDB, TSDS) | Storage format and some features | From the new backing index after a rollover. Storage effects are in [Data 03](../../data/03-storage-footprint/) |
| Changing `number_of_shards` | No | From the new backing index after a rollover |

**Can you search historical documents as soon as the mapping appears?** I added `labels.run.raw` as a [multi-field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/multi-fields) to a keyword after loading 41 documents into each of two fresh ECH 9.6.0 indices. Both showed 0/41 immediately after the change and 41/41 after `_update_by_query` and refresh. There were no conflicts or failures.

Divide documents matching `exists` on the new field by eligible documents with a source value. Low coverage calls for checking old mappings and the backfill range. Start with a narrow period and watch load. Even at 100%, sample the values for correctness. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-mapping.json)

For computed fields needed only at search time, you can try a runtime field first. It computes the value at query time without changing the mapping, so it is easy to undo, and once it proves useful you can move it to an indexed field.

For changes that increase the field count, also check the guidance in [Data 06](../../data/06-mappings-and-fields/).

### When you need to change a type

Changing a type in a data stream leaves old and new backing indices with different types. When you search the data stream, that field has a different type per index, so aggregations and sorting error out or only some indices appear in the results. There are three options.

| Option | Procedure | Cost |
| --- | --- | --- |
| Add it under a new field name | Create `http.response.time_ms` (long), fill both, and then clean up the places that use the old field | Temporary increase in storage, changes to consumers |
| Roll over and wait for old data to age out | Change the template, roll over, and live with mixed types until ILM deletes the old backing indices | Search errors during the mixed period |
| Reindex | Reindex into a new data stream and switch over | Reindex time and load, twice the disk |

For reindexing, use a plain `_reindex` into a new data stream. The similarly named reindex data stream API (`POST _migration/reindex`) is not for mapping changes.

| API | What it does | When to use it |
| --- | --- | --- |
| `POST _reindex` | Reindexes the source documents with the current mapping of the target index or data stream | When the mapping must change, such as a type change, analyzer change or field cleanup |
| `POST _migration/reindex` (reindex data stream API) | Recreates backing indices made in the previous major with the same settings and mapping, and swaps them in | Cleaning up backing indices created in 7.x before moving from 8.x to 9.x. It is the API Upgrade Assistant uses, and the official documentation recommends using Upgrade Assistant |

The reindex data stream API copies the original backing index's settings and mapping as they are ([Reindex data stream API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-data-stream)). Using it to change a type changes nothing.

## Ingest pipeline changes

A pipeline applies from the next request as soon as you save it. It is easy to revert, but documents processed by a bad pipeline stay as they are.

- Before deploying, check each processor with the simulate pipeline API, and check the flow into the real index and mapping conflicts with the simulate ingest API ([two pipeline simulate APIs](#two-pipeline-simulate-apis)).
- Put a `tag` on every processor, so the error information of a failed document shows immediately which processor failed.
- With the failure store on, documents whose pipeline fails go to the failure store. You can put them back after fixing the problem ([Ingest 03](../../ingest/03-no-gap-ingest/)).
- If `on_failure` simply skips failures, the data gets in but the problem stays hidden. Go as far as recording the failure in a field, and alert on that field.
- Update `version` and `_meta` in every PR ([01](../01-change-map/#checking-for-drift)).

## ILM policy changes

When an index enters a phase, ILM caches that phase's definition in the index metadata. When you change a policy, the cache is updated only where it is safe to do so. Otherwise the phase finishes with the cached definition, and the new definition is used when moving to the next phase ([Update or switch a lifecycle policy](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/policy-updates)).

- Changes to `min_age` are not applied to the cache. They have no effect on indices already running that phase.
- If you assign a different policy to an index, the current phase finishes with the old policy's cache, and the new policy applies from the next phase.
- Shortening retention can cause a large batch of deletions all at once when indices enter the next phase. If many indices will be deleted, pick the time and watch disk and master load.

```console
# Which policy, phase and version each index is on
GET logs-app-default/_ilm/explain?filter_path=indices.*.policy,indices.*.phase,indices.*.phase_execution.version,indices.*.phase_execution.modified_date_in_millis
```

![The Index lifecycle tab of a backing index. It shows the policy in use, the current phase, and the cached phase definition with its version.](../../../../assets/change/ilm-explain-backing-index.jpg)

If `phase_execution.version` is lower than the policy's current version, the index is running the phase with the old definition.

Choosing between ILM and data stream lifecycle is covered in [Data 05](../../data/05-tiers-and-retention/). When switching between the two on the same data stream, the `index.lifecycle.prefer_ilm` setting decides which one is used.

## Impact analysis

Check index boundaries before replaying a failed request. In [two isolated runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) we reused the same alias and `_id`. The second index rejected the field type. When the third accepted the replay, the first still held a copy. Search the entire alias by business key before and after replay and decide which copy to count.

Before renaming a field, changing its type or renaming an index, find where it is used.

| Consumer | How to find it |
| --- | --- |
| Dashboards, visualizations, Discover sessions | Export saved objects and search for the field name. ES\|QL panels have the field name in the query string |
| Runtime fields and field formats in data views | The data view definition |
| Detection rules, alerting rules | Export the rules and search the queries |
| ML anomaly detection jobs | The job's `analysis_config`, the datafeed's query and indices |
| Transforms | The source query, the pivot's group_by and aggregations |
| Enrich policies | `match_field`, `enrich_fields` |
| Applications, reports | Search the code repositories. The easiest to miss |

```console
# Raw material for finding ML jobs, datafeeds and transforms that use a field name
GET _ml/anomaly_detectors?filter_path=jobs.job_id,jobs.analysis_config
GET _ml/datafeeds?filter_path=datafeeds.datafeed_id,datafeeds.indices,datafeeds.query
GET _transform?filter_path=transforms.id,transforms.source,transforms.pivot
```

In Kibana's saved objects screen, Relationships for each object lets you follow references between data views and dashboards. Panels that use an index directly without a data view, such as ES|QL panels, do not appear in these relationships, so also search the exported files as text.

## Integration and Agent version changes are data definition changes

Upgrading an integration changes its templates, pipelines and mappings. Upgrading Agent can change the field structure it sends even for the same integration. Treat both as data definition changes.

Suppose you upgrade a few Windows Agents. They report healthy, yet only events from the new version reach the failure store. Pick one event of the same kind from each version. Compare source field types, pipeline output and the destination mapping to find the first divergence.

- Upgrade integrations in the test environment first, check the failure store and mapping conflicts with data from a few upgraded Agents, then widen the rollout.
- Expand the rollout by Agent policy. From 9.1, Fleet lets you set a target percentage for [automatic upgrades](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent#auto-upgrade-agents). Both the [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list `Automatic agent binary upgrades` under Enterprise.
- Know which integrations upgrade automatically ([03](../03-managed-assets/#who-overwrites-managed-assets-and-when)).
- After the upgrade, roll over to create a new backing index and check that data comes in with the new mapping.

Running Agent at scale is covered in [Ingest 08](../../ingest/08-fleet-at-scale/).

## Definitions to manage together

| Definition | What to watch when changing it |
| --- | --- |
| Synonym sets | When updated, analyzers using the set reload it. With search-time synonyms, search results change immediately, so change them together with search quality measurement |
| Enrich policies | When the definition or source index changes, the enrich index has to be rebuilt with `_execute`. The old enrich index is used while it runs |
| Inference endpoints | Changing the model leaves existing embeddings and new query embeddings mismatched. The data has to be processed again, which is effectively a reindex |
| Stored scripts, search templates | Applications call them by name, so do not rename them. Add a new name and switch over |
| Query rulesets | They change the order of search results immediately. Compare results before and after with sample queries |
| Transforms | Changing the definition changes what the destination index means. It is safer to create a new transform with a new destination and switch over |

## Decision guide

After updating the template and pipeline, writing `pending` to the numeric `code` field returned HTTP 400. The same input returned HTTP 201 after rolling over the write alias. Queries spanning both mappings still need a separate check. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If only pre-rollover writes fail, check the old mapping before rolling back the pipeline.**

Replay the same input against both mappings in a test environment. If only the old generation rejects a field, compare its type there with the transformed value.

</aside>

| Decision | Guide |
| --- | --- |
| Template changes | Existing indices stay the same. Roll over yourself after the change and check the result |
| Checks before applying | `_simulate_index` and `_simulate` for templates, the simulate pipeline API for pipelines |
| Required CI step | Tests on the simulate pipeline API (GA). The simulate ingest API (experimental) as a warning step |
| Changing one data stream | Override APIs as a stopgap. If it stays, move it to `<data stream>@custom` |
| Type changes | Choose between a new field name, waiting out the mixed period, or `_reindex`. `_migration/reindex` is not for mapping changes |
| Pipeline changes | A `tag` on every processor. Do not hide failures with `on_failure` |
| ILM changes | The current phase finishes with the old definition. When shortening retention, plan for the bulk delete |
| Impact analysis | Search dashboards, rules, ML jobs, transforms, enrich policies and application code for the field name |
| Integration and Agent upgrades | Treat them as data definition changes and check the failure store with data from a few Agents first |

## References

- [Create or update an index template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template)
- [Create or update a component template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-component-template)
- [Update data stream mappings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-data-stream-mappings)
- [Update data stream settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-data-stream-settings)
- [Simulate data ingestion](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest)
- [Modify a data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream)
- [Update or switch a lifecycle policy](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/policy-updates)
- [Reindex data stream API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reindex-data-stream)
