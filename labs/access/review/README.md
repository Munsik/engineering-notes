# Who can read the four tickets?

[한국어](README.ko.md)

December 20, 2026. [Run one](run1.jsonl) and [run two](run2.jsonl) used separate fresh Elasticsearch 9.6.0 trial nodes on Rancher Desktop. Each had two CPUs, 2,050 MiB of memory, a 768 MiB heap, one primary and no replica. The container has no external network or published ports. The [runner](run.py) uses loopback HTTP inside it and deletes only the container it starts. A local copy of the specified image is required for a new run. No credentials are written to the logs. Key IDs are retained to match invalidations.

Both runs use identical synthetic tickets 0 through 3. Even IDs belong to A. Odd IDs belong to B. Each has a fictitious contact and a salary of 3,000 plus 1,000 times the ID. Compare all fields against the same query with A only, both restrictions, selected fields only, and both restrictions plus a second unrestricted read grant. Reverse the order on the second node. Compare the unrestricted case against each single restriction, each single restriction against both, and both against the additional grant. Check exact IDs, fields and means. Never interpret a null mean as a salary of zero.

All five searches on each node succeeded. Each attempted write returned 403 and every retry after invalidation returned 401. Both restrictions returned tickets 0 and 2 with only the department and ticket number. Adding the second grant returned all four tickets with contacts and mean salary 4,500. Counts and status codes agreed across runs.

For rotation, the manual call used the new key. The simulated job kept the old key. After invalidation its search failed with 401 and switching only the configured key restored 200. This is an Elasticsearch client fixture. No scheduler, Kibana login, SSO, TLS, external inference or production deployment was tested. The four-second key passed the initial search, then failed after a six-second wait with invalidated still false. A longer-lived control still worked. These observations do not establish the instant of expiry.

From the repository root, the first two commands use archived results. The last two collect and check a separate pair. Each file contains 46 requests, including setup. Timings from the separate 20,000-document experiment stay in [the original directory](../).

```sh
python3 -B labs/access/review/check.py
python3 -B labs/access/replay.py
python3 -B labs/access/review/run.py new-review-runs
python3 -B labs/access/review/check.py new-review-runs
```

## Reading check

[Five new questions in each language](read.py) used isolated excerpts, with no answer key, other language or prior turns in the prompt. A local Ollama model, gemma4:31b, supplied a reason and a decision for each. [First pass](first-read.jsonl) matched 9 of 10 labels. In English, the reader applied one example document ID to an unidentified search. After separating the two lab requests and the investigation in both languages, the [same questions](reader.jsonl) matched all 10. Repetition does not measure first-time human comprehension. The raw responses include the input and model digests.

Use a full checkout. Run the first command for the historical comparison, the second to check current prompts against the revised record and the last only to query a running local model into a new file.

```sh
python3 -B labs/access/review/read.py --history
python3 -B labs/access/review/read.py
python3 -B labs/access/review/read.py new-answers.jsonl
```
