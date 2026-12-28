# Receive queues and monthly boundaries

[한국어](README.ko.md) · 2026-12-21 · [Pre-run criteria in Korean](plan.ko.md)

Each comparison used synthetic input in two fresh Docker containers with external networking disabled. The two experiments ran independently.

- [UDP](udp.py) [run 1](udp1.json) · [run 2](udp2.json). The receiver waited until the sender had sent 64 datagrams of 512 bytes over Linux loopback. In both runs it read 7 with 4,096 bytes requested (8,192 effective) and 64 with 262,144 requested (425,984 effective). Missing counts varied by zero across runs. Neither condition produced extra copies. See the [image ID](udp-image.txt). This deliberate pause cannot determine a production buffer size or locate historical losses.
- [Elasticsearch 9.6.0 trial](trial.py) [run 1](run1.json) · [run 2](run2.json). Each node had one CPU, 2100 MiB of memory and a 768 MiB heap. October in UTC selected IDs 2 and 3 for a total of 12. The Seoul range selected IDs 1 and 2 for 6, but UTC buckets placed ID 1 on September 30. Seoul buckets assigned 2 to October 1 and 4 to October 31. IDs and amounts matched across runs. After copying four orders into a regular index with create, the default retry failed with HTTP 409. With proceed, HTTP 200 came with four conflicts. All original values remained unchanged. Remote connectivity and writes during cutover were outside the test.

Use Python 3.10 or later here. The first two commands check saved results. The rest run new trials with local images in a separate directory. [Verification](verify.py) recounts earlier [stop tests](../../replay/results), [remote copies](../../repeat-96/local-remote.json) and [Hosted results](../../repeat-96/ech-migration.json).

```sh
python3 -B verify.py
python3 -B trial.py
out=$(mktemp -d)
for n in 1 2; do
  docker run --rm --pull=never --network none --memory 96m --cpus 1 -i python:3.12-alpine python -B - <udp.py >"$out/udp$n.json"
done
python3 -B trial.py --capture >"$out/runs.jsonl"
```
