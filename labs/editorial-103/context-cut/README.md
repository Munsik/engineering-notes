# Where did the exception disappear?

[한국어](README.ko.md)

From this directory, use Python 3.14.2. Search 07 fixes the document, section order and query. Only section 11 contains the exception. Before running, we expected 11 matches throughout and pages of 10, 11 and 10 sections as size changes from omitted to 11 and back. Reject partial responses, changes in order or inconsistent recovery. Both runs met the expectations.

- Run `python3 -B page.py` to verify es1.json and es2.json. In a clean copy without those outputs, add --capture. The shared forecast-and-limits/trial.py runner starts two fresh Elasticsearch 9.6.0 trial nodes in sequence using a local Docker image with networking disabled. It removes each node after use. We did not test permissions, versions of the manual, latency or generation.
- Capture stdout from `python3 -IB compare.py` twice. Both run1.jsonl and run2.jsonl preserve the two IDs at 78, 47 and 78 characters. The required sentences drop from two to one and return to two. This is a separate string simulation.
- For anomaly detection 08 run `python3 -B labs/editorial-103/context-cut/recount.py` from the repository root. It compares hours before and after imposing a minimum score of 50 on two archived rank-and-calendar runs. It creates no new jobs.
- Run `python3 -B reading.py` here to compare prompt hashes. For fresh model responses use --capture in a copy without reading outputs and with the same model in local Ollama. These are proxy checks only.

For a repeat of the archived questions, run `python3 -B transfer.py` to check prompt hashes. In a fresh copy without those outputs, use --capture with local gemma4:latest for the short responses and gemma4:31b for explanations. Each input runs twice. For the original reader inventory, `python3 -B refresh.py --capture` in a clean review copy imports first-run responses and requests changed free responses only. It updates the two articles’ reader files. Inspect answers separately. Short answers and explanations disagreed.
