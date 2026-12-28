# Vector decoding and request exclusions

[한국어](README.ko.md) · [Plan](plan.md) · [Run 1](run1.json) · [Run 2](run2.json)

On December 22, 2026, two fresh, network-isolated Elasticsearch 9.6.0 Basic containers returned the same status codes, decoded coordinates and ID sets. Each run used one node and one primary per index. Input and requests are in [check.py](check.py). The raw files include the Docker image ID, platform and Python version.

- A client requiring a Base64 string could decode 0/2, 2/2 and 0/2 vectors when switching from default to binary fields and back. Both decoded to (1, 2, 3). This covers one mapping and two encodings on a new node.
- Of four IDs, only A is a probe. Excluding the path dropped A and B. Excluding the probe label instead kept B, C and unlabeled D. Restoring the query returned all four. Rewriting C with the same ID did not add another hit. This checks search inputs only. It cannot establish model behavior, alert delivery or incident coverage.

Run `python3 -B check.py` and `python3 -B historical.py` here offline. The latter recounts saved [upgrade](../../change/upgrade-95-96/results) and [Hosted](../../repeat-96/ech-ml.json) responses separately. For new captures, use a disposable checkout without run files. Put the matching analysis-nori-9.6.0.zip in the working directory and preload the official Docker image. Run `python3 -B check.py --capture`. The [shared runner](../field-visibility/trial.py) checks the plugin digest, creates and removes each container and its volumes in sequence. Neither test uses the analyzer.
