# Search visibility and retries across rollover

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B check.py` here for offline verification. To capture, copy this directory without the JSON files alongside the unchanged sibling [harness](../forecast-and-limits/trial.py) and run `python3 -B check.py --capture`. Preload its Docker image. Two fresh self-managed Elasticsearch 9.6.0 trial nodes run serially without external networking, one CPU and 768 MiB heap each. Each file includes image ID, platform, Python version and ordered requests and responses. The bulk item conflict is intentional.

Both runs agreed. With automatic refresh disabled, realtime GET found end before and after refresh. Search found it only after refresh. Fixing NOW at 01:00 UTC, an exclusive lower bound alone admitted end and future. Adding the inclusive upper bound retained only end. The live clock call checks syntax only. For one synthetic event, three bulk creates returned item statuses 201, 409 and 201. After rollover, two backing indices held a-42. These results cover document visibility and write targets. They do not measure rule execution, collector behavior or throughput.
