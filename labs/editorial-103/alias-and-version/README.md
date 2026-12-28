# Checking a cutover

[한국어](README.ko.md)

Run `python3 -B check.py` here to check the two recorded runs offline. For a fresh capture, copy only check.py and [trial.py](../forecast-and-limits/trial.py) to empty sibling directories with the same names as in this repository. Preload docker.elastic.co/elasticsearch/elasticsearch:9.6.0 and run `python3 -B check.py --capture` from the new alias-and-version directory. The helper creates and removes two single nodes in sequence with no external network, one CPU, 3400m of memory and a 768m heap. The JSON files record the image ID, platform, Python version, synthetic input and HTTP exchanges. The script refuses to overwrite them.

[Expected outcomes](plan.ko.md) were set for this comparison. After the first capture, a whole-object comparison failed because GET included two server timestamps. We kept the response and now check the version and processors separately. Both runs left v2 alone in the baseline and v2 plus v3 after a second assignment. A version conflict left stage at version 1 and tagged the event old. The corrected PUT advanced it to 2 and the output became new. The simulation selects the full source. Neither indexing nor concurrent traffic was measured.

Separately, run `python3 -IB targets.py` and `python3 -IB decision.py` twice each in fresh processes. Compare stdout with targets1.jsonl and targets2.jsonl, then run-1.jsonl and run-2.jsonl respectively. Each model checks five synthetic decisions against its own expected outcomes. These are offline examples, including a different input field for the deployment model.
