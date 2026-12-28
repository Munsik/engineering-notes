# Which incidents survive a maintenance exception?

[한국어](README.ko.md) · [Plan and follow-up](PLAN.md) · [Runner and verifier](confirm.py)

On 2026-12-27 we ran two pairs of independent, isolated Elasticsearch 9.6.0 Trial nodes. Each pair used the same synthetic input in reversed job order. Use Python 3 with requests. Run `python3 -B confirm.py verify` here to reconstruct the bulk hashes and check the archived requests and results. To repeat on fresh nodes, copy the repository to a separate working directory without the four output files, then run `python3 -B confirm.py capture` and `python3 -B confirm.py follow`. The runner refuses to overwrite existing output. Prerequisites, failure criteria and cleanup are in the plan. The [interrupted startup](startup-only.jsonl) had no jobs and does not count.

## Scores and identities

[First node](run1.jsonl) · [Second node](run2.jsonl). For the console input, final records fell from 4 to 3 while records scoring at least 75 rose from 1 to 2. Each job had one record scoring at least 90, at 18:00 and 18:15 UTC respectively. With the h12 input, 4 records fell to 0. We used the console formula and actual h12 generator locally. The historical Hosted observations remain separate.

For the two-host test, the three injected spikes were planned work on batch and an incident on orders at 18:00 UTC, plus a batch incident at 20:00. The exact-set prediction failed on both nodes. All three variants also returned an orders record at 20:00 (56.33 ms). That record cannot stand in for batch. The original comparator at 45d1be7 failed. The current checker reports the discrepancy and verifies that it remains in the evidence.

## Change the window

[Third node](follow1.jsonl) · [Fourth node](follow2.jsonl). The follow-up moved the second incident to 21:00 UTC on December 16, 2026. There were 4,032 samples per host, 8,064 per job. Match the host and 15-minute bucket start against the incident ledger. Counts below cover the three injected pairs only.

| Rule | Planned batch 18:00 | Orders 18:00 | Batch 21:00 |
| --- | --- | --- | --- |
| None | Present | Present | Present |
| Mean > 120 ms | Absent | Absent | Absent |
| Same threshold, batch only | Absent | Present | Absent |
| Same host rule, [18:00, 18:15) only | Absent | Present | Present |

With the time condition, the two incident scores were 97.34 and 91.69. Paired runs had identical host, timestamp and unrounded score lists, so the maximum absolute score difference was zero. These are synthetic job results. No calendar, notification, live rule change or detection rate was tested.
