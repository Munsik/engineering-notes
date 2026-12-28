# What stays hidden when both searches return two hits?

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B compare.py` here to check both captures. To repeat the test, follow the [isolated setup](../search-scope/README.md) starting at mktemp, substituting verdict-and-rank for search-scope and compare.py for check.py. Each run used a fresh self-managed Elasticsearch 9.6.0 Basic node with one CPU, a 768 MiB heap, 3,400 MiB of memory and no external network. The shared runner installs Nori, which these queries do not use.

In both synthetic runs, the window returned a and b, then a twice when b moved to the cutoff and a was repeated, then a and b again. The top section changed from a to b and back as the query vector changed. The alert IDs and ordered section IDs matched across runs. We tested document queries, not alert delivery or embedding models.
