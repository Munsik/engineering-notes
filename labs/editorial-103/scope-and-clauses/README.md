# Search scope and Boolean clauses

See [the comparison plan](plan.md) for the two independent acceptance criteria and synthetic inputs. Run from this directory with Python 3 and a local Elasticsearch 9.6.0 Docker image. Each invocation uses a fresh single node (Basic, 3 GiB container, 1 GiB heap, no external network, security off). Keep the network isolated. The script removes its own container and anonymous volumes on exit. Use new directory names.

```sh
python3 -B compare.py new1 > new1.txt
python3 -B compare.py new2 > new2.txt
diff -u new1.txt new2.txt
python3 -B recount.py
```

On 2026-12-25 KST, run1 and run2 used the same image ID in the text logs. The JSON lines in each directory contain the method, target, HTTP status, response and warnings. See compare.py for exact request bodies. After refresh, all six searches per run finished with zero failed shards. The total and sorted index/ID pairs agreed across runs for each request. Timings and generated metadata need not match.

- Data 05. Both targets returned a and b. Only the middle request substituted spare/a for old/a. Restoring the list recovered both required pairs. This checks a coverage test, without moving any data between tiers or running a detection rule.
- Search 02. With two matches required, three clauses kept b and c. Grouping x and y in one clause kept c alone. Reverting recovered b and c. The other two documents never passed. This tests eligibility only.
- recount1.txt and recount2.txt are identical recalculations of archived summaries at 10fbb87. They cannot reconstruct individual latency samples or matching IDs in experiment D. They are separate from the two new executions.
