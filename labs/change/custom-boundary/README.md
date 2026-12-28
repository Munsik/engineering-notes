[한국어](README.ko.md)

# Restoring a built-in setting and tracing a custom pipeline

Can a version number reveal a settings change? Does keeping a pipeline guarantee its transformation runs? The trials test these questions separately.

## Reproduce

Use Python 3, Docker and a locally available `docker.elastic.co/elasticsearch/elasticsearch:9.6.0` image. Run from this directory. The first command checks the saved results offline.

```sh
python3 -B check.py
python3 -B run.py fresh
python3 -B check.py fresh
```

Use a new directory for `fresh`. The [runner](run.py) starts a separate node for each of two trials with Basic, a two-CPU limit, 2160 MiB of memory and a 768 MiB heap. It disables security and edits a built-in component only inside a disposable container with no external network or published ports. Never do this on a shared or production cluster.

## How to read the results

[Run one](raw/run1.jsonl) and [run two](raw/run2.jsonl) contain 17 request and response pairs each. The [checker](check.py) compares the ordered methods, routes and bodies, checks status codes and tests the following conditions. Creation and ingest timestamps do not affect the verdict.

- Save `template`, `_meta` and `version` from `logs@settings`. Set only `index.refresh_interval` to `37s`, read back and explicitly restore the three saved values. Both runs kept version 24 and matched all three baseline values immediately after restoration. The interval is just a marker.
- Send one synthetic event `{"message":"sample"}` to the same entry point at each stage. Include the call, remove it, then put it back. Both runs returned `parsed` throughout and `reviewed` only at the first and last stages. Each stage had zero unexpected outputs in two trials. Any mismatch calls for comparing both pipeline definitions again.

The trials do not test package installation or upgrades, automatic repair, indexing or performance. The earlier [mapping records](../../replay/) are separate.
