# Sent IDs and reconstructed fields

[한국어](README.ko.md) · [Decision rules before capture](plan.ko.md)

Run from the repository root with Python 3.10+ and both Docker images already installed. The first command checks the archive offline. The others capture fresh files outside this archive. Each of two runs uses a new container with external networking disabled. The synthetic inputs match by sequence and field value. Generated timestamps, ports and cluster identifiers can vary.

```sh
python3 -B labs/editorial-103/ids-and-source/verify.py
python3 -B labs/editorial-103/ids-and-source/trial.py --capture > es-new.jsonl
for n in 1 2; do
  docker run --rm --pull=never --network none --cpus 1 --memory 96m -i -v "$PWD/labs/ingest/_sender/send.py:/tmp/send.py:ro" -w /tmp python:3.12-alpine python -B - <labs/editorial-103/ids-and-source/udp.py > "udp-new-$n.json"
done
```

- [UDP](udp.py) · [run 1](udp1.json) · [run 2](udp2.json). Python 3.12.16 on aarch64. The [sender](../../ingest/_sender/send.py) sent five messages over IPv4 loopback in the control. Padding one message caused a local EMSGSIZE error on ID 2 or 4. All successful sends arrived. The model drops IDs 2 and 4 and duplicates 5 in the two error cases. Both yield three unique IDs out of four sends. Replaying the missing ID (4 or 2) gives five entries with four unique IDs. Storage, replay and deduplication are simulations. No network loss was observed.
- [Elasticsearch](trial.py) · [run 1](run1.json) · [run 2](run2.json). One self-managed 9.6.0 trial node per run, 1 CPU, 768 MiB heap, standard indices. GET returned both keyword arrays unchanged with stored source. Synthetic source returned a,b for both. Keeping all of route restored b,a,b only for that field. A consumer requiring both arrays unchanged would reject both synthetic cases.
- No differences in counts or field values across runs. The [offline check](verify.py) also recalculates the earlier [hicard results](../../data/storage-footprint/results/9.6.0). After force merge, logsdb saved 59.15% and 59.09% versus std. The order of CPU times reversed. These two checks establish no performance ranking.
