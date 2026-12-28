# Which records did the search cover?

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run the first two commands here with Python 3.10 or later. They verify the new responses and the historical records separately. The remaining commands create fresh captures with the [shared runner](../field-visibility/trial.py). Each run starts a separate self-managed Elasticsearch 9.6.0 Basic node with one CPU, 3,400 MiB of memory, a 768 MiB heap and no external network. The runner verifies and installs Nori but neither test uses it. Inputs are synthetic. The first attempt ran the runner's previous requests twice. Request comparison caught the mismatch. We connected the new sequence and started over. Only the corrected runs are included.

```sh
python3 -B check.py
python3 -B historical.py

out=$(mktemp -d)
mkdir "$out/search-scope" "$out/field-visibility"
cp check.py "$out/search-scope/"
cp ../field-visibility/trial.py "$out/field-visibility/"
cd "$out"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
curl -fSLO https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip
python3 -B search-scope/check.py --capture
```

Closing the old index removed a from wildcard results. Reopening it restored a. Scalar equality missed b with two tags. Expanding tags before filtering restored b. Both runs returned the same IDs at each step. The capture stores JSON responses without HTTP warning headers. We did not measure frozen storage, latency or ranking.
