# Incremental snapshot bytes

On December 19, 2026, [run 1](run1.ndjson) and [run 2](run2.ndjson) used separate new Elasticsearch 9.6.0 trial nodes and empty filesystem repositories. See the [parent configuration](../README.md#repeat). The runner adds a repository path inside the disposable data directory. No host mount or shared repository is involved.

[Four writes](cases.py) each triggered a refresh. We then blocked writes, took two snapshots and requested a force merge to one segment twice, measuring after each request. The byte column refers only to `stats.incremental.size_in_bytes`. Both runs followed the same pattern.

| Lines | State | Segments | Incremental bytes |
| --- | --- | ---: | --- |
| 11–13 | First snapshot | 4 | Positive |
| 14–16 | No change | 4 | 0 |
| 17–20 | First force merge | 1 | Positive |
| 21–24 | Same request again | 1 | 0 |

This local test does not measure cloud billing, metadata overhead, retention effects or continuous writes. Run `python3 -B verify.py` here to check both files. To repeat, use `python3 -B fresh.py snapshots "$work/snapshots"` after the parent setup in the parent directory.
