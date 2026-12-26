# Test one Korean synonym rule at a time

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Index](index.json) · [First run](run1.json) · [Second run](run2.json)

From this directory, verify the saved responses with Python 3.10+ and assertions enabled. The rest of the commands use the [shared harness](../field-visibility/trial.py) for two fresh network-isolated Elasticsearch 9.6.0 Basic nodes in sequence. Each has analysis-nori 9.6.0, one CPU, a 768 MiB heap and 3,400 MiB of memory.

```sh
python3 -B check.py
out=$(mktemp -d)
mkdir "$out/rule-check" "$out/field-visibility"
cp index.json check.py "$out/rule-check/"
cp ../field-visibility/trial.py "$out/field-visibility/"
cd "$out"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
curl -fSLO https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip
python3 -B rule-check/check.py --capture
```

On both nodes the first candidate returned HTTP 201 and remained in the set despite one failed reload. Removing it restored a successful reload. With one synthetic title, test-1 matched only while the second rule was present. Hit counts were 0, 1 and 0 with identical IDs across runs. Compare the rule lists, reload failures and query results. This checks the validator only. The historical 9.5 runs used different fixtures. An early read while the second file was still being written failed. Both completed files passed verification.
