# Replay order and empty array positions

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B check.py` here for offline verification. For fresh captures use a separate copy without the two run files, retain the sibling forecast-and-limits helper, and run `python3 -B check.py --capture` with Docker and a local Elasticsearch 9.6.0 image. The helper runs one isolated Trial node at a time. The synthetic inputs, ordered calls, responses, platform and image ID are in each file. One primary, zero replicas.

The ledger ends at revision 3 (canceled). Two copies restored from the same snapshot started at revision 1. Ordinary PUT requests in order left 3, while reverse order left 2 (paid). Reapplying 3 corrected the latter in isolation. The revision is an application field. The other test read a keyword array with a vacant first position from standard indices. Stored source and field-level keep all preserved the three positions. Default synthetic reconstruction returned two values starting with b. The GET results matched across runs. Neither comparison measures performance, cross-version recovery or production application behavior.
