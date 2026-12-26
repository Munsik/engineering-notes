[한국어](README.ko.md)

# Write the same order before and after rollover

Does the mapping in the updated template govern the current write? The [runner](run.py) starts a fresh Elasticsearch 9.6.0 Basic node per trial with two CPUs, 2160 MiB of memory and a 768 MiB heap. Security is disabled only inside a disposable container with no external network or published ports. The runner accepts no cluster address.

Run the first command here with Python 3 to check the saved results. For new trials use Docker and a local `docker.elastic.co/elasticsearch/elasticsearch:9.6.0` image. Choose a directory that does not exist yet for `fresh`.

```sh
python3 -B check.py
python3 -B run.py fresh
python3 -B check.py fresh
```

1. Add the number 35 to a synthetic order as `elapsed` and index it as `long`. Change the template to `keyword` and preview the next index. Change the default pipeline output to the string `35ms`.
2. Submit the same order with the same retry ID once before and once after rollover. Only rollover separates the two sets of probes. Compare the mappings, processor output, ingest simulation, write response and stored hits.
3. [Run one](raw/run1.jsonl) and [run two](raw/run2.jsonl) each contain 21 requests and responses. The [checker](check.py) compares order, method, route, body and status. It obtains generated index names from each rollover response.

Both runs returned HTTP 200 for ingest simulation with a document error only before rollover. Actual writes went from 400 to 201 and stored counts from one to two. The counts at each stage differed by zero between runs. Both types remain, so check searches and aggregations separately after writes recover. These trials measure neither performance nor a historical production incident.
