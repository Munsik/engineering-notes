# Stored sequence numbers and snooze history

[한국어](README.ko.md) · [Design in Korean](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B check.py` here for offline verification. To repeat the experiment, copy this directory without the two JSON files alongside the [driver](../ids-and-source/trial.py) in the same relative layout. With Docker and the driver’s Elasticsearch 9.6.0 image available locally, run `python3 -B check.py --capture`. Each run uses a fresh self-managed Trial node with no external network or published ports. The driver removes the node and volumes. The records include Python version, architecture, image ID, synthetic inputs, requests and responses.

- ES|QL grouped stored documents by sequence number. Python compared the groups with two hypothetical sender records. The same four documents gave zero of three or one of four missing. After a late arrival the latter dropped to zero of four. The extra copy remained. Without a sender record there is no denominator.
- The second candidate query from detection 03 at 1ab09a9 uses the synthetic index and fixed time in place of the system index and current time. It selected all three groups. Sorting each group by time and comparing its latest expiry with the cutoff left one active under the specified exclusive end rule. That check assumes complete, strictly ordered snooze history for one rule, with no indefinite pauses.

Both runs agreed on IDs, counts and decisions. No UDP packets, Kibana policies, production records or notification deliveries were involved.
