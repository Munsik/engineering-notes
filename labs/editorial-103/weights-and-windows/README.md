# Counts and rank windows

[한국어](README.ko.md)

Run `python3 -B compare.py` here to verify both archived runs. To capture new responses use --capture in a separate copy without es1.json and es2.json. Python 3.14.2 and the shared forecast-and-limits/trial.py runner use a local Elasticsearch 9.6.0 Docker image, starting two fresh trial nodes in sequence with networking disabled.

- Anomaly detection 09. Keep one failure and one success document. Only the represented counts change from 1 and 9 to 9 and 1 and back. Expect one failure field value throughout and rates of 10%, 90% and 10%. This isolates the formula in a single filters bucket. No composite datafeed, APM capture or ML job ran.
- Search 06. Verify both synthetic input lists of 11. A ranks first and eleventh, B second and tenth. All other documents occur once. Fix size at 2 and the rank constant at 60. Observe the omitted window first. Expect winners B, A and B for explicit windows 10, 11 and 10. At 11, 1/61 + 1/71 exceeds 1/62 + 1/70. At 10, A loses its second contribution.

Reject partial responses, unexpected decisions or failed recovery. Both runs matched expectations. Omitting the window returned B then A in both. We did not compare latency, embeddings or reranking.

Run `python3 -B reading.py` to check prompt hashes. To repeat the two local proxy readings, use --capture with gemma4:latest in Ollama in a copy without reading outputs. The passage includes the paragraph under review and its neighbors. Compare the two JSONL outputs separately from the original takeaway probes. No reader approval is inferred.
