# Which payment logs belong in the result?

[한국어](PLAN.ko.md) · [Inputs and requests](protocol.py) · [Capture](record.py) · [Offline checks](verify.py) · [Earlier lab](../README.md)

Freeze both plans and all three scripts in one commit before capture. The outcomes below are predictions. Hold the change if a normal payment log appears in the failure-only view or disappears from the view that uses failures only to boost scores. Verify coverage and identifier semantics before interpreting cache counters or timings.

This follow-up uses new synthetic inputs. We cannot recover the original IDs from D’s million logs. Keep the earlier local 9.5.7 medians, F’s storage and time summaries for 300,000 documents and I and J on Hosted 9.5.5 as historical summaries. `run.py` includes a local `exp_i` function. No record establishes its use on ECH. There is no J function. This test cannot recover the missing code or samples.

## Predictions and comparisons

1. **Clauses in the same bool.** Fix seven documents on November 29, 2026 UTC. Document a is payment ERROR 200, b is payment INFO 503, c is payment INFO 200, d is cart ERROR 503, e is payment ERROR 503, f is cart INFO 200 and g is payment WARN 500. A suspected failure means ERROR or exactly 503. Validate, count and search separately for each query. Check both IDs and scores.

| Input | Expected IDs | IDs with a positive score |
| --- | --- | --- |
| Only the two `should` clauses for ERROR and 503 | a b d e | a b d e |
| Add only `must_not` for cart | a b e | a b e |
| Payment filter alone | a b c e g | None |
| Add both `should` clauses in the same `bool` as the filter | a b c e g | a b e |
| Set the minimum to 1 | a b e | a b e |
| Put a separate `bool` containing both `should` clauses in the filter alongside payment | a b e | None |
| Restore the default in the same `bool` | a b c e g | a b e |

2. **Date boundaries.** The inclusive interval from 09:15:30.000 to 10:15:30.000 covers b and c. Append `||/m` to the start only for a, b, c, g, then both bounds for a, b, c, d, g, then the end only for b, c, d. Reset for b, c. Document e is at 09:14:59.999, g at 09:15:00.000, d at 10:15:59.999 and f at 10:16:00.000. Fixed dates test boundaries. They cannot reproduce cache use with a moving `now`.
3. **Mappings and article template.** Document x contains `host-00007`, `10.0.0.7` and `connection pool exhausted`. Document y uses another host and subnet and swaps the last two words. Start with dynamic mapping, then set only the host name to keyword, then add an explicit ip type, then change only the message to match_only_text. A dynamic name should yield `host` and `00007` as tokens. A term for the full name should match only x on .keyword and nothing on the original field. Expect the reverse with keyword. The CIDR `10.0.0.0/24` should match x only with ip. The phrase should match only x in all four indices. With 256 characters on x and 257 on y, only x should have `marker.keyword`. Save the mapping and tokens. Separately use the regular index template, document and three filters as written in both articles. Expect the ID returned at ingestion. Change just the CIDR, numeric lower bound or user in turn for zero matches each time. Expect one again after restoring the original filters. This does not test the built-in logs data stream or storage savings.
4. **Numeric identifiers.** Store lead, plain and eight with strings `0007`, `7` and `8` and numbers 7, 7 and 8. The string `7` should match plain, numeric 7 should match lead and plain, strings `0007` and `8` should match lead and eight, numbers 7 and 8 should match all three, and the numeric range [7,8) should match lead and plain. Returning to string `7` should restore just plain. Test the default long field first on each version. On a new index change only `index_terms: true` on long. Expect HTTP 400 naming that parameter on 9.5.7 and HTTP 200, a stored setting and the same IDs on 9.6.0. Leave the original field intact. These results do not establish query implementation details or speed.
5. **Exact count and top hits.** Of documents numbered 0 to 16,383, those with remainder 3 after division by 4 are dev and the others are prod. Timestamps advance by 1 ms per ID. Ask for the latest ten prod documents with `track_total_hits` at its default, true, false and default again. Expect exactly 12,288 for true, no total field for false and either a lower bound of 10,000 or an exact 12,288 for the default. The ten latest IDs must stay the same.
6. **Cache counters.** Put those 16,384 documents on a single primary. Once writes finish, merge only this test index to one segment. Repeat a 16-document pattern 1,024 times. Exercise seven `must` combinations of a payment term, ERROR or WARN terms and a range for status 500 or higher. Expect 8,192 matches for each single condition, 4,096 for each pair and 2,048 for all three. Move all three and the single payment term to `filter` in separate cases. Expect unchanged counts and maximum score zero. Run 40 requests per condition without a separate warmup and disable the request cache. Check exact totals, origin, uniqueness and membership of the ten returned hits on each request. We do not compare every ID or break ties in ranking.

Clear both caches only on the disposable test index before each block. Record primary `cache_count`, `cache_size`, hits and misses before and after. Clearing entries does not guarantee a fresh usage history. Check whether insertions coincide with terms as in the older I without assuming a specific cache entry or hit count. Expect no request-cache hits or misses with that cache off. Separately repeat the same `size: 0` aggregation four times each with the request cache off and on. Expect payment and cart to have 8,192 documents each and the total to be 16,384. Report any lack of reuse when enabled. Divide query cache hits by hits plus misses. With zero lookups the rate is undefined. Segment eligibility does not guarantee insertion.

## Running and stopping

Use an isolated, trusted machine with a local Docker Unix socket, preloaded official 9.5.7 and 9.6.0 images, Python 3.10 or later and requests. Place these files under `labs/search/query-dsl/confirm154`. Stop if the pinned historical files in the parent lab differ. Always use a new output folder.

```sh
python3 -B record.py inputs
python3 -B record.py capture
python3 -B verify.py
```

Both the collector and verifier accept `--output`, defaulting to `captures`. The collector takes no cluster endpoint or credentials and pulls no images. Start one disposable single-node Basic container at a time with security and ML disabled. Run 9.5.7 A, 9.6.0 A, 9.6.0 B, then 9.5.7 B. Each uses one CPU, 2,600 MiB of memory, a 1 GiB heap, an ephemeral IPv4 loopback port and no host volumes. Indices created explicitly have one primary and zero replicas. The article template keeps the replica default, so cluster health may be yellow. Check each search for successful primary execution and timeouts.

Save startup status, request data, responses, warnings, timestamps, node and image identities and cleanup confirmation per run. Allow 240 seconds for startup and 900 seconds per capture plus any call already in progress. Docker commands have a timeout of 120 seconds and HTTP connect and read timeouts are 4 and 90 seconds. Preserve evidence and stop on a transport failure, changed inputs, reused node, unexpected response or incorrect result. The `finally` block removes only the container created by the script and its anonymous volumes. Verify cleanup after forced termination. The verifier compares runs and reports B minus A within each version. Rechecking the same data adds no independent run.

Keep server `took` apart from monotonic client time from just before dispatch to receipt of the response body. Medians include all requests in their respective block. No claim about latency distributions, throughput, performance ranking at other scales or earlier ECH results follows. Keep version results separate. Withhold affected conclusions if decisions differ between runs or warnings remain unexplained. Review environment metadata, warnings and errors before publication. An offline check alone cannot authorize publication.

## Elastic documentation

- [Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query) · [Range](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query) · [Validate](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query) · [Search](https://www.elastic.co/docs/solutions/search/the-search-api)
- [Dynamic mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping) · [Keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword) · [IP](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ip) · [Match-only text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)
- [Numeric fields](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/number) · [Elasticsearch release notes](https://www.elastic.co/docs/release-notes/elasticsearch) · [Profile](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile)
- [Node query cache](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings) · [Shard request cache](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache) · [Clear cache](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-clear-cache) · [Index statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)
