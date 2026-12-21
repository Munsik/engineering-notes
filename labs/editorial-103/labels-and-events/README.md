# Checking the input count and the positive label

[한국어](README.ko.md) · [Plan in Korean](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run from the repository root at 3df1c51b41d0d59a5f91da48c311d9e0e07dd0e0 with this directory added. We used macOS on arm64, Python 3.15.0 and Node.js 25.8.1. Leave assertions enabled. The script writes only temporary inputs. It never sends the generated Console commands.

```sh
for i in 1 2; do
  python3 -B labs/editorial-103/labels-and-events/check.py > "check-$i.json" || exit 1
done
cmp check-1.json check-2.json
```

Both runs produced identical JSON, including hashes of the scripts and inputs. Freezing the clock for the synthetic generator yielded 642 documents. The archived 9.6.0 Hosted summary reports 643. Without the original documents we cannot attribute that difference.

For the archived local test, match fire actions to events by rule, group and millisecond, then compare the alert ID and status with the receipt. Group and status alone give eight keys for twelve receipts. Adding the rule gives twelve here. Masking each receipt in turn leaves one unconfirmed delivery each time. This says nothing about human response.

For s23 the saved RRF order places the two relevant sections third and fourth. At k=3 a threshold of 2 rejects all binary labels. A threshold of 1 gives recall 0.5 and nDCG 0.306574. The scorer ran twice against saved ranks. No new searches, alerts, notifications or model answers were generated.
