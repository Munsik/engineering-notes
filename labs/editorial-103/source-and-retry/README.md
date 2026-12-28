# Check copied fields and retried items

[한국어](README.ko.md) · [Plan in Korean](plan.ko.md)

Run the following command at the repository root to check the two captures offline. To rerun, append --capture in a separate copy without run1.json or run2.json. Use Python 3.10 or later, Docker and a local copy of the official Elasticsearch 9.6.0 image. The script imports the image name and Docker helper from [trial.py](../field-visibility/trial.py).

```sh
python3 -B labs/editorial-103/source-and-retry/compare.py
```

We ran two fresh single nodes in sequence with networking disabled and no published ports. Each used a trial license, one CPU, a 3400m memory limit and a 768m JVM heap. [The script](compare.py) defines the synthetic inputs and checks. [Run 1](run1.json) and [run 2](run2.json) include the image ID, platform, Python version, requests and responses. We excluded cluster IDs, generated document IDs and elapsed times from the comparison.

- Both standard indices matched only abc with ignore_above set to 3 for code. Reindexing into targets with a limit of 4 created two documents in each. Keeping the full source made both abc and abcd searchable. Excluding code from the stored source left neither searchable in the copy.
- With generated document IDs, the first bulk request returned HTTP 200 with item statuses 201 and 400. After correcting the integer field in b, resending both items left two copies of a and one of b. Retrying b alone left one of each.

Both runs returned the same logical IDs and counts. We tested field searches in the copies and stored items per business key. We did not test collector behavior, throughput or production recovery.
