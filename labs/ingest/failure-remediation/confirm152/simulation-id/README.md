# Inspect the document inside the simulation response

[한국어](README.ko.md) · [Plan](PLAN.md) · [Requests and responses](runs)

Read `docs[0].doc.error` even when the HTTP status is 200. The [simulate ingest API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest) returns a transformed document without indexing it.

We tested a single synthetic repair case on four fresh local Trial nodes. Each of 9.5.5 and 9.6.0 ran twice. Both calls on every node returned HTTP 200. The restore pipeline ran before the default pipeline and both calls produced the same transformed source. Without an input ID the document returned a parsing error mentioning `_id`. With `_id` set to `sample-1` there was no document error. We reversed the order for each second run. The target still held 240 documents each time. This result applies to the tested request and pipeline pair. It does not establish a requirement to specify an ID on an ordinary write.

Run `python3 -B compare.py verify runs` here to check all 84 exchanges offline. To collect new data, use `python3 -B compare.py capture fresh` with an unused directory, Python 3.10 or later, requests, a local Docker Unix socket and both official images already installed. The [recording harness](../record.py) starts one disposable local node at a time with one CPU, 2,600 MiB of memory and a 1 GiB heap. Each node uses synthetic inputs, a loopback port and no access controls. Use an isolated test machine. Do not expose it on a shared interface.
