# Counter windows and per-user baselines

Local, synthetic, self-managed Elasticsearch 9.6.0 Trial, arm64 image ID af6b869f3145a0f58406a780a6a212e50f54ab52f7eee94b402790d45858cb17. Python 3 and Docker CLI. From this directory run each command serially with the image already present. Each call removes its own isolated node. Responses use the filters in the request paths. Inputs are generated in compare.py. See [the initial and follow-up expectations](plan.md).

```sh
python3 -B compare.py fresh1
python3 -B compare.py fresh2
python3 -B compare.py fresh3 --extend
python3 -B compare.py fresh4 --extend
python3 -B recount.py
```

- Only run1 and run2 are the initial complete pair. For the UTC window [00:00, 00:05) on January 1, 2026, 9 minus 3 is 6. For samples at minutes 1, 2 and 3 the query returned 8. Both edge runs moved the samples to 0, 120000 and 299999 ms, yielding 6.000019998617072. The gauge query returned HTTP 400 in all four. Each pair agreed. These are index mappings chosen for the test. No UDP traffic or Fleet policy was involved.
- Read the records for January 15 [00:00, 01:00) UTC after both jobs close. Both initial runs processed 26,960 documents per job with bucket_count 336 and no final records in the target hour. The follow-up added one normal hour and extended the datafeed end by one hour. Both jobs processed 27,040 documents each and reported 80 events in the target bucket. Only the partitioned job returned a record, A with actual 40 and typical 10.010864918427764. These results do not isolate the effect of changing the end time alone.
- Incomplete attempts are separate. The startup license check returned 404 before the retry loop was added. The capacity attempt used default model memory and hit 429 on open. After setting 32mb per job and a fixed 60s query delay, numeric start and end values produced HTTP 400 in parse. Completed runs use strings. Each log contains the responses obtained up to termination.
- recount.py only rereads archived stop and forecast outputs. Run it from the repository tree. No fresh delivery or forecast is inferred.

Run `python3 -B reading.py` to check the revised prompt hashes. For new captures use a fresh copy with no reading1 or reading2 JSONL files and add `--capture` with the recorded Ollama model. The before files use the takeaways at f095198. The revision uses 1bb4454. Each language and article was queried twice per version. This is a model proxy only.
