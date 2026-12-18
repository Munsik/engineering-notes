# 검색 지표와 context 평가 / Retrieval and context evaluation

저장소 루트에서 실행합니다. Node.js 22.23.4 이상, 외부 패키지나 모델 호출은 필요 없습니다.
Run from the repository root with Node.js 22.23.4 or later. No dependencies or model calls.

```sh
node labs/search/context-metrics/replay.mjs
node labs/search/context-metrics/replay.mjs labs/search/context-metrics/sample.json
node labs/search/context-metrics/test.mjs
```

- [화면 실습](https://munsik.github.io/engineering-notes/labs/context-metrics/) · [Interactive exercise](https://munsik.github.io/engineering-notes/labs/context-metrics/?lang=en). To run locally, use `npm run dev` and open `/engineering-notes/labs/context-metrics/` on the dev server.
- 인자 없이 실행하면 [06의 질문과 원문](../retrieval-layer/corpus.json), [07의 기록](../context-assembly/results/ech-9.5.5.json)을 다시 읽습니다. [results.json](results.json)은 Node.js 25.8.1에서 2026-12-18에 두 번 계산한 결과입니다. 두 출력은 바이트 단위로 같았습니다. 기존 ECH 9.5.5 검색과 LLM 실행은 반복하지 않았습니다.
- The replay counts the stored exact-match flags for seven answerable questions. The two string checks on the original DB sections illustrate evidence availability only. They cannot detect paraphrases, contradictions or truncation in a live prompt. Only A's first three IDs were observed. The grades, the fourth card and B–D are teaching examples.
- [sample.json](sample.json)은 가상의 세 질문입니다. 같은 질문 ID 세트로 검색 방식마다 파일을 하나씩 만듭니다. `order`에는 중복 없는 결과 ID를 순서대로 넣고, `grades`에는 검색되지 않은 정답까지 포함한 0~3점 평점을 넣습니다. 권한과 문서 버전을 맞추고 필요하면 ID에 index 이름을 포함합니다.
- Use one input file per method. Supply the same judgments, K, threshold and query IDs for each. Rows are equally weighted. The means of hit, RR and AP are Hit Rate, MRR and MAP. P@K divides by K even for short lists. AP@K uses all known positives as its denominator. Missing judgments earn zero at their original rank and are reported in unjudged. The binary threshold defaults to 2. Graded nDCG uses exponential gain. Separate questions without eligible positives before running. See [score.mjs](../../../public/labs/context-metrics/score.mjs).
- [Kibana Dev Tools](../console/12-context-metrics.console) uses an existing products index with example IDs. It has no setup or write requests. The offline replay does not run this request.
