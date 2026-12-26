# Can two equal counts describe different requests?

[한국어](README.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B trial.py` offline. Use `python3 -B trial.py --capture` with Python 3.10+ and the cached image named in the script to print fresh captures. Each run starts and removes its own network-isolated Elasticsearch 9.6.0 trial container with a random password, one CPU, 2,100 MiB and a 768 MiB heap. No host mounts or published ports. Ran on Rancher Desktop arm64 on December 20, 2026.

Each file contains 23 requests with response bodies and ten selected audit records. Only the relevant fields for five synthetic request IDs are retained. Both runs agreed.

- Searching for an existing and an absent ID produced two grants apiece with different hit counts (1 and 0). Only the response establishes which document was returned.
- Three roles with no privileges tested the default, true and false actor settings. Only true included the actor on the change itself. The corresponding grant retained the same request ID in each case. This checks raw events before integration processing.
- Seven synthetic records represent two streams. The first three minutes include A = x, y, z and B = x, x, z. A record at minute three enters B only with the later exclusive bound. The verifier derives both frequency tables independently from the submitted documents. These data cannot reconstruct past ECH audit events or actual Agent Builder calls.

[Audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) · [Access 03](../../../src/content/docs/en/access/03-audit-log.md) · [Search 11](../../../src/content/docs/en/search/11-agent-traces.md)
