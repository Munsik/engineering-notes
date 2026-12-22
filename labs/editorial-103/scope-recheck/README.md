# What a search includes

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B compare.py` in this directory to check the requests and returned IDs. For a fresh capture, follow the [isolated setup](../search-scope/README.md) using scope-recheck/compare.py in place of search-scope/check.py throughout, without copying either result. The [runner](../field-visibility/trial.py) uses two fresh single-node Elasticsearch 9.6.0 Basic containers in sequence. Nori is installed but unused.

Both runs returned a and b from two open indices, then only b after the older index was hidden. Including hidden indices restored a and b. Clearing the setting also restored both. In a separate index of four documents, expanding tags and matching r* returned a, b and b. Grouping by ID returned a and b, in agreement with the prefix query. Both trials produced identical ID frequencies. This does not measure frozen storage, latency or delivery.
