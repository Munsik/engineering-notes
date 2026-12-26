# Bulk conflicts and missing source records

[한국어](README.ko.md) · [Plan](plan.ko.md) · [First run](run1.json) · [Second run](run2.json)

Run `python3 -B check.py` here to replay both saved request and response sequences. For fresh trials, use a separate checkout with this directory and its sibling `forecast-and-limits`. Omit both run files in that copy and run `python3 -B check.py --capture` with Docker and the Elasticsearch 9.6.0 image available locally. The shared trial helper starts one isolated single-node Trial container at a time.

Both runs used synthetic inputs. With one primary and no replicas, the two create batches returned 201, 409, 201 in order and left three documents each. B retained its prior amount, 20 or 90, for the same incoming 20. Repeating a January 1 UTC reindex updated A and deleted nothing whether C was removed or moved to January 2 at the source. Both copies still held C. Only the confirmed removal was reconciled by deleting the destination copy of C. Document values and operation counts agreed across runs. Response times and hit order are outside the comparison. This does not test remote migration, concurrent changes, 429s, performance or subscription eligibility.
