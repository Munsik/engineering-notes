# Does seeing two error spans mean the rule matches?

The [Agent Builder examples](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts) filter grouped results. The [inspection queries](../../search/agent-traces/queries.console) show counts before thresholding. The [two saved rules](../../search/agent-traces/rules.console) use different thresholds. The phrase “catches the missing-index case (2)” in the [historical summary](../../search/agent-traces/results/ech-9.6.0.json) describes visible errors only. Two does not exceed five. We preserved that summary and corrected the interpretation in the article.

## Fixed inputs and expected results

Use ES|QL ROW and MV_EXPAND to test the cutoff expressions on synthetic input. Keep the group name fixed and vary the count. Compare returned values, including exact boundaries, with a hand-written answer list in [replay.py](replay.py). A wrong row, wrong count, unexpected partial result or HTTP error fails verification.

| Group | Inputs | Expected matching rows |
| --- | --- | --- |
| Tool | Six synthetic spans, with 0, 2, 5 or 6 errors | Above five returns a row only for 6. Above zero returns a row for 2, 5 and 6. |
| Conversation | Totals of 48,859, 100,000, 100,001, 117,721, 256,000 and 256,001 | Above 256,000 returns only the last. Above 100,000 returns the last four. |
| Agent | Error counts of 1/4, 3/19, 2/20 and 3/20 | Only 3/20 meets both the minimum volume of 20 and a rate strictly above 10%. |

The [first](run1.json) and [second](run2.json) run each contain the version request, Basic license check and 14 POST requests to the query API. All 14 result sets were identical between runs. Durations are incidental. The input totals test the filter after aggregation. We did not recreate original spans, infer missing call IDs, measure alert delivery, run Kibana or invoke a model.

## Reproduction

Run in this directory. The default is offline verification with Python 3.11 or newer. The second command is optional. It uses the [same disposable Docker runner and limits](../tsds/) on two fresh nodes in sequence. Only local Docker and a cached Elasticsearch 9.6.0 image are needed. The archived runs used Rancher Desktop, arm64, one CPU per node, 1800 MiB container memory and a 640 MiB heap.

```sh
python3 -B replay.py
python3 -B replay.py --run > new-results.txt
```
