# Approval traces and latest scores

[한국어](README.ko.md)

Plan for two independent, sequential runs with fresh offline Elasticsearch 9.6.0 Basic nodes. Use the same synthetic documents on both. Capture in an empty working directory containing the verified analysis-nori-9.6.0.zip used by [the runner](../field-visibility/trial.py). Run `python3 -B path/to/check.py --capture` once. Run `python3 -B check.py` to verify both captures.

* Require a recorded approval for each marker. Of A–E, C has a rejection and D has no decision. Both need investigation. E is approved without a marker and lies outside this audit. Compare explicit rejections with a query including absent approval. Expect C alone, then C and D. No execution or authority can be inferred from a missing value.
* Require two measurements for the latest run. At each of five successive UTC minutes check one newest document. Expect low scores at r0 and r3, equal thresholds at r1, unknown at r2 and recovery at r4. Compare the article's strict score thresholds with the same query including nulls. Only the latter should return r2. Route that case to data review. No document, tied timestamps and later retries need separate checks.
* Fail on any unexpected ID, partial response or disagreement. Withdraw the query recommendation if the mapping, required evidence or success criteria change. Compare IDs, not timings. These are ES|QL tests. No Kibana rules, workflows, AI inference or equipment actions run here.

## Results

Both runs returned exactly the expected IDs. [Run one](run1.json) and [run two](run2.json) include the environment, requests and responses. Each offline node had one CPU, a 3400m memory limit and a 768m heap. Run `python3 -B historical.py` separately to recount the Hosted [steps](../../field-validation/steps.json) and [grades](../../search/rag-eval/results/ech-9.6.0.json). None means a field was absent from the retained steps. Agreement is 36 minus missed and extra flags.

## Missing judgments

Run `grades.py` with the same procedure as check.py on another two nodes. Only the run ID changes in the [aggregation](../../search/rag-eval/workflows/eval-score.yaml) adapted to a local index. Expect 0.8 for four passes out of five and null for an unknown ID. Independently supply those values to the alert filter with correctness 0.9. Fail if either is a drop or if the extra null test misses the unknown. [First](grade1.json) and [second](grade2.json) responses matched. No workflow wrote these scores.
