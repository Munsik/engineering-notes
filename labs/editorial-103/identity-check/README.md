# When two records look alike

[한국어](README.ko.md) · [Plan](plan.ko.md) · [First capture](run1.json) · [Second capture](run2.json)

Run `python3 -B compare.py` here to check requests, responses and differences. For new runs follow the [isolated setup](../search-scope/README.md) from the mktemp command, replacing search-scope with identity-check and check.py with compare.py throughout. The [runner](../field-visibility/trial.py) starts two fresh self-managed Elasticsearch 9.6.0 Basic nodes in sequence, with Nori, one CPU, 3,400 MiB of memory, a 768 MiB heap and no external network.

In both synthetic runs the sequence numbers stayed at 1 and 1 as the senders went from A/B to A/A and back to A/B. The default nori analyzer produced 정상 for both 정상 and 비정상. Searching for 정상 with match returned both IDs. A term query on the keyword subfield returned only a. Repeating match restored both hits. The counts for each key and the token lists agreed across runs. This checks stored records and exact labels. Fleet delivery, phrase recall and performance remain untested here.
