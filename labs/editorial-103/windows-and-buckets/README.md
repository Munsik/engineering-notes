# Fusion windows and aggregation intervals

[한국어](README.ko.md) · [Plan](plan.md) · [First capture](run1.json) · [Second capture](run2.json)

Run `python3 -B check.py` here. To capture again, use a separate checkout without the two captures and add `--capture`. The [runner](../forecast-and-limits/trial.py) uses two fresh network-isolated Docker nodes in sequence, each with Elasticsearch 9.6.0 Trial, one CPU and a 768 MiB heap. Both runs returned the same IDs, scores, counts and means.

With size 2, section 2 won at window 2. Section 3 won both at window 10 and with the window omitted. Five documents cannot distinguish 10 from any larger window. Do not infer latency or relevance. On a separate index, hourly means of 16% hid different ten-minute means. We measured averages only. No ML jobs ran.

Run `python3 -B fusion-check.py` and `python3 -B interval-check.py` separately for simulated ranks and rule conditions. Compare stdout with the two corresponding JSONL files. These calculations include a truncated candidate list and a missing sample followed by recovery.
