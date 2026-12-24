# Collector identity and model memory inputs

See the [pre-run expectations](plan.ko.md). Run from this directory with Python 3 and a cached official Elasticsearch 9.6.0 Docker image. The script starts one disposable container with networking disabled, no published ports, a trial license, a 3 GiB limit and a 1 GiB heap. Use a fresh output directory each time.

```sh
python3 -B compare.py repeat1 > repeat1.log
python3 -B compare.py repeat2 > repeat2.log
cmp repeat1.log repeat2.log
```

Each responses.jsonl row records the method, path, HTTP status, response body and warning headers. Compare the sorted sequence and agent ID pairs and the estimate or error for each request. Request timings and index metadata may differ.

Both runs returned two hits in all four states. The count of pairs matching the assignment was 2, 1, 1 and 2. The second event had the old ID in the second state and no ID in the third. The two missing-input requests for partition cardinality both returned HTTP 400. With the input present, both runs returned 26mb, 167mb and 26mb in order. The projections in the two logs matched. Neither test measures Agent rollout success, model training or memory consumption.
