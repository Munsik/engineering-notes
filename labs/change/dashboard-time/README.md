# Saved time ranges and direct searches

[한국어](README.ko.md)

Predict how `timeRestore` changes when a replacement omits `time_range`. Review the [runner](run.py) first. It adapts the first panel layout in the [adjacent example](../dashboards-as-code/dashboards/web-logs-overview.json) to count synthetic orders. No sample dataset or external records are copied.

From this directory use Python 3, Bash and jq. Fresh trials require local Docker images for Elasticsearch and Kibana 9.6.0. Basic license, 2 CPUs each, memory limits of 2160 and 2600 MiB respectively, Elasticsearch heap 768 MiB. Each pair shares loopback without external networking or published ports. Authentication is disabled only in this isolation. Use a new directory name for each invocation.

```sh
python3 -B check.py
bash guards.sh
python3 -B run.py fresh
python3 -B check.py fresh
```

In [trial one](raw/run1.jsonl) and [trial two](raw/run2.jsonl), PUT the same ID with the range, without it and with it again. Comparing GET and [export](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export) shows true, false, true for the restore flag. A single order at 10:30 UTC on 2026-12-01 matches the 10–11 window once and the 11–12 window zero times, including the start and excluding the end. Counts differed by zero between trials. Both searches are independent controls. They do not test browser defaults or rendering.

The [shell test](guards.sh) replays archived GET bodies in temporary directories with synthetic title changes, warnings and empty responses. It checks [nine exit codes per trial](raw/guards.txt) and file preservation on warnings without making network calls.

## December 27 confirmation

[Plan](PLAN-143.md) · [trial 1](repeat143/run1.jsonl) · [trial 2](repeat143/run2.jsonl) · [shell replay](repeat143/guards.txt)

Both fresh 9.6.0 Basic environments returned the same three flags and 1/0 hits with zero difference between trials. All nine exit codes per archived GET matched expectations. The saved state and search are separate checks. We did not observe which time range the browser selected.
