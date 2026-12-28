# Can we still find the original document?

[한국어](README.ko.md) · [Plan](plan.ko.md) · [First run](run1.json) · [Second run](run2.json)

Use Python 3.10+ with assertions enabled. Start here in this directory. The first command checks saved calls. The remaining commands run the [shared harness](../field-visibility/trial.py) twice in sequence in fresh, network-isolated Docker containers. Use an empty output directory. The harness checks the plugin digest. Nori is installed but neither test uses it.

```sh
python3 -B check.py
out=$(mktemp -d)
mkdir "$out/keep-matches" "$out/field-visibility"
cp check.py "$out/keep-matches/"
cp ../field-visibility/trial.py "$out/field-visibility/"
cd "$out"
docker pull docker.elastic.co/elasticsearch/elasticsearch:9.6.0
curl -fSLO https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip
python3 -B keep-matches/check.py --capture
python3 -B keep-matches/check.py
```

Each run made 51 requests on Elasticsearch 9.6.0 Basic with one CPU, 3,400 MiB of memory and a 768 MiB heap. The captures include the environment and each method, path, synthetic input, optional tag, status and response. Compare the mappings, rule IDs and matching document IDs for each query after refresh, with the request cache off. Cluster IDs differed. All three comparisons agreed across runs.

- Raising the field limit left old unmatched. Only new matched after the next write. Both matched after rewriting old.
- The same title matched one query before and one after replacing the set with just the new rule. The matching query changed. Restoring both rules and adding one rule to the original set each produced both matches.

These checks cover exact IDs in small fixtures. They do not estimate speed, relevance or recovery in production.
