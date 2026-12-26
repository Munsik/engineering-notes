# Count deletions and live documents separately

[Run 1](run1.ndjson) and [run 2](run2.ndjson) used new Elasticsearch 9.6.0 nodes under the [additional checks configuration](../README.md#repeat) on December 19, 2026. [Input](cases.py) sets one primary, no replicas and disables periodic refresh. Read rows 16 and 20 after explicit refreshes and compare row 21.

| Counts per run | Before | After two successful deletes |
| --- | ---: | ---: |
| Live primary documents | 10 | 8 |
| Deleted Lucene documents | 0 | 4 |
| Search count | Not queried | 8 |

The response counts reflect the reader at that refresh. Four is a regression check on these two files, not an expected multiplier for arbitrary refresh or merge timing. The count does not identify the individual internal documents. Use the two successful delete responses for the number of operations. No workload, retention timing or merge trigger was measured.

Run `python3 -B verify.py` here to check the captures. For a new run follow the parent setup and use `python3 -B fresh.py deletes "$work/deletes"` in the parent lab.
