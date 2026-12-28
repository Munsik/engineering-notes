# Startup under a container memory limit

[한국어](README.ko.md)

On December 20, 2026, Docker Engine 29.1.3 on arm64 ran the local Elasticsearch 9.6.0 image identified in each raw file. No user data, published ports or external network. Security is disabled only inside the disposable lab. From this directory run the following with Python 3 and Docker.

```sh
python3 -B run.py fresh
python3 -B check.py fresh
python3 -B check.py
```

Each of two rounds runs the shell control and starts two fresh nodes sequentially with two CPUs, a fixed 512 MiB heap, AlwaysPreTouch and no additional swap. Only the memory budget changes. The 384 MiB limit is deliberately too low. The runner removes only its own containers. Use a new output directory. The checker compares observations with the saved cases, so a different exit code warrants investigation.

Both 1,400 MiB nodes were running when inspected. Each returned 200 for version, Basic license and all seven console reads. Both 384 MiB nodes exited with code 70 and OOMKilled true before any diagnostic reads. No difference in those outcomes. Old pool usage (100 × used / max in bytes) is a startup sample, not a trend. Both explicit exit and self-signalled child shells yielded 143 twice. The checker separately reads the four December 18 records in [exit.json](../../ops-checks/results/exit.json). That experiment added a forced stop. Neither identifies the kernel victim or measures sustained load.
