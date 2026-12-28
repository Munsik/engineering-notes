# Does a flush make a document searchable?

[한국어](README.ko.md)

December 21, 2026. Docker Engine 29.1.3 arm64, Elasticsearch 9.6.0 Basic, image ID `sha256:af6b869f3145a0f58406a780a6a212e50f54ab52f7eee94b402790d45858cb17`. With the local image and Python 3, run from this directory.

```sh
python3 -B run.py fresh
python3 -B check.py fresh
python3 -B check.py
```

Use a new directory. Each round starts a disposable node with networking off, security disabled, two CPUs, 2160 MiB of memory and a fixed 768 MiB heap. No customer input or external cluster. On each node two indices have one primary, no replicas and periodic refresh disabled. Each gets IDs 1 and 2 with matching integer values. Only the order of refresh and flush changes. Every sample reads ID 1 before search, segments and stats. The GET may affect internal state. The calls are sequential, not an atomic snapshot.

Both rounds returned zero hits initially. Refresh first gave two hits with no committed segment. Flush first gave zero hits with one committed segment. Both orders ended with two hits and one committed segment. Replacing ID 1 with value 3 and refreshing left two live documents and one deletion marker. No variation in these counts across rounds. Disk analysis runs last because it can flush. The 50 rows per run include the version and license reads. The pilot used a filter that returned empty settings and was excluded before rerunning both rounds with nested fields.

The checker compares request sequences and counts. It also recomputes the separate [Hosted tables](../segments-and-merge/results/) from preserved summaries. The two replica configurations in experiment B are different conditions. No new Hosted run, restart, timing benchmark or disk reclamation test is implied.
