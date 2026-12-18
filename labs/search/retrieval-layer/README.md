# RAG 검색 계층 실험

[9.6.0 후속 실험](../../replay/) · 로컬 모델 두 종의 36문항 순위 원본을 두 번씩 저장했습니다. 기존 EIS 결과와 별개입니다.

[06. RAG 검색 계층 구성](https://munsik.github.io/engineering-notes/search/06-retrieval-layer/)에 쓴 실험입니다. 가상의 사내 IT 운영 매뉴얼 18개 문서(65개 절)와 질의 36개로 chunking 6종, Jina 모델과 차원, lexical, semantic, rrf, linear, reranker를 비교합니다.

## 파일

- `corpus.py`: 문서와 질의 생성기(`--json`으로 `corpus.json` 출력)
- `corpus.json`: 생성한 문서 묶음
- `run_in_kibana.js`: 실험 A, C, D, E
- `results/ech-9.5.5.json`: 실측 결과와 환경

## 환경

Elastic Cloud Hosted 9.5.5(`analysis-nori` 설치), EIS의 Jina 모델.

## 실행

```bash
python3 corpus.py --json
```

콘솔에 `run_in_kibana.js`를 붙여 넣고 `RL.CORPUS`에 `corpus.json` 내용을 넣은 뒤 `RL.expA()`, `RL.expC()`, `RL.expD()`, `RL.expE()` 순서로 실행합니다.
