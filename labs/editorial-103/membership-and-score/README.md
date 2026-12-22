# Check membership and reconstruct a score comparison

[한국어](README.ko.md) · [Plan before capture](plan.ko.md) · [First run](run1.json) · [Second run](run2.json)

From the repository root run `python3 -B labs/editorial-103/membership-and-score/check.py` to verify the archived requests, status codes and decoded responses. To capture again, use a separate copy without the two JSON files and append `--capture`. The [runner](../ids-and-source/trial.py) requires the local Elasticsearch 9.6.0 image and Docker. Each pass uses a new isolated Trial node, no network or published ports. The image ID and version are in each file.

Both passes returned B and C for a message match and A and C for the service filter. Compare IDs before timing. With initial and current scores fixed at 91 and 85, the example cutoff of 90 was met at 90, missed at 89 and undecidable for a missing observation. No membership or decision differed between runs. These are synthetic ES|QL tests on ordinary indices. They measure neither speed nor ML scoring, alert execution or delivery.
