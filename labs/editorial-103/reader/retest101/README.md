# Storage and flow reading probes

Run with the existing local reader environment from a fresh output directory. Set R to the absolute directory containing this README.

```sh
python3 -B "$R/retest.py" revision
python3 -B "$R/pairs.py"
```

The first invocation repeats the existing free response, constrained choice, explanation and unconstrained choice probes for the two revised takeaways. Only the first pass of the first three modes enters the existing aggregate files. The second invocation uses the [additional questions and prior expectations](plan.md) after inspecting the first experiment. Prompts contain no answer key. Each file retains all answers from one pass. See [the editorial review](../../../../planning/reviews/evidence-103/batch101-review.md) for conflicts between reasons and decisions. These are model responses. We did not test with human readers.
