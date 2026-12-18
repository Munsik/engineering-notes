# 검색 지표와 모델 입력 평가 / Retrieval and model input evaluation

[한국어 실습](https://munsik.github.io/engineering-notes/labs/context-metrics/) · [English exercise](https://munsik.github.io/engineering-notes/labs/context-metrics/?lang=en) · [실험 로그 / Run log](https://github.com/Munsik/engineering-notes/actions/runs/50284754270)

## 먼저 해 볼 실습 / Start here

‘실측 · RRF’를 누릅니다. K만 3에서 4로 올리면 Recall은 0.5에서 1로 오릅니다. 4위에 기본 승인 시간이 적혀 있기 때문입니다. 모델 입력에 넣을 절 수도 4로 바꿔야 ‘4시간’이 입력에 포함됩니다. 저장된 검색 결과로 계산하며 모델을 호출하지 않습니다.

Select **Measured · RRF** and raise K from 3 to 4. Recall goes from 0.5 to 1 because the fourth section gives the default duration. Now raise **Sections in input** to 4. Only then does the simulated input include the four-hour default. The exercise uses saved rankings and makes no model calls.

## 저장된 결과 검증 / Verify the saved results

저장소 루트에서 Node.js 22.23.4 이상으로 실행합니다. 이 단계에는 Elasticsearch나 별도 패키지가 필요하지 않습니다.

Run these commands from the repository root with Node.js 22.23.4 or later. This step needs no Elasticsearch instance or external packages.

```sh
node labs/search/context-metrics/test.mjs
node labs/search/context-metrics/report.mjs
node labs/search/context-metrics/replay.mjs
node labs/search/context-metrics/replay.mjs labs/search/context-metrics/sample.json
```

| 명령 / Command | 확인할 내용 / What to inspect |
| --- | --- |
| `test.mjs` | 두 실행, 한·영 결과 표, 차트, 실습 순위를 대조합니다. Checks both runs, both articles’ tables, the charts and the exercise rankings. |
| `report.mjs` | 9.6.0의 [첫 번째](run1.json), [두 번째](run2.json) 순위로 [집계 값](measured.json)을 계산합니다. Recomputes the 9.6.0 metrics. The second run reproduced the first, so the report shows one set of scores. |
| `replay.mjs` | [07편 기록](../context-assembly/results/ech-9.5.5.json)에서 답할 수 있는 질문 7개의 표현 일치 여부와 글자 수를 다시 집계합니다. Recounts the saved answer checks from 9.5.5. The graded orderings in [results.json](results.json) are teaching examples. Only the first three IDs of the first example came from the archived run. |
| `replay.mjs sample.json` | [가상 질문 세 개](sample.json)로 입력 형식을 확인합니다. Scores three fictional queries to illustrate the input format. |

차트를 다시 만들려면 저장소 루트에서 `node labs/search/context-metrics/charts.mjs --write`를 실행합니다. To regenerate both charts, run that command after reviewing any changes to the source rankings.

## 채점 기준 / Scoring

- **s01–s36**은 [06편 질문](../retrieval-layer/corpus.json) 순서입니다. 지정한 절은 1점, 나머지는 0점입니다. Precision은 K로 나누고, AP는 K 밖의 정답까지 포함한 전체 정답 수로 나눕니다. BM25의 `_rank_eval` 정밀도는 각 질문에서 실제 반환한 건수로 나눴을 때 일치했습니다.
- **q01–q30**은 [10편 질문](../rag-eval/questions.json) 중 답할 수 있는 질문입니다. 각 필수 표현(`must`)이 선택된 정답 절 본문 중 적어도 한 곳에 있는지 검사합니다. **u01–u06**은 답이 없는 질문으로, 검색 결과가 나왔는지만 셉니다. 9.6.0 실험에서는 실제 prompt나 새 답변을 평가하지 않았습니다.
- For **s01–s36**, each labeled section earns 1 and all others earn 0. Precision divides by K. AP divides by all labeled relevant sections. The native BM25 precision matches the mean of per-query scores using the returned counts. Recall, MRR and nDCG match the offline scorer.
- For **q01–q30**, each required pattern must occur in at least one retrieved, labeled section body. This checks the available text. It cannot verify the final prompt or answer. For **u01–u06**, we count only whether search returned anything.

직접 채점할 때는 검색 방식마다 [sample.json](sample.json)을 복사합니다. `order`에는 중복 없는 결과 ID를 순서대로 넣고 `grades`에는 찾지 못한 정답까지 포함해 평점을 넣습니다. 검색 방식끼리 질문 ID, 권한, 문서 버전, 평점, K와 정답 기준을 맞춥니다. [상품 검색 예제](../console/12-context-metrics.console)는 기존 `products` index가 있어야 하며 이번 실측과 별개입니다.

Use one file per method. Keep query IDs, permissions, corpus version, grades, K and threshold fixed. List unique result IDs in rank order and include missed relevant IDs in the grades. The [scorer](../../../public/labs/context-metrics/score.mjs) accepts grades 0–3, defaults to a binary threshold of 2 and reports unjudged hits separately while giving them zero gain. Set aside queries with no eligible answers. The separate product example requires an existing `products` index.

## 검색 재실행 / Repeat retrieval

2026년 12월 18일 [당시 워크플로](https://github.com/Munsik/engineering-notes/blob/d134db557220272dd6d457c3d67316b68e21cac7/.github/workflows/measure-context.yml)에서 Elasticsearch 9.6.0 단일 노드를 Trial 라이선스로 실행했습니다. 가상 매뉴얼 18개의 65개 절을 두 번 새로 색인했습니다. 결과 배열은 BM25, 벡터 검색, RRF, RRF 후 외부 재정렬 순입니다. 실행 로그의 두 JSON과 저장소 파일은 공백을 제외하고 같습니다.

The December 18, 2026 run used one Elasticsearch 9.6.0 node with a trial license, one primary shard, no replicas, a 768 MB heap and Nori. Each build indexed the same 65 sections from 18 fictional manuals, joining title, heading and body with newlines. The four arrays per query contain up to ten IDs each, in method order.

1. BM25 on the combined text.
2. Exhaustive cosine scoring with multilingual E5 embeddings. The encoder uses query and passage prefixes, masked mean pooling and L2 normalization.
3. Elasticsearch RRF with a rank constant of 60 and a window of ten per method.
4. An external cross-encoder reranks the ten RRF candidates by descending logit, preserving the original order for ties. Both models run on CPU. [models.py](models.py) pins revisions and SHA-256 hashes.

병합 후에는 **Measure context retrieval** 워크플로를 수동 실행하고 `retrieval-runs`를 받습니다. 로컬에서는 127.0.0.1의 19279번 포트에 워크플로와 같은 설정으로 띄운 전용 클러스터 `notes-context-local`만 사용합니다. `measure.py`는 `lab-context-metrics-12` index를 만들고 실험 후 삭제합니다. 이미 같은 이름의 index가 있으면 생성을 중단합니다.

After merge, run **Measure context retrieval** manually and download the `retrieval-runs` artifact. For a local run, use a disposable cluster named `notes-context-local` on loopback port 19279 with the same settings as the workflow. The script creates and removes `lab-context-metrics-12` and stops if the index already exists. Use Python 3.12 and curl. The models take about 1 GB to download.

```sh
python3 -m pip install -r labs/search/context-metrics/requirements.txt
python3 labs/search/context-metrics/measure.py /tmp/notes-context-models
```

현재 작업 디렉터리에 `run1.json`과 `run2.json`이 생성됩니다. 평균이 같아도 질문별 순위가 달라질 수 있습니다. Compare each ranked list in the two output files with the saved runs before updating any fixtures, even if aggregate scores match.
