# Which agent collected the event? Which alert did we acknowledge?

These are synthetic decision examples for Ingest 08 and Detection 03. They do not start Elastic services. See the [Korean notes](README.ko.md), [case definitions](compare.py), [archive recount](originals.py), [run one](run1.json) and [run two](run2.json).

- One enrollment owns two sequences from a single file after the switch. The target settings and control are fixed. Compare sequence counts with collector identity. A previous ID and an unknown ID both block rollout for different reasons. Check duplicates and gaps at cutoff, then verify recovery in a fresh run.
- At 09:44 UTC, compare a rule and group count with the current alert. Assume one open alert at a time. An earlier acknowledgment can outlive its alert in the history. Clearing a second acknowledgment still leaves a positive balance. Hold the decision on missing IDs, incomplete histories and ties with no known order.
- The [Fleet archive](../../field-validation/) separates policy, image and reenrollment trials. [Window counts](../../ops-checks/results/) use UTC start inclusive and end exclusive. Columns are fire, notified, suppress and receipt documents. The [11:43 recurrence](../../detection/silencing/results/ech-9.6.0.json) tested a group snooze. It provides no measurement of acknowledgment behavior.

Run from the repository root with Python 3.11 or later. Each pass uses a separate process and directory. Investigate any unexpected verdict or difference. Matching files do not establish delivery, readership or performance.

```sh
script="$PWD/labs/editorial-103/collector-and-alert/run.py"
out=$(mktemp -d)
for i in 1 2; do
  mkdir "$out/$i"
  (cd "$out/$i" && python3 -IB "$script" > result.json)
done
diff -u "$out/1/result.json" "$out/2/result.json"
```
