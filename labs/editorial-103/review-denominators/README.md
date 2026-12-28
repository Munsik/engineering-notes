[한국어](README.ko.md)

# Which alerts and fields count?

Before running, fix three synthetic alerts and a review deadline of 1,000 ms from a common origin. Only A should qualify, including the boundary. B is one millisecond late and C has no verdict. Compare a latest-only lookup with the same join using an inclusive time check. The lookup has at most one immutable decision per ID. The check cannot recover an overwritten decision.

In separate standard indices, write k1, k2 and k3 in order, one string per document. With four slots and excess dynamic fields ignored, expect the default text and keyword pair to use two slots per name. A keyword-only template should map all three keys at the cost of analyzed text search. Inspect all three sources, mapper definitions, ignored names, and both existence and exact matches for k3 after refresh. More unique names still exhaust the limit.

Run `python3 -B check.py` here to verify [run 1](run1.json) and [run 2](run2.json). For fresh capture, start with these two files absent in a disposable checkout. Place the official analysis-nori-9.6.0.zip in the working directory and run `python3 -B check.py --capture`. The [runner](../field-visibility/trial.py) checks the plugin digest, uses a cached Elasticsearch 9.6.0 image with security enabled, no external network, 1 CPU, 768 MiB heap and a fresh node per run. Nori is installed but unused. Check active Basic, cluster identity, request sequence, HTTP codes and nonpartial results. Reject deviations in IDs or values on either run. Both yielded A and B versus A only, and zero versus one k3 match. No outcome variation across the two nodes. No timing or ML effectiveness claim.

`python3 -B historical.py` separately recomputes the saved [verdict groups](../../replay/results/), [job observations](../../anomaly-detection/operating-loop/results/) and [mapping summaries](../../data/mappings-and-fields/results/). Missing item responses cannot be reconstructed.
