# Which series got forecasts?

[한국어](README.ko.md) · [Plan in Korean](plan.ko.md) · [1](run1.json) · [2](run2.json) · [HTTP 400](setup-errors.json)

The first two Python commands check the older captures and replay the new requests against their recorded responses. The last two run and verify two fresh, sequential, network-isolated Docker containers. Preload the Elasticsearch 9.6.0 image named in trial.py. Use Python 3.10+ with assertions enabled. Each trial node uses one CPU, 3,400 MiB and a 768 MiB heap. The captures include the image ID, architecture, Python version, generated inputs and HTTP responses. Each call lists method, path, body, case, status and response. Generated IDs, polling counts and resource usage may vary.

```sh
cd labs/editorial-103/forecast-and-limits
python3 -B archive.py
python3 -B trial.py
out=$(mktemp -d)
cp trial.py "$out"
python3 -B "$out/trial.py" --capture
python3 -B "$out/trial.py"
```

| mean | model_bytes 1 | model_bytes 2 | Δ (2 − 1) |
| --- | ---: | ---: | ---: |
| 16 MiB | 24,510,464 | 24,641,536 | +131,072 |
| 32 MiB | 24,772,608 | 24,248,320 | −524,288 |

The input contains 336 synthetic observations for two hosts across 168 hourly buckets. Each job processed all rows. The mean-only runs and the mixed job returned 24 timestamps from January 7 at 23:00 through January 8 at 22:00 UTC, 2026, all from detector 0. The mixed job also had a population detector at index 1. It contributed no forecasts. The population-only request returned HTTP 400 both times. Acknowledgment does not establish support. See the [forecast API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast). Check the start time too. These results include the last input hour.

After reopening each mean-only job, peak matched current usage and the two reported limits matched configuration. Both showed ok and zero bytes exceeded. A larger current value alone cannot establish a hard limit event. These samples do not measure steady-state costs, forecast accuracy or the earlier Hosted runs.

Two setup attempts stopped at HTTP 400. The first sent numeric start and end times. We used epoch milliseconds as strings. The second passed from and size to anomaly job stats. Only the data frame analytics stats request retained pagination. We saved both error bodies separately. Each corrected run began with a new node.
