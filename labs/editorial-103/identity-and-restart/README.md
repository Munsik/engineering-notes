# Document identity and datafeed restarts

[한국어](README.ko.md) · [First capture](run1.json) · [Second capture](run2.json)

Run `python3 -B check.py` here to verify the saved requests and results. For a fresh pair, use a separate checkout without the two output files and run `python3 -B check.py --capture` with Docker and the local image specified by the [runner](../forecast-and-limits/trial.py). Each capture uses a fresh single node with networking disabled, no published ports, one CPU, a 768 MiB heap and a Trial license.

The payment filter should find a in logs-23 and b in logs-24. Returning all errors in logs-23 should preserve both IDs but swap the source of b. In a separate test a five-minute count job processes one record at T, then stops before T+1 ms. Add four records at offsets −1, 0, 1 and 2 ms. Restart with the original lower bound and an exclusive end of T+2 ms. Expect one additional input and a latest timestamp of T+1 ms. Reject incomplete responses, differing outcomes or an unexpected count. Neither search performance nor delivery is measured.

An initial setup failed with HTTP 429 on open because the default job required more ML memory than the available 1,020 MiB. Full responses from setup were unavailable. Both completed trials used a 32mb model limit and grouped the search results by index and ID. Both matched the expectations with zero variation in counts and offsets. Job statistics do not identify individual requests.

The separate [search](query-plan.md) and [handoff](operations-plan.md) examples use synthetic inputs without a cluster. Run `python3 -IB query-check.py` and `python3 -IB operations-check.py` twice each. Python 3.12.16 produced identical output within each pair. Checking the source, multiplicity and completeness accepted two lists out of six. Replacing one of two requests changed the mean by 400 ms.

Run `python3 -B reading.py` to verify the two sets of local model responses and prompt hashes against the revised sections. For fresh responses use a separate copy without reading1.jsonl and reading2.jsonl and add `--capture` with the recorded Ollama model available locally. Identical answers across two passes do not establish comprehension. The English search answer missed the decision in both passes.
