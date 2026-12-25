# Pipeline requests and receipt IDs

See [the comparison plan](plan.ko.md). On 2026-12-25 two independent self-managed Elasticsearch 9.6.0 Trial nodes ran sequentially in Docker with networking disabled, 3 GiB per container and a 1 GiB heap. Each log starts with the image ID. With the local image already available and a UTF-8 locale, run from this directory.

```sh
python3 -B compare.py fresh1 > fresh1.log
python3 -B compare.py fresh2 > fresh2.log
diff -u fresh1.log fresh2.log
gzip -dc run1/responses.jsonl.gz | python3 -c 'import json,sys
for line in sys.stdin:
    verb, path, status, body, warnings = json.loads(line)
    print(verb, path, status, str(body)[:180], warnings)'
```

The generator in compare.py fixes each synthetic request. The archives contain parsed responses, status codes and warning headers. Both license probes initially returned 404 before confirming an active Trial. Compare the submitted fields and status sequence after startup. Server timestamps and document metadata can differ.

- Both runs returned 200, 400 (pipeline size), 200 for the same decoded definition. The submitted fields matched on all three reads per run. An unchanged GET after rejection does not prove that a new deployment succeeded. No processor ran.
- Each run returned two conflicts. The business requirement matched one existing receipt out of two. After separate creation of the v2 receipt in the stale index, reads still returned v1 at the original ID and v2 at the new ID. Neither a workflow nor external delivery was exercised.

The two preliminary attempts are excluded from those counts. Each has its own script and recorded response prefix. The initial assertion compared all fields including server timestamps. The second attempt (parse) stopped on a response decoding error. Its undecoded response was unavailable, so the cause is unknown. The final script suppresses Expect and saves unexpected non-object output for diagnosis.
