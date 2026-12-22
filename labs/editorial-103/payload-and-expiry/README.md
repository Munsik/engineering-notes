# Message integrity and forecast retention

[한국어](README.ko.md) · [Plan before capture](plan.ko.md)

From this directory run `python3 -B udp.py` and `python3 -B forecast.py` to check the saved observations. Append `--capture` only in a separate copy without the four output files. Use Linux loopback for UDP and Docker with the local 9.6.0 image in the [isolated runner](../forecast-and-limits/trial.py) for ML.

[UDP 1](udp1.json) and [UDP 2](udp2.json) record the read limit, sent and returned lengths in bytes, first and last characters, truncation flag and received SHA-256. All three IDs arrived at both limits. Only the 10,241-byte payload read with a 10,240-byte limit lost its last byte. This tests recvmsg, without Filebeat or Elastic Agent.

[Trial 1](run1.json) and [Trial 2](run2.json) each used a fresh single node without external networking. Both jobs produced 24 distinct hourly timestamps. Subtracting forecast_create_timestamp from forecast_expiry_timestamp and dividing by 86,400,000 gives 14 days by default and 30 with expires_in set to 30d. These are scheduled expirations in internal test records. The test did not observe deletion or measure accuracy.
