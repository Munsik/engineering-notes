# Job stats and incomplete grades

[한국어](README.ko.md)

Run `python3 -B compare.py` and `python3 -B compare.py --fed` here to check the two pairs of responses. To capture again, copy the repository to a disposable directory, move the four JSON files aside there and run both commands with `--capture`. Each command starts two fresh, isolated Docker nodes in sequence using the shared runner in ../pipeline-and-outcomes and the local Elasticsearch 9.6.0 image. No published ports or external calls. See the JSON headers for image, architecture and Python version.

[Initial plan](plan.ko.md) and [follow-up](followup.ko.md). The first prediction failed. With no input, both unfiltered reads returned 16 for model_bytes_memory_limit and omitted the peak. The filtered read omitted both. We retained run1 and run2 and changed the replay check to match the observations. In fed1 and fed2 the data API returned 202. The first replay rejected that status. The check now expects 202 for that request and verifies the processed count separately. After two synthetic records and closure the limit field read 16,777,216 and the two peaks differed by 524,288 bytes. Both statuses were ok. These observations do not establish why or when the values changed.

In both initial runs and both follow-ups, removing only the failing score kept two IDs but changed the value count from two to one and the average from 0.5 to 1. Restoring it reversed both changes. No model grading, production sizing or historical Cloud job replay.
