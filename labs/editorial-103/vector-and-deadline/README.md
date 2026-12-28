# Vector inputs and review deadlines

[한국어](README.ko.md)

Run `python3 -B check.py` here to verify both captures offline. To collect new results, copy check.py and [trial.py](../forecast-and-limits/trial.py) to fresh sibling directories with the same names as their current parents. Preload docker.elastic.co/elasticsearch/elasticsearch:9.6.0 and run `python3 -B check.py --capture` in the new vector-and-deadline directory. The helper starts one disposable Trial node at a time with networking disabled, one CPU, 3400m of memory and a 768m heap. It removes each node after use. The two JSON files contain image IDs, platform, Python version and HTTP exchanges. Existing captures cannot be overwritten.

[Plan](plan.ko.md). In both runs, four identical float coordinates of 0.5 worked with both similarity functions. Doubling them worked only with cosine. Both rejected zero and accepted the original again. The separate 383- and 384-dimensional float fields defaulted to int8_hnsw and bbq_hnsw respectively. No embedding model ran.

Only IDs a, b and d met the inclusive 1,000 ms cutoff. Truncating the synthetic timestamps to seconds before indexing added c in both runs. A separate missing-field query returned e each time. The search was restricted to the five alert IDs. No live rules, deliveries or workflows ran.

Run `python3 -IB rank-check.py` and `python3 -IB response-check.py` twice each in separate processes. Compare stdout with the corresponding run1.jsonl and run2.jsonl files. These standalone simulations check five search decisions and five write-time scenarios, including retries. The latter varies write delay as well as precision. The Elasticsearch test isolates precision.
