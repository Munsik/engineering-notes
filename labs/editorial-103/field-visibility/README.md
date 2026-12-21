# Which document is missing?

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Two independent, sequential, network-isolated Elasticsearch 9.6.0 Basic nodes with analysis-nori 9.6.0. Each used one CPU, 3,400 MiB of memory and a 768 MiB heap. All examples are synthetic. The captures record the Docker image ID, architecture, Python version, plugin digest and API calls (method, route, input, unused tag, status, response). The code creates the inputs. Use Python 3.10 or newer with assertions enabled.

```sh
python3 -B trial.py
out=$(mktemp -d)
cp trial.py "$out"
cd "$out"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
curl -fSLO https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip
python3 -B trial.py --capture
python3 -B trial.py
```

The first command validates saved responses. The last two run two fresh nodes and verify the new captures. Only the ID sets and token sequences are compared across runs. Generated IDs and timing may vary.

- At a keyword limit of four, b and d had no indexed code, while b and c appeared in the ignored list. At five, b and c matched ABCDE. Only d still lacked a code.
- A match query for 도시 found a and c with standard and a, b and c with nori. Both split at the comma. Only standard kept the particle in 도시를. Both runs produced identical sets and tokens. This does not estimate retrieval quality, parser throughput or historical recovery.
- Setup stopped once on an undefined path helper and once on HTTP 401 before data entry. We corrected the helper and restored the image entrypoint after installing the plugin. We fixed a five-column reader for six-column captures and waited for both files before validation. No observations were replaced.
