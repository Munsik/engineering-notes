# Check which records survived

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Use Python 3.10 or later in this directory. Run `python3 -B check.py` to validate each request, response and cluster identity. Run `python3 -B historical.py` to check separate archived collection and answer records. The latter does not generate answers or send logs.

For a fresh capture use a disposable copy without run1.json or run2.json. Run `python3 -B check.py --capture` with Docker, the local Elasticsearch 9.6.0 image and analysis-nori-9.6.0.zip in the working directory. The [runner](../field-visibility/trial.py) pins the plugin checksum and starts two fresh offline Basic nodes in sequence, each with one CPU, 3400 MiB of memory and a 768 MiB heap. The tests do not use Nori. The script refuses to overwrite a run.

We indexed synthetic receipt slots and compared their event values with the expected a and b. Missing and duplicate counts both went from zero to one and back to zero. The second test held the visible set and sort order fixed. Only the three-hit response included the exception. Both runs agreed on statuses and returned records. We did not measure transport failures, access control, model behavior or performance.
