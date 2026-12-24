# Policy scope and missing token counts

[한국어](README.ko.md)

Run from this directory with Python 3.10 or later. Both inputs are synthetic.

- [Routing](policy-plan.ko.md). Run `python3 -I -B policy-check.py` and compare with policy-run1.jsonl and policy-run2.jsonl. The six cases supply KQL matches as inputs. They do not execute Kibana or send messages.
- [Token counts](plan.ko.md). Run `python3 -B tokens.py` to verify tokens1.json and tokens2.json. For fresh captures use a separate checkout without those two outputs, the local Elasticsearch 9.6.0 Docker image and `--capture`. The [runner](../forecast-and-limits/trial.py) starts two successive Trial nodes without networking, each with one CPU and 768 MiB heap. When the second output was absent, summing complete pairs gave 70,000 and summing each field first gave 110,000 on both nodes. Neither total establishes the missing value. We ran no alert or billing jobs.
- [Independent arithmetic](sqlite-plan.ko.md). Run `python3 -I -B token_check.py` and compare token1.jsonl and token2.jsonl after the environment line. Seven SQLite cases cover the boundary, restoration and a missing call. The original two runs used Python 3.12.16 and SQLite 3.55.0. Two further checks with 3.14.2 and 3.50.4 differed only in the version line.
