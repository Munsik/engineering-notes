# Can identical Fleet counts identify the same patch targets?

[한국어](README.ko.md)

On 2026-12-21 we ran the existing [inventory script](../version-inventory.sh) offline. Each case starts in a fresh temporary directory with a fixed command path. A local stand-in for curl serves a single synthetic Fleet page. The other endpoints are placeholders. No network, real credentials, subscription or running cluster is needed. The test covers shell aggregation only.

Run `python3 -B replay.py` here to rerun and compare with the saved outputs or `python3 -B replay.py fresh` to write to a new directory. Use Python 3.10+, Bash, jq and standard Unix utilities. Recorded with Python 3.15.0 and jq 1.8.1. The script also checks the [December 18 reports](../../ops-checks/results/inventory.json) separately. Those reports contain no agent IDs.

Predict what the report will show when A and C trade versions. A and B start on 9.5.4 and C on 9.5.5. For version matches, sum the smaller count per version across reference and observation. For ID matches, count reference IDs with the expected version. Both denominators are three. The latter calculation uses the fixture directly because the report drops IDs.

[Trial one](run1.json) and [trial two](run2.json) preserve each response and the Fleet section of the report file. Both trials yielded 3/3 by version in both cases. ID and version together matched 3/3 before the swap and 1/3 after it. Absolute differences between trials were zero for each count. Neither timing nor live pagination was tested.
