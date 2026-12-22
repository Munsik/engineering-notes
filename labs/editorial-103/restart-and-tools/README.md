# Bucket coverage and heartbeat timestamps

[한국어](README.ko.md) · [Plan and initial allocation failure](plan.ko.md)

Run `python3 -B compare.py` here to check the requests and responses in run1.json and run2.json. For fresh captures, use a disposable copy including the neighboring runners. Move both JSON files aside and run `python3 -B compare.py --capture` with Docker and the local 9.6.0 image. The [shared runner](../pipeline-and-outcomes/compare.py) runs two nodes sequentially with networking disabled and no published ports. It removes each container and its anonymous volumes. Both files include the image ID, Python version, architecture, Trial response and request sequence.

1. Each job should receive one record every five minutes from 00:00 UTC up to but excluding 01:00. The latest 12 finalized buckets started at 00:05 through 01:00. The bounded query returned starts from 00:00 through 00:55. Both jobs had 12 records in that hour, but gap had zero at 00:15 and two at 00:20. Direct input leaves datafeed and alert latency untested.
2. With the ES|QL clock fixed at 00:03, changing one document's timestamp from 00:00 to 00:05 and back produced one, zero and one row for the three-minute check. If timestamps are unreliable, check receipts by scheduled slot. No scheduled workflow ran.

Counts by bucket start and matching row counts were identical across runs. These tests do not measure performance.
