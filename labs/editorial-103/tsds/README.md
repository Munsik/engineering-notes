# Distinguish a retry from a different time series

A single HTTP 200 response can include both successful and rejected writes. We tested whether changing the gauge value alone allows a second point at the same timestamp. The unit is one create item within a single bulk request. No Elastic Agent, Logstash or production data was involved.

## Protocol and prediction

Use one fresh Elasticsearch 9.6.0 Basic node per run with the same mapping, one primary and no replicas. The two dimensions are host and device. Each batch uses the node clock at the start of the run as its origin. Send six items in the following order. The origin differs by run to keep the points inside the writable time range.

| Item | Device | Offset in seconds | Gauge | ID | Expected status |
| --- | --- | ---: | ---: | --- | ---: |
| 1 | a | 0 | 10 | generated | 201 |
| 2 | a | 0 | 10 | generated | 409 |
| 3 | a | 0 | 25 | generated | 409 |
| 4 | b | 0 | 25 | generated | 201 |
| 5 | a | 1 | 25 | generated | 201 |
| 6 | a | 2 | 25 | my-fingerprint | 400 |

Compare 2 with 1 for an exact retry, 3 with 2 for the changed measurement, and 4 and 5 with 3 for separate devices and timestamps. Item 6 is a separate invalid-ID probe on an unused timestamp. Check the parsing error as well as its status. A changed status, a changed stored value for the first point, a missing expected series or a different stored count fails the check.

## Reproduction

From this directory, verify both [first](run1.json) and [second](run2.json) captures offline with Python 3.11 or newer.

```sh
python3 -B check.py
```

To reproduce, inspect the code and use a local Docker context with the 9.6.0 image already installed. We used Rancher Desktop on arm64, two vCPUs and 5.79 GiB available in the VM, one CPU and 1800 MiB per container, a 640 MiB heap and Python 3.14.2. The runner disables authentication only inside the isolated container with no external network, published ports or host mounts. It removes only its own container after each run. Use a new output path to keep the original captures intact.

```sh
python3 -B check.py --run > fresh-runs.txt
```

Each JSON record holds the image ID, environment, epoch milliseconds and six HTTP exchanges in method, path, body, HTTP status and response order. The runner prints each record on a single line followed by a verification line. The archives preserve the parsed responses with indentation. An initial setup attempt reached cluster health before license readiness and received 404 on the license check. We excluded that attempt, gated on Basic readiness, normalized returned timestamp representations and repeated both runs with the same code.

## Results and limits

Both batches returned HTTP 200 with errors set to true. All six item statuses matched in both runs. Search returned three points each time, including 10 for device a at offset zero. The two conflicts shared the original ID. A conflict cannot establish whether a producer sent a retry or a different value. Check the source record and dimensions before discarding it. The two batches do not estimate conflict rates, quantify latency or establish how a collector handles errors.
