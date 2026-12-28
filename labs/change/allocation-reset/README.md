# When does the replica recover after a node returns?

[한국어](README.ko.md)

Nodes start with `primaries` and the initial persistent override is `all`. Predict which action allows replica allocation after rejoin, clearing with `null` or restoring the original value. Review the [runner](run.py) and [checks](check.py).

Use Python 3 and Docker with the official Elasticsearch 9.6.0 image cached locally. Run here. The first command checks the archive. Fresh trials create a new directory.

```sh
python3 -B check.py
python3 -B run.py fresh
python3 -B check.py fresh
```

Basic license. Each trial uses three fresh containers with 2 CPUs, 1650 MiB of memory and a 512 MiB heap each. Authentication is off only inside a shared loopback network with no external connectivity or published ports. n0 is a dedicated master, n1 and n2 are master-eligible data and ingest nodes. Only n2 stops and restarts with its original data. One synthetic order, one primary, one replica. We set the index’s [allocation delay](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/delaying-allocation-when-node-leaves) to zero to isolate the allocation restriction.

Compare 26 requests and responses per [first](raw/run1.jsonl) and [second](raw/run2.jsonl) trial. Before stop, during outage, after rejoin, after clearing and after restoration, unassigned counts were 0, 1, 1, 1, 0. All reads returned one document. Absolute between-trial differences were zero for both counts at each step. Ignore node IDs, timestamps and duration. Check the settings layers alongside allocation explain. This does not simulate zone loss, simultaneous shutdowns or failed elections.
