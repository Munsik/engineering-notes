# Fingerprint resend, collision and rollover · Review of ingest 05 and change 10

December 25, 2026 KST · [Pre-registered plan (Korean)](plan.md) · [한국어](README.ko.md)

## Fingerprint test

Only the locally available `docker.elastic.co/elasticsearch/elasticsearch:9.6.0` (image `sha256:af6b869f…`) and `docker.elastic.co/logstash/logstash:9.5.5` (image `sha256:d170c921…`) were used. Each run created a new `--internal` Docker network and a new single node with no published ports. Security was disabled inside that isolated network. The bundled Logstash Elasticsearch output is 12.1.6 and the fingerprint filter is 3.5.0 ([plugins.txt](fingerprint/plugins.txt)).

[Five synthetic events](fingerprint/events.json) were cloned and sent to two data streams that use the built-in `logs` template (index.mode `logsdb`). `fpa` hashed `message`, `host.name` and `@timestamp` into `[@metadata][_id]`; `fpb` also hashed `seq`. Both used it as `document_id`. Events e2 and e3 share the three fields and differ only in `seq`.

| Step | fpa docs | fpa 409s so far | fpb docs | fpb 409s so far |
| --- | ---: | ---: | ---: | ---: |
| 1. Send e1–e5 | 4 (no e3) | 1 | 5 | 0 |
| 2. Resend e1 | 4 | 2 | 5 | 1 |
| 3. Resend e1 after rollover | 5 (one e1 in each backing index) | 2 | 6 (two e1) | 1 |

[Run 1](fingerprint/run1/result.json) and [run 2](fingerprint/run2/result.json) both matched the expectations written before the first run. Each 409 appeared as one `WARN ... Failed action {status: 409, ...}` line in the Logstash log, with no retry lines. Every Logstash process exited with code 0, so e3 was missing even though Logstash reported a normal exit.

```sh
# From the repository root. Reads stored files only.
python3 -B labs/editorial-103/ledger-and-migration/fingerprint/verify.py
# For a fresh capture, from an empty folder on a trusted Docker host with both images
python3 -B <repo>/labs/editorial-103/ledger-and-migration/fingerprint/run.py run1
```

**Limits** · One node, security disabled, one Logstash instance with one worker (`-w 1`). The Agent fingerprint processor path was not tested. Throughput and indexing cost were not measured, because timings on a 2-CPU laptop cannot support a cost comparison. Resends during real outages, multiple Logstash nodes and ID preservation through Kafka are out of scope.

## Recount of stored records

The figures cited in change 10 were recomputed twice from stored records with the existing offline checkers. Both outputs were byte-identical. This is a recount and does not count as a new product run.

| Code | Values confirmed |
| --- | --- |
| `udp-and-cutover/verify.py` | Remote copy created 4,500 with 0 conflicts (276/179 ms); retry created 0 with 4,500 conflicts (71/45 ms) |
| `routing-and-identity/recount.py` | Hosted, 41 documents, sequence sum 219 → 317 → 219, two runs |
| `udp-and-cutover/trial.py` | October boundary order totals 12 and 6; Seoul time Oct 1 = 2, Oct 31 = 4 |
| `boundaries/verify.py` | 49 requests verified in both runs |
| `retries-and-revisions/check.py`, `recount.py` | Overwrite leaves A paid, preserve leaves A canceled, two A records after data stream rollover |
| `bulk-and-deletes/check.py` | One-day recopy deleted 0 documents and updated only A |

The earlier Elastic Cloud Hosted 9.5.5 check has no individual responses. No figure in change 10 depends on it, so it was removed from the article's basis.

## Source audit

All 61 external links in the Korean and English texts of both articles (39 in ingest 05, 24 in change 10, 2 shared) were fetched with GET at 18:45 KST on December 25, 2026. Every one returned HTTP 200 without redirects. The claim-by-claim comparison and page hashes are in [batch104-sources.tsv](../../../planning/reviews/evidence-103/batch104-sources.tsv). Page bodies are third-party content and are not stored in the repository.

## Reading

[retest104](../reader/retest104/) ran the existing probe and transfer settings twice before (`first`) and twice after (`revision`) the edits. These are model proxy readings, not tests with real readers.
