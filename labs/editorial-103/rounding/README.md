# Does a one-point change on screen require a full percentage point in the source?

[한국어](README.ko.md) · [Manufacturing AIOps](../../../src/content/docs/en/ml/anomaly-detection/09-manufacturing-aiops.md) · [Run 1](run1.json) · [Run 2](run2.json)

I indexed the same ratios in a `double` and a `scaled_float` with a scaling factor of 1,000. At query time both scripts multiply the doc value by 100 and call `Math.round`. Only the mapping differs. This separates the precision of the [numeric field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/number) from the [runtime conversion](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-transform).

| Input | Scaled doc value | Integer from double | Integer from scaled_float |
| ---: | ---: | ---: | ---: |
| 0.8123 | 0.812 | 81 | 81 |
| 0.8132 | 0.813 | 81 | 81 |
| 0.8144 | 0.814 | 81 | 81 |
| 0.8145 | 0.815 | 81 | 82 |
| 0.8149 | 0.815 | 81 | 82 |
| 0.8150 | 0.815 | 82 | 82 |
| 0.8190 | 0.819 | 82 | 82 |

Both runs produced the same table. Scaled doc values are displayed to three decimal places. The eighth document had no value, giving seven values per runtime field in each run. The 0.01 percentage point difference between 0.8144 and 0.8145 changed the integer only in the scaled field. The larger 0.09 point difference between 0.8123 and 0.8132 left both at 81. This checks conversion precision. It does not measure anomaly scores or false positives.

On December 20, 2026 KST, I ran two separate Elasticsearch 9.6.0 trial nodes on Rancher Desktop arm64. Each node had one CPU, 2,100 MiB of memory, a 768 MiB heap, ML disabled, no external network, published ports or host mounts. Each run made 12 HTTP requests including setup and verification. Run `python3 -B trial.py` offline to compare responses with independent decimal calculations. With the same image cached locally, run `python3 -B trial.py --capture` for new observations. Each output line contains one run. The script removes its own containers afterwards.
