# Comparison plan · 2026-12-22

Run twice on fresh isolated Basic 9.6.0 nodes. Keep shard count, index settings and requests fixed between runs. Reject any unexpected status, partial result, extra or missing ID, wrong top hit or recovery failure. Compare status codes, ordered IDs and host sets across runs. Record timing fields but draw no performance conclusion.

- At 0 and 900 seconds, expect two hosts per half-open 15-minute bucket. Four records are fixed. Change only the second pair of host names from a,b to c,d and back. The union should be 2, 4, 2 while the maximum per bucket stays 2. Inspect actual keys. Withdraw the distinction for an input if names are stable throughout. No ML job runs.
- The correct document is always a. Two synthetic orthogonal vectors represent two documents. Switch the read alias to a second index that swaps the coordinates, keeping the query fixed. Expect b first instead of a. Change the query to the corresponding coordinate and expect a again. Roll back index and query together and verify a. If the original query retains a across the switch, this example does not demonstrate the risk. No embedding service, concurrency or availability test.
