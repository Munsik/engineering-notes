# When a faster ES|QL query drops a required log

[한국어](PLAN.ko.md) · [Input and requests](protocol.py) · [Record](record.py) · [Check](verify.py) · [Earlier lab](../README.md)

Commit both plans and all three scripts before collecting data. This plan tests membership, boundaries and observable behavior. The fixtures are new. The old 9.5.7 local runs used a million documents and 300,000 documents in differently mapped indices, a moving time window in C, D, E and G, and an installation that included analysis-nori. We cannot reconstruct their exact inputs, profile traces, individual timings or original cache state. H on Hosted 9.5.5 lacks the full-value and text-conversion controls. Its zero count remains unexplained for that particular run.

Keep the earlier [9.6.0 console records](../rerun-local/README.md) as separate evidence. They already contain the placement, options and score checks on two nodes, two rounds each. The license lookup was empty. This protocol waits for an active Basic license and tests the missing field-derived analyzer case. It does not repeat the older console suite or infer the old license.

## Decision and independent predictions

A query returning fewer required rows changes the work. Reject it as a like-for-like performance improvement even if the time falls. When counts agree, compare document identities, multiplicities, fields and aggregates with a separate ledger before timing. Stop on missing or unexpected rows, partial results, truncation of a membership list or an unexplained difference. A deliberate top-N result is checked against the full input ledger.

| Test | Fixed input and change | Expected in each fresh run |
| --- | --- | --- |
| Scope | A is a routine request from payment. B and C contain `payment failed` from cart and payment respectively. | Message search BC, service-only replacement AC, restore BC, add the service condition C, reset BC. Search the combined message and service text ABC, prefilter AC, restore ABC. Verify the count separately each time. |
| A | Six identical inputs on dynamic text and match_only_text. In order, a is `connection pool exhausted`, b reverses the two terms, c is `POOL exhausted now`, d inserts `almost`, e is `pool healthy`, f is `request handled`. | Case-sensitive substring a, MATCH with AND abcd, analyzed phrase ac, restore substring a. Compare the two message mappings on identical documents. |
| B | On a through e use service names payment, Payment, payroll, cart, payment. IP last octets 0,127,128,255,130. Codes 500,499,503,200,201. | Equality ae, ERROR or WARN acd, status at least 500 ac, /25 ab, prefix ace, lowercase abe, concatenate an empty suffix ae, restored equality ae. Check counts with profiling off and on. Save operator names without assuming the optimizer uses the same plan. |
| C | Sort the fixed ERROR set by descending timestamp, then ascending row key. Return all columns then four. Change only the limit to five and restore ten. | The ten newest IDs are h13-11 down through h13-02. Both projections agree on all four fields. Five rows stop at h13-07. Compute JSON bytes after Python reserialization. Wire size is outside the test. |
| D | Same fixed window including WARN, INFO and one missing level. Compare CASE with SUM, conditional COUNT, then restore CASE. | All 85 IDs. For total, errors, warnings expect auth 2/0/0, cart 38/37/1, payment 45/44/1. |
| E | Compare all matching IDs and top ten hosts using one primary, exact totals, count descending and host ascending. Repeat changing only the lower boundary, only the upper boundary, then neither. | 81, 80, 82, 81 ERROR rows. h03 wins the tie at rank 10, h04 replaces it when the lower bound is exclusive. Including the upper endpoint adds one row without changing the top ten. Account for every omitted bucket. |
| F | On A’s documents keep the search term `pool` fixed, vary score metadata and insert only a preceding constant EVAL. Test equality separately on dynamic text. | IDs abcde before and after, positive scores when requested. Partial message equality and uppercase host yield none. Full message equality and lowercase host yield a. MATCH on indexed message after STATS fails with HTTP 400. |
| G | Four payment logs in the same fixed window. GET /p 200 31 uma, POST /cart 503 7 jin, the first with BAD for status and unrelated text. Compare DISSECT, GROK and restored DISSECT. | Both extract every field for the first two rows. DISSECT accepts BAD as a string. GROK requires a number. No extracted values for the unrelated row. Non-null status counts 3, 2, 3. |
| H | One indexed text message `connection pool exhausted`, keyword service `a`. | Indexed token 1, computed keyword token 0, full computed keyword 1, converted text token 1, absent token 0, restored keyword token 0. MATCH on the indexed field after STATS or LIMIT must return HTTP 400 identifying MATCH and the relevant command. |

C, D, E and G use [10:00, 14:00) UTC on November 29, 2026. The 87-document fixture for C–E has 81 ERROR documents, four other in-window documents and two extra ERROR controls at start minus 1 ms and exactly at the end. Host counts h01 through h13 are 1,2,3,3,4,5,6,7,8,9,10,11,12. The lower endpoint contains h03-00. The two services alternate by host number, starting with payment. The upper endpoint belongs to host `other`. G uses a separate four-document index. Both membership lists and DSL hit lists have a ceiling of 200. Reuse the [default ES|QL limit records](../../../editorial-103/esql-limits/README.md) and [empty-input checks](../../../editorial-103/reconciliation/verify.py).

**Analyzer control, 9.6.0 only.** The source document contains `Pools` and `available`, with no singular term. Expect `_analyze` to yield pools for standard and pool for english. Test the literal `Pools`, a concatenation of both fields and a field plus an empty string. Search for pool and pools in each case. The earlier literal yielded zero for pool under both analyzers. For nonconstant expressions predict 0/1 for standard and 1/1 for english. These are hypotheses about this expression. Preserve unexpected 0/1 outcomes, collect both runs and withhold any analyzer claim that disagrees with these controls. Inspect the raw fields and requests before attributing the cause. The verifier reports these cells separately and checks for repeat agreement.

## Isolation and checks

Place the files in `labs/search/esql/confirm154`. Use Python 3.10+, requests, Docker via a local Unix socket on a trusted host, and preloaded official Elasticsearch 9.5.7 and 9.6.0 images. The record command takes no cluster address, mounts no host data, and pulls no images. Run from this directory with a fresh output name. The default is `captures`.

```sh
python3 -B record.py inputs
python3 -B record.py capture
python3 -B verify.py
```

Each of the four nodes uses one CPU, 2,600 MiB of memory, a 1 GiB heap, one primary and zero replicas per index. Security, ML and GeoIP downloads are disabled on these disposable nodes with ephemeral IPv4 loopback ports. Run 9.5.7 A, 9.6.0 A, 9.6.0 B, then 9.5.7 B sequentially. Require active Basic before setup, one node, more than 15% free disk and at least 1 GiB free on the data filesystem. Use a new folder after any interruption. Stop on transport failure, nonmatching historical hashes, unexpected status, partial response, incomplete capture, wrong IDs, node reuse or missing cleanup. Preserve the first failure. Remove only the container and anonymous volumes created by the runner. Check for leftovers after forced termination.

Allow up to 240 seconds to start and 900 seconds to collect per node, plus calls in progress. HTTP timeouts are 4 seconds to connect and 90 seconds to read. Docker command timeout is 120 seconds. Expect 131 HTTP records on each 9.5.7 node and 149 on each 9.6.0 node after the license readiness loop. Each includes the request, response body, status, warning and timing. Keep request history, environment, image identity, cleanup and manifest. Review warnings and traces before publishing. If the versions differ, report the affected behavior by version. Recheck the raw file offline without counting that as an independent run.

Server `took` and elapsed client time have different boundaries. The latter spans dispatch through response body receipt and excludes later JSON parsing. Each case runs once per node, without a separate warmup or cache reset. Profiles and replayed baselines are separate requests. No analysis of speed ranking, throughput, production load, Hosted behavior or old medians follows from four small runs.

## Elastic references

- [Runtime search](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search) · [MATCH](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/match) · [TO_TEXT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/type-conversion-functions/to_text) · [Limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [ES|QL API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query) · [Performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance) · [LIMIT](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) · [Terms aggregation](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)
- [DISSECT](https://www.elastic.co/docs/reference/query-languages/esql/commands/dissect) · [GROK](https://www.elastic.co/docs/reference/query-languages/esql/commands/grok) · [Analyze API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze)
