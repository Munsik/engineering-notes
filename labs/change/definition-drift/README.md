# Restoring templates and dashboard references

[한국어](README.ko.md)

On December 21, 2026 we started two fresh Elasticsearch and Kibana 9.6.0 pairs in local Docker. Kibana shared loopback with the network-isolated Elasticsearch Basic node. No host mounts or external clusters were used. Each container had two CPUs, with 2160 MiB for Elasticsearch and 2304 MiB for Kibana. Elasticsearch used a 768 MiB heap. Security is disabled only for this isolated fixture.

Run `python3 -B check.py` here for [run one](raw/run1.jsonl) and [run two](raw/run2.jsonl). With both images named in [run.py](run.py) available locally, run `python3 -B run.py fresh` and then `python3 -B check.py fresh`. Use a new output path. The runner removes its own containers and volumes on exit.

- Lines 1–17 record the version, license and three template states. We varied only the synthetic code type from keyword to long and back. An index created at each step retained its original mapping. The version and _meta never changed. Only modified_date_millis differed between the first and last template reads.
- Lines 18–25 use a synthetic dashboard with no panels and one referenced data view. The object creation calls are fixture setup only. We compared omitting includeReferencesDeep with setting it to true. Each export went unchanged into its own empty space. Server-generated values such as timestamps and IDs may vary, so each import is checked against its own export.
- Excluding the final summary record, export counts were one and two. Import successCount was zero and two respectively, all over HTTP 200. Both default imports reported missing_references. Each count varied by zero across the two runs. Panel rendering, permissions, latency and historical Hosted behavior were outside this test.
