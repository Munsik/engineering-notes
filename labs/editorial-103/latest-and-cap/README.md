# Latest score by configuration and memory limits at job creation

[한국어](README.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B check.py` here to check both captures. In a separate checkout without run1.json and run2.json, run `python3 -B check.py --capture` with Docker and the local image specified by the [runner](../forecast-and-limits/trial.py). Each run uses a fresh network-isolated node, one CPU, a 768 MiB heap and a Trial license. The first setup lacked data_description and failed with HTTP 400 before a full capture. Both subsequent runs specify ts as the time field.

Insert a low doc score, a base score exactly at the thresholds, then a recovered doc score one minute apart. Filtering for doc before sorting and limiting should yield 1, 1, 0 rows after applying the thresholds. The global latest query should yield 1, 0, 0. The middle result cannot establish recovery. No Kibana rule ran.

Create count jobs under a 64mb cluster cap. Expect the omitted and explicit 64mb limits to succeed and 65mb to fail. Lower the cap to 32mb. Only the new job should default to 32mb. Both runs matched, including acceptance at equality despite the wording of the HTTP 400 error. We never opened these jobs. This check measures neither allocation nor memory use.

Run `python3 -IB rag-check.py` and `python3 -IB memory-check.py` twice each for the separate synthetic comparisons. The eight fixed-verdict cases and seven host and sampling cases each produced identical output across runs. They do not reproduce historical model responses.

## Reading checks

Run `python3 -B reading.py` in a checkout with the intermediate commit b4b487f and the final article text. It checks prompt hashes against each revision. The [first](initial1.jsonl) and [second](initial2.jsonl) initial passes used the original wording of the disputed verdicts. For [pass one](reading1.jsonl) and [pass two](reading2.jsonl) after revision, the questions stayed the same. To collect new answers for the current text, use a separate copy with the two reading files removed, keep the initial files, and pass `--capture` with the recorded local model available. Reusing the question measures response to an edit. It cannot establish how a new reader would interpret the article.
