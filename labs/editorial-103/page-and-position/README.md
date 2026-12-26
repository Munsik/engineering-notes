# Page offsets and token positions

[Plan](plan.md) · [First node](run1.json) · [Second node](run2.json)

Use Python 3.10+ with assertions on. From this directory, run `python3 -B recount.py` to recompute the two identical recount files from the archived inputs at 2085bdc. These were separate from the new comparisons.

For a fresh comparison, follow the [image and plugin download steps](../field-visibility/README.md) for 9.6.0, put the ZIP and compare.py in an empty directory and run `python3 -B compare.py` there. The runner verifies the ZIP, creates one network-isolated, single-node Trial container at a time (one CPU, 3400 MiB memory, 768 MiB heap) and removes its own container and volumes. The setup uses the earlier field-visibility runner. Each call records method, path, input, unused tag, status and parsed response. Host timing and generated identifiers are outside the comparison.

Two setup failures preceded the comparisons. Creating job a without its source index returned HTTP 400 (no such index raw-a). We created each source with one synthetic value before defining its job. Docker also rejected a relative symlink to the plugin ZIP. We used a verified regular file. Neither setup produced a completed pair.

Both runs reported two stopped jobs, zero assigned. Offsets 0, 0 yielded a twice. Offsets 0, 1 yielded a and b. At 2 only count remained after response filtering. The second title placed 교통 at position 2 instead of 1. For slop 0, 1, 0 the ID sets were {a}, {a,b}, {a} both times. Neither comparison measured throughput, job startup, or production relevance.
