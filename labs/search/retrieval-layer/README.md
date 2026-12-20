# RAG retrieval experiments

[한국어](README.ko.md)

[Search 06](https://munsik.github.io/engineering-notes/en/search/06-retrieval-layer/) compares six ways of splitting a synthetic Korean IT manual, Jina models and vector dimensions, lexical and semantic search, RRF, linear fusion and reranking. It uses 18 documents, 65 sections and 36 queries. The [two local 9.6.0 runs](../../replay/) retain per-query rankings for two local models and are separate from EIS.

## Reproduction

The original experiment used Elastic Cloud Hosted 9.5.5 with analysis-nori and Jina models on EIS. Run `python3 corpus.py --json` to generate the input. In a dedicated test deployment, paste [the script](run_in_kibana.js) into the browser console while signed into Kibana. Set `RL.CORPUS` to the contents of [corpus.json](corpus.json). Run `await RL.expA()`, `await RL.expC()`, `await RL.expD()` and `await RL.expE()` in order. These calls use inference services. Save `RL.results` before cleanup. The [9.5.5 summary](results/ech-9.5.5.json) describes the environment and original observations.

## Reading the archive

The [old script](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/search/retrieval-layer/run_in_kibana.js#L136-L140) saved rank 19 of 36 sorted values. The archived `took_median_ms` and `wall_median_ms` are the 19th server and browser times respectively. For an even number of chunks, `words_median` also records the larger middle observation. The original samples are unavailable, so we cannot recover their midpoints. Browser time includes any wait before a retry.

The collector now averages the two middle observations for even samples and retains per-query outcomes, retry flags and sorted chunk lengths. From this directory, run `node check-summary.mjs` to test the calculation twice with fixtures and check differences in the archived EIS summaries separately. For samples from 0 to 35 ms, the median is 17.5 ms and the old calculation gives 18 ms. The test makes no EIS requests.
