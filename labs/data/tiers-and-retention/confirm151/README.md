# Which ledgers did the search cover?

[한국어](README.ko.md) · [Plan](PLAN.md)

The [audit list](input.json) requires four records from three indices. A filter excluding the frozen tier returned two records without a partial failure. Without that filter an unavailable shard could also leave two records. Allowing partial results then showed the failure in the response body. Refusing them produced HTTP 503. Compare both membership and response status.

The [recorder](capture.py) used four fresh local Trial nodes, two per version. We did not measure the first rule execution on an uncached cloud repository or its cost. Run the verifier here to check the stored responses.

[9.5.5 A](955-a.jsonl) · [9.5.5 B](955-b.jsonl) · [9.6.0 A](960-a.jsonl) · [9.6.0 B](960-b.jsonl)

```sh
python3 -B verify.py 955-a.jsonl 955-b.jsonl 960-a.jsonl 960-b.jsonl
```
