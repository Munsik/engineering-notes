# Approval targets and routed documents

[Comparison plan](plan.ko.md) · 2026-12-25 · Docker on arm64, local Elasticsearch 9.6.0 Trial image. The script starts one isolated single node per run, with networking disabled, 3 GiB container memory and a 1 GiB heap. Security is disabled only in this disposable environment. The script removes the container and anonymous volumes on exit.

From this directory, with the image already available, run sequentially.

```sh
python3 -B compare.py fresh1 > fresh1.log
python3 -B compare.py fresh2 > fresh2.log
diff -u fresh1.log fresh2.log
```

One run had a transient 404 while waiting for the license. Both confirmed active Trial before testing. ES|QL reported the default 1,000-row limit. At most two input documents were queried at once. The logs show the image ID and sorted outcomes. Each responses.jsonl line records the method, path, HTTP status, parsed response and warnings. The script generates the inputs and checks partial results. Startup probes, timing and metadata can vary.

1. We assumed one record per execution joined to the corresponding request. Both approvals were true. The number of matching targets was 2, 0, 1 and 2 in both runs. A null target in the third pair left one unknown. These are ES|QL comparisons of synthetic records. No real approvals, workflow runs or equipment operations took place.
2. Two routes placed E1 and E2 on separate primary shards. In the shared ID index, the two hits formed one ID group and two event groups. With distinct IDs, both keys yielded two groups. Both runs agreed. The two indices have the same explicit settings and mappings. Do not assume the selected routes will separate documents in another index. The script checks shard assignments before writing.
