# Conflicting reviews and duplicate sections

[Expectations](plan.ko.md) cover two independent synthetic examples. Run with Python 3 and a locally cached Elasticsearch 9.6.0 Docker image. Each invocation creates a fresh single-node Trial container with no network or published ports, 3 GiB memory and a 1 GiB heap. It removes that container on exit.

```sh
python3 -B compare.py run1 > run1.log
python3 -B compare.py run2 > run2.log
cmp run1.log run2.log
```

Use unused output names. Each responses.jsonl stores method, path, status, response and warnings. The script defines the inputs and checks. The printed summaries matched across the two runs. Response times and generated identifiers may differ.

The latest verdict set grew from TP to FP and TP at the tie, then returned to TP at the cutoff. The decision to withhold judgment on a tie belongs to the reviewer. The two-index alias returned section 1 twice and displaced section 3. The fixed sort isolates duplicate results. No live alerts, human decisions, vector models or service availability were tested.
