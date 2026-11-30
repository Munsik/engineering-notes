# ES|QL 실측

[03. ES|QL](https://munsik.github.io/engineering-notes/search/03-esql/)에 쓴 실험입니다. `LIKE`, `MATCH`, `MATCH_PHRASE`, Lucene pushdown, `KEEP`, 조건부 집계, Query DSL과 ES|QL 집계, text 필드에 `==`, `DISSECT`와 `GROK`, 9.5 runtime search(preview)를 비교합니다.

## 파일

- `run.py`: 실험 스크립트. 실험마다 docstring에 설명이 있음
- `results/`: 실험별 결과 JSON. 시간 측정은 두 번 반복했고(`_round1`, `_round2`) 본문에는 중앙값을 적음

## 환경

로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, heap 1GB), basic 라이선스, 보안 끔, `analysis-nori` 플러그인 설치. Python 3와 `requests`. 주소는 `ES` 환경변수로 바꿉니다. 자세한 조건은 상위 [README](../README.md#환경)에 있습니다.

## 실행

```bash
python3 run.py --exp A       # ... H
```

`../query-dsl/run.py --load`와 `--exp F`로 만든 index를 씁니다. 실험 H는 Elastic Cloud Hosted 9.5.5에서 같은 절차를 Kibana console proxy로 실행했습니다.
