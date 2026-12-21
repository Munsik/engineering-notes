# Which records survived?

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run the first command here to verify recorded calls with Python 3.10+ and assertions enabled. The other commands use the [shared harness](../field-visibility/trial.py) to run two fresh Elasticsearch 9.6.0 Basic containers in sequence. Each has no external network, one CPU, 3,400 MiB of memory and a 768 MiB heap. The harness installs a digest-checked Nori plugin. Neither case uses it. The code generates synthetic inputs, taking one UTC timestamp per pair of runs to stay within both writable windows. Each capture records the image ID, environment, method, route, payload, optional tag, HTTP status and response.

```sh
python3 -B check.py
out=$(mktemp -d)
mkdir "$out/series-and-filters" "$out/field-visibility"
cp check.py "$out/series-and-filters/"
cp ../field-visibility/trial.py "$out/field-visibility/"
cd "$out"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
curl -fSLO https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip
python3 -B series-and-filters/check.py --capture
```

- Both runs wrote a, b, b. With host alone as the dimension, only a survived. Adding device as a dimension in a separate stream retained a and b. The last b conflicted in both cases. The routing path stayed fixed.
- The team query matched a and b. Adding a production filter returned a and c. Requiring one match or nesting the team condition returned only a. Restoring the previous query brought c back.

Both runs agreed on item status, stored values and matching ticket IDs. No timing or production recovery claim follows.
