# Missing records and restored rules

[한국어](README.ko.md)

Run from the repository root in two fresh copies with Python 3.12.16 on Linux. The [plan](plan.ko.md) predates this reconciliation only. Source code and archived inputs are from cdaecbf. The checks extract the existing Python generators and compare stored responses offline. They never launch Elasticsearch.

```sh
python3 -IB labs/editorial-103/scope-and-rules/reconcile.py . > result.json
(
  set -e
  cd labs/editorial-103
  for f in synonym-cache/trial.py keep-matches/check.py rule-check/check.py restore-and-scope/compare.py tier-and-synonym/check.py
  do
    echo "$f"
    python3 -B "$f"
  done
) > replay.txt
```

Compare [first](run1/result.json) and [second](run2/result.json) outputs, including input hashes. The [first](run1/replay.txt) and [second](run2/replay.txt) transcripts contain the five offline checks. Both file pairs matched byte for byte. The Python version is part of the output.

For each of two stored runs, compare hour 492 and the other 23 hours across three profiles and 14 jobs each. A missing record has a null maximum. Compare the separate 16-job replay by detector. For synonyms, compare IDs and rule text, then required document IDs at five stages. Only the mutation of r10 and its repair are new synthetic examples in memory. This cannot establish delivery, effectiveness, throughput or recovery time.
