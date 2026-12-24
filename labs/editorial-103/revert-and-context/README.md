# Reverting one day of results and adding one section

[한국어](README.ko.md) · [Comparison plan in Korean](plan.ko.md)

From this directory use Python 3.10+ and run `python3 -B restore.py` and `python3 -B context.py`. These replay the saved exchanges and check request identity. Review the answers and records separately. For new captures use --capture in a disposable checkout without the corresponding numbered output files. Keep the repository layout. Run one script at a time.

* restore.py reuses the Docker runner in ../forecast-and-limits/trial.py and needs its local Elasticsearch 9.6.0 image. Each run uses a fresh offline Trial node. The initial job failed to open (HTTP 429) with the default memory limit. Both saved runs set 16 MB. Hour zero is midnight UTC on January 1, 2026. Check the last 24 hours of 192 hourly values for the spike at offset 175. Both runs returned the same four final records before revert and after replay, none after revert with deletion or after reset. These are separate synthetic runs, not a reconstruction of missing Web logs results.
* context.py needs local Ollama with gemma4:latest already present. Check the recorded digest before comparing runs. The script builds prompts from the synthetic corpus in ../../search/retrieval-layer. It does no retrieval. Only the explicit duration question with section 2 produced the default of four hours in both runs. Two observations per condition cannot establish success rates or explain Hosted responses.

Run `python3 -B reading.py` to check prompt hashes for the first passages (609eb94) and revisions. The first responses are in first1/2.jsonl. For a fresh follow-up use --capture without reading1/2.jsonl, keeping the first files. Two short passages in each language went to the same local model twice per version. The Korean passages stayed fixed. The English wording changed after the first pass. This checks specific interpretations with a model only.
