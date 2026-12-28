# Sample weights and score membership

[한국어](README.ko.md)

Use `python3 -B historical.py` to recount the archived 9.5.5 downsample example and the two Hosted 9.6.0 result sets. This does not rerun either job.

Run `python3 -B check.py` here to compare the requests and responses from [run 1](run1.json) and [run 2](run2.json) against the [predefined checks](plan.ko.md). To capture new responses, copy this folder without run*.json and the sibling [runner](../field-visibility/trial.py) into a scratch tree with the same layout. Use its local 9.6.0 image and matching Nori archive. From the folder with analysis-nori-9.6.0.zip, run `python3 -B /path/to/means-and-scores/check.py --capture`. The runner installs Nori but neither query uses it. Each offline Basic node has security enabled, one CPU and a 768 MiB heap. The captures include the platform and image ID. Existing files are never replaced.

- The two windows have means of 20% and 100%. Weighting each window equally gives 60%. Giving each non-null value the same weight yields 160 / 4 = 40%. The null contributes no measurement.
- With a threshold of 90 inclusive, the three comparable records yield a and c initially, then b and c. Keep the missing current score and interim result separate.

The two runs agreed on all counts, averages and IDs. These are synthetic searches on ordinary indices. They do not run downsampling, anomaly detection or alert delivery, or measure performance.
