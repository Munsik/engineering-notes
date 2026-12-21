# Which five-minute window and which delivery?

[한국어](README.ko.md)

## Plan for this comparison

Use two fresh self-managed Elasticsearch 9.6.0 Basic nodes in sequence. Fix the synthetic rows and refresh before searching. Reject a result on a failed shard, timeout, unexpected status, changed membership or disagreement between runs.

* Count each of A, B, C in its event interval. Use two half-open 300,000 ms windows from zero. Change only the time field to arrival. B belongs to the first interval by event but arrives on its upper boundary. Expect AB / C by event and A / BC by arrival. Withdraw a missing-data diagnosis if a complete source ledger accounts for B. A missing arrival timestamp would leave the reason unresolved.
* Expect one receipt per scheduled slot A, B, C. Start with three independent documents carrying A, A, C. Compare total count against slot identity. B must be unresolved even when the count matches. Add B alone and check that coverage recovers but the extra A remains. Without a reliable schedule or slot binding, withhold a completion decision.

These searches test accounting. They do not run anomaly detection, a Kibana rule, a workflow, or an external delivery.

## Reproduction

Run `python3 -B check.py` and `python3 -B historical.py` here. For fresh captures, put check.py in a new sibling directory, keep [the runner](../field-visibility/trial.py) in place and run that copy with `--capture` from a directory containing the matching analysis-nori-9.6.0.zip. The runner checks its digest and installs it for consistency. Neither query uses the analyzer. Preload the exact Docker image named by the runner. Each container has one CPU, 3400 MiB of memory, no network and no published ports. Captures include the image ID, requests and responses. Python 3.15.0 on arm64, 2026-12-22 KST.

[Run 1](run1.json) and [run 2](run2.json) used different cluster IDs. Both returned AB / C and A / BC. Both returned AAC and then AABC. The status codes and memberships agreed across runs. Slot coverage rose from 2/3 to 3/3, with one extra receipt both times. No throughput or latency inference.

The separate [recount](historical.py) reads the earlier Hosted [rule](../../anomaly-detection/alert-ingested/results/ech-9.6.0.json) and [workflow](../../search/agents-in-production/results/ech-9.5.5.json) summaries, plus the local [input](../../replay/results/spike.json), [event log](../../replay/results/timing.json) and [write observations](../../ops-checks/results/token-on.json). The differences from first result ingestion to a new alert were 41,226 and 47,260 ms with delay 1, a spread of 6,034 ms. No new instance appears for delay 2 in the export. Three completed and two failed scheduled runs do not establish receipt. The third queued test execution has no recorded finish.

## Heartbeat query

Run `python3 -B heartbeat.py` here. Capture as above with a fresh copy of heartbeat.py and two more nodes. The real clock must be later than 2026-01-01T00:03:00.001Z. For each input we ran the original ES|QL query with NOW() and a second copy with a fixed reference of 00:03 UTC on January 1, 2026. The same index held an unrelated record, then a matching record at midnight and finally another 1 ms later. With a three-minute inclusive cutoff, expect an empty match set to flag a gap, equality to flag a gap, and a later match to clear it. Compare the full rows and reject partial responses.

[First](heartbeat1.json) and [second](heartbeat2.json) runs agreed. The fixed-clock query returned one row with a null time and zero matches, one row with midnight and one match, then no row. With NOW() both January timestamps were stale and the last row counted two matches. No connector or notification was tested.
