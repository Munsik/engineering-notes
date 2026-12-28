# Check which source and which hours are missing

[한국어](README.ko.md) · [Plan](plan.ko.md) · [First run](run1.json) · [Second run](run2.json)

Run `python3 -B compare.py` here to replay the saved responses. To capture fresh responses, copy this directory and its sibling [forecast-and-limits](../forecast-and-limits/) to a new parent, omitting run*.json from this directory. Run `python3 -B compare.py --capture` there. Use Python 3.10+ and the local Docker image specified in the sibling trial.py. Each run starts a fresh Elasticsearch 9.6.0 trial node without external networking (one CPU, 3400 MiB RAM, 768 MiB heap). The calls array stores method, path, input, label, status and response. Generated IDs, resource use, timing and polling can vary.

Both runs returned no silent host. Grouping by host and dataset instead returned h/a at exactly 15 minutes. A new receipt cleared it. The query adapts P7 with fixed UTC time and shorter field names. This tests neither Kibana filters nor notifications.

With the same 336 observations and one mean detector per job, the 24h and 25h forecasts started at 23:00 UTC on January 7, 2026. They covered 23 and 24 of the 24 required hours on January 8. The output lists count, first and last hour offsets from January 1 and missing offsets. Both runs agreed on coverage and source identity. Check timestamps for each series. This does not measure forecast accuracy or establish a universal duration.
