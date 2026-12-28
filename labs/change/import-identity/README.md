# Which data view ID survives a second import?

[한국어](README.ko.md)

Self-managed Elasticsearch and Kibana 9.6.0, Basic. Use Python 3 and Docker with both official images cached locally. Each trial starts a fresh pair sharing only loopback with no external network or published ports. Authentication is disabled only in this isolated setup. Each gets 2 CPUs. Memory limits are 2160 MiB for Elasticsearch (768 MiB heap) and 2600 MiB for Kibana.

```sh
python3 -B check.py
python3 -B run.py fresh
python3 -B check.py fresh
```

The first command checks the archived [first](raw/run1.jsonl) and [second](raw/run2.jsonl) trials. The other commands repeat the test in a new directory and check it. Each invocation uses the first trial’s [export](raw/sample.ndjson) for all imports in both trials. The second export can have a different creation time. Rows contain environment details or requests and parsed responses. Compare uploaded bytes by SHA-256.

Create one synthetic data view, `order-view`, without creating indices or documents matching `orders-*`. Use one option per empty destination space on the same Kibana deployment. The first destination ID may differ because another space holds the source ID. Expect overwrite to reuse the destination and new copies to get distinct IDs. Compare each `destinationId` with the full set of IDs read back after each import.

All four imports succeeded in each trial. Counts went from 1 to 1 with `overwrite=true` and from 1 to 2 with `createNewCopies=true`. The final count differed by zero between trials for each option. Compare ID reuse within a trial only. This test does not measure latency, rule privileges, secret recovery or external delivery.

[Import](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) · [Saved object IDs](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) · [List data views](https://www.elastic.co/docs/api/kibana/operation/operation-getalldataviewsdefault)
