# 검색 지표와 context 평가 / Retrieval and context evaluation

기존 기록 재집계와 새 실행은 구분합니다. 아래 명령은 저장소 루트에서 실행합니다. Node.js 22.23.4 이상, 외부 패키지나 모델 호출은 필요 없습니다.
Run from the repository root with Node.js 22.23.4 or later. No dependencies or model calls.

```sh
node labs/search/context-metrics/report.mjs
node labs/search/context-metrics/replay.mjs
node labs/search/context-metrics/replay.mjs labs/search/context-metrics/sample.json
node labs/search/context-metrics/test.mjs
```

- 두 차트는 저장된 순위와 채점표에서 생성합니다. `test.mjs`가 차트 일치 여부도 검사합니다. Regenerate the two charts from the recorded rankings and judgments with `node labs/search/context-metrics/charts.mjs --write`.
- [화면 실습](https://munsik.github.io/engineering-notes/labs/context-metrics/) · [Interactive exercise](https://munsik.github.io/engineering-notes/labs/context-metrics/?lang=en). To run locally, use `npm run dev` and open `/engineering-notes/labs/context-metrics/` on the dev server.
- 인자 없이 실행하면 [06의 질문과 원문](../retrieval-layer/corpus.json), [07의 기록](../context-assembly/results/ech-9.5.5.json)을 다시 읽습니다. [results.json](results.json)은 Node.js 25.8.1에서 2026-12-18에 두 번 계산한 결과입니다. 두 출력은 바이트 단위로 같았습니다. 기존 ECH 9.5.5 검색과 LLM 실행은 반복하지 않았습니다.
- The replay counts the stored exact-match flags for seven answerable questions. The two string checks on the original DB sections illustrate evidence availability only. They cannot detect paraphrases, contradictions or truncation in a live prompt. In this historical replay only the first three IDs of the first example were observed. The current browser lab uses the new 9.6.0 runs instead.
- [sample.json](sample.json)은 가상의 세 질문입니다. 같은 질문 ID 세트로 검색 방식마다 파일을 하나씩 만듭니다. `order`에는 중복 없는 결과 ID를 순서대로 넣고, `grades`에는 검색되지 않은 정답까지 포함한 0~3점 평점을 넣습니다. 권한과 문서 버전을 맞추고 필요하면 ID에 index 이름을 포함합니다.
- Use one input file per method. Supply the same judgments, K, threshold and query IDs for each. Rows are equally weighted. The means of hit, RR and AP are Hit Rate, MRR and MAP. P@K divides by K even for short lists. AP@K uses all known positives as its denominator. Missing judgments earn zero at their original rank and are reported in unjudged. The binary threshold defaults to 2. Graded nDCG uses exponential gain. Separate questions without eligible positives before running. See [score.mjs](../../../public/labs/context-metrics/score.mjs).
- [Kibana Dev Tools](../console/12-context-metrics.console) uses an existing products index with example IDs. It has no setup or write requests. The offline replay does not run this request.

## 9.6.0 실측 / Fresh retrieval runs

[GitHub Actions run 50284754270](https://github.com/Munsik/engineering-notes/actions/runs/50284754270) on 2026-12-18. [Exact workflow at measurement time](https://github.com/Munsik/engineering-notes/blob/d134db557220272dd6d457c3d67316b68e21cac7/.github/workflows/measure-context.yml).

- `run1.json`과 `run2.json`은 두 번의 색인과 검색에서 나온 순위와 Elasticsearch 채점 결과입니다. JSON 공백만 정리했습니다. 두 실행의 순위는 모두 같았습니다. `measured.json`은 `report.mjs`로 계산했습니다. `results.json`은 별개인 07편 기록 재집계와 설명용 예입니다.
- Each run contains the actual ordered IDs, up to 10 per method, in the order BM25, dense, RRF, RRF followed by an external reranker. The first 36 IDs (s01–s36) follow the original order in [note 06](../retrieval-layer/corpus.json). q01–q30 and u01–u06 use the IDs in [note 10](../rag-eval/questions.json). All documents are fictional. Keep both question sets separate.
- Single-node Elasticsearch 9.6.0, trial license in an isolated runner, one primary, zero replicas, 768 MB heap, Nori. Title, heading and body joined by newlines. Exact cosine scoring over 65 sections. RRF constant 60 and window 10. SHA-256 hashes and Hugging Face revisions for both ONNX models are pinned in [models.py](models.py). The E5 encoder uses query/passage prefixes, masked mean pooling and L2 normalization. The cross-encoder sorts the ten RRF results by descending logit with a stable tie break. Both models run outside Elasticsearch on CPU. Neither the retrieval test nor the body checks generate answers.
- Binary judgments for s01–s36. All unlisted sections get 0 in this closed test. AP divides by all labeled positives. The precision column divides by K. The Elasticsearch precision response matches the mean of per-query values computed with returned counts. Other native metrics agree with the offline scorer. `report.mjs` checks both runs. For the 30 answerable questions, every required regex must match at least one returned relevant section body. This proxy does not verify meaning or the actual prompt. For u01–u06 only count whether hits exist.
- To repeat the full run, use the manual **Measure context retrieval** workflow after merge. Alternatively use an isolated test instance matching the workflow, named `notes-context-local` on loopback port 19279. Python 3.12, curl and about 1 GB of model downloads are required. The script creates and removes only the fresh `lab-context-metrics-12` index. It fails if that index already exists. Never point this lab at a shared cluster.

```sh
python3 -m pip install -r labs/search/context-metrics/requirements.txt
python3 labs/search/context-metrics/measure.py /tmp/notes-context-models
```

The two outputs land in the working directory. Compare their parsed JSON with the saved runs before replacing any fixtures. To check the published aggregates locally, run `node labs/search/context-metrics/test.mjs`. Changes in ranking between versions deserve review even when the aggregate is unchanged.
