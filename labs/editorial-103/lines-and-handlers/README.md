# When totals hide missing records

[한국어](README.ko.md) · [Comparison plan](plan.ko.md)

Run `python3 -B compare.py` here to check both sets of requests and responses offline. For new runs use --capture in a separate checkout with no run1.json or run2.json in this directory. Keep the repository layout. The runner in ../forecast-and-limits/trial.py needs Docker and the local Elasticsearch 9.6.0 image. Each fresh, network-isolated Trial node runs both tests with separate inputs and is removed before the next starts.

* One synthetic document represents one completion. For 15 minutes starting at midnight UTC on January 1, 2026, each minute has two completions. Change only the line label on the second completion. Both indices give identical minute, service and transaction buckets. The second line loses all 15 entries. We tested aggregation keys only. There was no ML execution or production ledger.
* Simulate two messages with grok. Move the same failure handler between the processor and the pipeline. The good input yields a username and a continuation marker in both cases. The malformed input yields an error marker but no username. Only the processor handler also allows the continuation marker. Simulation does not test indexing, the failure store or delivery.

Both runs returned the same results. The checks do not estimate performance or detection quality.

Run `python3 -B reading.py` to verify the bilingual passage hashes and read all final answers. The first and second files preserve earlier model answers before the ingest comparison became a table. Keep both sets for offline checks. A new --capture requires a separate copy without reading1.jsonl or reading2.jsonl and an existing local Ollama gemma4:latest matching the saved digest. The model saw the same questions across revisions. These short excerpts are not a human reading test or an approval.
