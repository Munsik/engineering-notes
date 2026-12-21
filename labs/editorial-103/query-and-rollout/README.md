# Optional clauses and rollout checks

[한국어](README.ko.md)

Run `python3 -B check.py` here to verify the two saved responses against the exact requests and [expected results](plan.ko.md). For fresh runs, copy this directory without run*.json and the sibling [runner](../field-visibility/trial.py) into a scratch tree with the same layout. Follow the runner’s image and plugin requirements. From a directory containing analysis-nori-9.6.0.zip, run `python3 -B /path/to/query-and-rollout/check.py --capture`. Nori is installed by the shared runner and unused by the queries. Each run starts a new offline Elasticsearch 9.6.0 Basic node with security enabled, one CPU and a 768 MiB heap. The script refuses to overwrite captures. [First](run1.json) and [second](run2.json) include platform, image ID, requests and responses.

- Three production documents match two, three or four of five terms. The development document matches all five. With the production filter, 75% requires three and returns three and four. Allowing 25% to be missing requires four and returns only four.
- Each sender owes sequences 1 and 2 once. In [0, 1000) ms, four receipts include two copies of b/1 and no b/2. Including 1000 ms recovers b/2. The duplicate remains, so keep the rollout on hold.

Both runs produced identical ID sets and receipt multiplicities. These are synthetic searches. They measure neither performance nor Fleet behavior.
