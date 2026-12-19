# Which count reached 4,130?

[한국어](README.ko.md) · [Ingest 03](../../../src/content/docs/en/ingest/03-no-gap-ingest.md)

The sender wrote one synthetic 256-byte message for each sequence from 0 through 3,999. Each of the trials in the first table used a fresh index with automatic document IDs. No fingerprint, persistent queue or load balancer was configured. The UDP input fed Filebeat, which balanced its output across two Logstash receivers.

| Trial at 500 EPS | Output total / failed | Elasticsearch count | Sequences seen twice |
| --- | ---: | ---: | ---: |
| [Original stop 1](../../replay/results/udp-1-stop-500.json) | 4,130 / 130 | 4,000 | 0 |
| [Original stop 2](../../replay/results/udp-2-stop-500.json) | 4,260 / 260 | 4,130 | 130 |
| Controls [1](pair-1.json) and [2](pair-2.json), each | 4,000 / 0 | 4,000 | 0 |
| Stops [1](stop-1.json) and [2](stop-2.json), each | 4,130 / 130 | 4,000 | 0 |

All six had 4,000 received events, 4,000 output acknowledgments and 4,000 distinct stored sequences. The old second stop has 3,870 singletons and 130 pairs (1,950 through 2,079). The final count independently agrees with the decoded sequence list. No original Elasticsearch IDs or path-specific acknowledgment traces survive. [Filebeat retries](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication) are one possible explanation. A failed output count cannot establish the cause or the number of repeated events.

Run `python3 -B check.py` here to decode the [12 original trials](../../replay/udp.py) and check the four new summaries. To recapture, use Python 3.10+ on an idle Docker engine with the four [images](environment.json) cached and run `python3 -B capture.py NEW_DIRECTORY`. The script creates its own internal network, disposable containers and temporary configs. It publishes no ports. Only synthetic test traffic belongs on this network. Security is off on the isolated Elasticsearch node.

Rancher Desktop, arm64, December 20, 2026. Elasticsearch 9.6.0, Filebeat and Logstash 9.5.5. Within the new series only the stop request changes. Order was control, stop, stop, control. The sender starts ten messages every 20 ms for eight seconds. The host requests a stop about two seconds after the start signal and allows 25 seconds to exit. Both exits were clean. Compared with the original, path labels, authentication, client location, timing and the keyword mapping changed. This is an independent check. It does not reconstruct the old shutdown or test recovery after restart.

Samples contain elapsed seconds, index count, UDP received, output acknowledged, active, failed and total. The capture waits for four stable samples and zero active output events. It refreshes and compares count, unique document IDs and sequence numbers, payloads and an independent terms aggregation over complete messages. Summaries retain path totals, missing sequences, every repeated record and a digest of sorted rows. In the initial four-trial pilot, singletons were checked live and discarded. A digest alone cannot reconstruct them. The verifier checks this archive. New scheduling may give different results.

## Which events were processed again?

The [second series](recorded/) repeats the four trials with sender and storage ledgers. [Six more stops](stops/) use offsets of 2.00, 2.08, 2.16, 2.16, 2.08 and 2.00 seconds. Across both series and the four controls and stops above, all four controls and ten stops stored 4,000 documents each. Every stop recorded 130 output failures.

The [controlled comparison](ack/) kept both receivers up. A test link in the synthetic sender forwards the first connection to A, then reconnects to B. Batches contain at most 130 events, pipelining is off, the queue waits up to one second and the output timeout is three seconds. The normal arm forwards the response. The delay arm holds only the first reply for five seconds. The stable arm repeats the delay, changing only the document key. Conditions run forward and backward.

In each delay run, both Logstash counters (input and output) increased by 130 on A and 4,000 on B. Check the first response, both paths, identical input timestamps, distinct sequence numbers assigned by Elasticsearch and 260 distinct IDs for events 0–129 in [run 1](ack/delay-1.json) and [run 2](ack/delay-2.json). The timestamp belongs to Filebeat. It does not time the two receivers. With stable IDs, the same 4,130 processed events left 4,000 documents because the second index operation replaced the first in the same index. This depends on the action and target. Never use message text alone as the event key in production.

This isolates the cause in the controlled comparison. It cannot tell us which response was lost during the historical stop. We withdrew the old second stop as support for the failover decision. Its independently decoded counts remain here to prevent confusing a stored document count with the output counter.

Run `capture.py NEW_DIRECTORY` using Python for the ledger series. Append `--stops` or `--ack` for the other two series. Run `python3 -B ledgers.py NEW_DIRECTORY` on the generated compressed TSV files. The three ledgers.json files preserve the row counts, hashes of uncompressed ledgers and comparison results.

[The raw ledgers](trials.tar.xz) contain 32 TSVs for 16 trials, with 64,000 sender rows and 64,260 stored rows. The four earlier pilot runs had no TSV output. Run `python3 -B ledgers.py --archive` to validate every row against the synthetic payload, document IDs, frequencies and manifest hashes without unpacking the archive to disk. Each send row has the sequence, monotonic sender clock (ns) and payload SHA-256. Each storage row records the sequence, document ID, operation sequence number, receiver, Filebeat timestamp and payload SHA-256. Compare sequences within one trial. The clocks have different origins. The verifier sorts pairs before comparing them because search order can differ from ledger order.
