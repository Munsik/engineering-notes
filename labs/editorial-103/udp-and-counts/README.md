# UDP counters and ML input counts

[한국어](README.ko.md) · 2026-12-24

Run each command twice in separate processes from this directory. Keep new outputs separate.

- `python3 -B families.py` needs Linux procfs, IPv6 loopback and a quiet network namespace. It sends 64 synthetic 256-byte datagrams to a fresh local socket before reading. Start and end list IPv4 and IPv6 buffer errors and socket drops, in that order. Compare differences with missing IDs. Both runs lost 58, with changes of 0, 58 and 58. Buffer accounting varies by host. A missing counter or concurrent traffic precludes attribution.
- `python3 -B denominators.py` calculates two means from synthetic requests in one bucket. Each pair gives latency in milliseconds and an error flag. Dropping the second latency changes the mean from 150 to 100 and the latency count from two to one. Both flags remain observed. The script reproduces both trial files. It does not run an ML job.
