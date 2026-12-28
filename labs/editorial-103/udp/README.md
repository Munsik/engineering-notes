# UDP receive buffer check

On 2026-12-19 we sent 64 four-byte sequence numbers to a local loopback socket and waited until all sends completed before reading. A new socket was created for each arm. Only the requested receive buffer changed within a pair. The [capture](counts.json) includes platform versions, sent and read sequences, actual socket sizes and Linux UDP counters for both runs.

| Requested bytes | Returned by getsockopt | Successful sends | Distinct reads | Missing | Increase in RcvbufErrors |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 4096 | 8192 | 64 | 9 | 55 | 55 |
| 131072 | 262144 | 64 | 64 | 0 | 0 |

Both pairs matched. Run `python3 -B check.py` to verify the file. To repeat on an idle Linux network namespace with Python 3.12, run `python3 -B check.py /tmp/new-udp-counts.json` with a new file path. The script targets only its own local receiver. Other traffic in the same namespace can change the UDP counters. Results can differ by kernel. This short burst does not measure sustained throughput, an Elastic Agent pipeline, or delivery over a network. See the separate [Filebeat controls](../../controlled/) for end-to-end counts.
