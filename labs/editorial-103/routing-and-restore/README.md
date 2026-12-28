# Routing, read access and order recovery

[한국어](README.ko.md) · [Design and failure criteria in Korean](plan.ko.md)

Run `python3 -B check.py` and `python3 -B access.py` here to check the saved requests and responses offline. For fresh captures, copy this directory and the sibling [driver](../ids-and-source/trial.py) into a separate tree with the same layout, leaving out the four JSON files. With Docker and the local Elasticsearch 9.6.0 image specified by the driver, run the two commands in sequence, adding `--capture` to each. The scripts refuse to overwrite files. Each run starts a new self-managed Trial node with no network or published port and removes its volumes. The records include the image ID, architecture and Python version. The role test substitutes random passwords only in the curl input stream.

- [Run 1](run1.json) and [run 2](run2.json) placed the routed and default writes on shards 3 and 2. A retry left two documents when routing was optional and one when it was required. After snapshot restore, A and B matched the count of B and C. Only replaying the deletion as well as the insertion recovered the expected IDs.
- [Access 1](access1.json) and [access 2](access2.json) used the same search with each synthetic account. The preference string identifies the account in the driver. The role query restricts access. Adding unrestricted read access changed the first account’s result from two to four documents. Removing it restored the original pair.

Both repetitions agreed on IDs and counts. These functional checks on ordinary indices do not measure throughput, production access controls, downtime or compatibility across versions.
