# What does one row represent?

Two fresh Elasticsearch 9.6.0 single-node trial clusters ran the same [synthetic inputs and assertions](cases.py) on 2026-12-19 KST. For the host, image, network isolation and reproduction procedure, see the [parent lab](../README.md). Run `python3 -B verify.py` here to check all 32 requests in each [first](run1.ndjson) and [second](run2.ndjson) capture. Line numbers below are one-based. Both runs produced identical result rows.

| Article | Lines | Comparison | Limit |
| --- | --- | --- | --- |
| Access 03 | 4–10 | Four input events with IDs r1, r1, r2 and null gave five rows after expanding and filtering indices. Both counts of distinct IDs were two. One row lacked an ID. | Synthetic audit fields only. The experiment does not measure real audit fan-out or guarantee exact cardinality. |
| ML 10 | 11–20 | Three alerts with two labels yielded three rows. Repeating one label increased the total to four and the number of labeled rows to three. Three alert IDs remained. | One extra lookup match. This isolates join behavior from alert generation and decision quality. |
| Ingest 05 | 21–32 | The sender expects 1–12. Ten input rows include 2 twice and omit 7–9. Grouping by sequence first leaves three full blocks numbered 0, 1 and 3. | Filtering those three rows for fewer than three observations would return none. Compare with expected block IDs before inferring completeness. No transport was exercised. |
