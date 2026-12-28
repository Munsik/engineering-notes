# Stored terms and query tokens

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Use Python 3.10+ with assertions enabled. From this directory, run `python3 -B check.py` to verify both captures. To run again, copy this directory's check.py and the adjacent [runner](../field-visibility/trial.py) into the same relative layout in an empty directory. Follow the [image and plugin setup](../field-visibility/README.md) there. From the directory containing the verified plugin ZIP, run `python3 -B stored-terms/check.py --capture`. Existing captures are never overwritten.

Each run uses its own isolated Elasticsearch 9.6.0 Basic container with Nori. The raw responses include environment IDs. With split and whole query tokens respectively, the original index returned ID a and no hits. After reindexing, the new index returned no hits and ID a. Both runs agreed on stored terms, tokens and IDs. The stored vectors contain terms only. Phrase matches are separate observations. This single synthetic title tests neither an in-place dictionary update nor production recall.
