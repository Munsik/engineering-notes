# Failure-store replay and required values · prospective protocol

[한국어](PLAN.ko.md) · [Original runner](../run.py) · [Pipeline definitions](../remediate.console) · [Capture](record.py) · [Pinned inputs](protocol.py) · [Offline verifier](verify.py)

Commit the three new Python files and both plans together before running. All numbers below are predictions. Preserve this plan even if the observations disagree. The [9.5.5 summary](../results/remediation.json) and [9.6.0 results 1](../../../replay/results/failure1.json) and [2](../../../replay/results/failure2.json) are historical evidence. The two 9.6.0 files are byte-identical and lack per-run environment responses and item-level evidence. A new experiment cannot recover those old responses.

## Questions and intervention

1. Did every item with status 201 reach the intended stream?
2. Is restoring all 60 failed documents enough to approve a report by user across 300 documents?
3. If the failure history remains, what happens when we repeat creates with the same IDs?

Vary the version while keeping the generated input fixed. Run 9.5.5 followed by 9.6.0 twice, each on a fresh local single node. The original 9.5.5 procedure specifies Trial. Fix both versions at self-managed Trial. Basic, Hosted, Serverless, access control, throughput and production recovery rates are out of scope. Use a random loopback-only port, one CPU, 2,600 MiB of container memory and a 1 GiB heap. Disable security, ML and GeoIP downloads only in this isolated local lab.

Importing [the old runner](../run.py) deletes a fixed stream and writes a summary. Copy its bytes and the Console file into a temporary directory. Restrict its 18 requests to the registered sequence of methods and paths on the newly created node. Ignore inherited ES endpoints, proxies and redirects. Expect the first DELETE on the empty node to return 404. Preserve the original writes and queries. Insert read-only observations before rollover and before final cleanup. Do not run the historical [9.6.0 wrapper](../../../replay/failure.py), which references an earlier private node.

## Per-run expectations

| Stage | What to check |
| --- | --- |
| Input | Each run at each version has 300 documents. Second-level timestamps and messages identify synthetic ordinals 0 through 299. The 30 ending in 3 contain a string where an object is expected. The 30 ending in 7 miss the dissect pattern. The other 240 are valid. Check the full request independently without adding IDs or fields. |
| Initial write | Expect HTTP 200, errors false and all 300 item statuses 201. Separate 60 redirects to the failure store from 240 normal writes. Join the returned index and ID to the corresponding stored document. The 30 indexing failures with extracted names should report `document_parsing_exception`. The 30 processing failures without names should report `find_match`. Only the latter should have `error.pipeline`. |
| Before recovery | Measure 240 in the target and 60 in the failure store, then roll over the failure store. There are no concurrent writers. The original `lte: now` filter does not freeze the replay population on a live stream. |
| Recovery | The repaired default pipeline ignores dissect failures. The restore pipeline moves string responses to `labels.response_raw`. Check the restore and default pipeline order on one simulation. The original mixed replay uses `_reindex` with `op_type: create`. Expect 60/60 created, zero conflicts and an empty failures array. |
| Reconciliation | Expect unchanged original records and IDs for the 240 initial successes, 300 final records, and the same 60 historical failure documents in the old index. Check each message, timestamp, user, action and numeric or preserved string response by ordinal. Expect `exists` counts of 270 usernames and 30 raw strings. Issue `match` queries for 300 candidate usernames and 30 raw strings. Expect zero hits for the 30 missing usernames and just the intended ID for each remaining probe. |
| Separate Bulk control | After original cleanup, create a fresh `logs-lab.remedy-confirm` stream under the same template. Change only `document.index` in the 60 saved failure documents and the destination in the cloned restore pipeline. Supply the failure IDs explicitly for create actions. Expect 60 item statuses 201 with matching IDs and values. Repeat on the same write index. Expect HTTP 200, 60 item statuses 409 and no new stored documents. |

The companion Bulk control cannot reveal internal Bulk items from `_reindex`. Evaluate the original reindex by its summary and stored data before and after recovery. A retry with an explicit ID on the same write index differs from a generated ID or a retry after rollover. Report the observed number of reindexed IDs matching failure IDs without assuming automatic deduplication.

## Running and preserving evidence

Place these files in `labs/ingest/failure-remediation/confirm152/` in the repository. Run from that directory with Python 3.10 or later, requests and a local Unix-socket Docker engine. Preinstall the official Elasticsearch images for 9.5.5 and 9.6.0. The runner never pulls images. Avoid concurrent load tests.

```sh
python3 -B record.py inputs
python3 -B record.py capture
python3 -B verify.py
```

The runner refuses to overwrite `captures/`. To reproduce in a new directory, use `capture --output <new-directory>` followed by `verify.py <same-directory>`. Per run, `node.json` records options and the image ID. `summary.json` is the new summary emitted by the unchanged original runner. Each `http.jsonl.gz` row contains sequence, UTC start and end, tag, method, path, content type, request body, status and response body. Environment queries request selected fields only. Readiness polls, headers and host addresses are excluded. Response bodies are UTF-8 after HTTP decompression. Verify input, code and capture hashes and four distinct cluster UUIDs. Offline verification uses only the Python standard library.

Withhold the relevant conclusion if free space is below 1 GiB, node free space is at most 15%, the active Trial, version or node identity is wrong, a request or response is unexpected, a search is partial or one item differs from the forecast. On capture failure, remove only the container created for that run and retain partial evidence. Register changed assumptions separately. Even on agreement, reporting by user still requires corrected source records or an explicit exclusion count. This experiment cannot recover the original requests behind the earlier Kibana counts of 120 and 35.

[Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) · [Recovery recipes](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store-recipes) · [Bulk](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk) · [Reindex](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) · [Exists](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-exists-query)
